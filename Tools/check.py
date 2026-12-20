"""Fast project checks (seconds). Run: python Tools/check.py   (Stop hook: python Tools/check.py --hook)

- every .py under Tools/ compiles (syntax only; scripts that need `unreal` are not run)
- the JSON configs parse (.mcp.json, .claude/settings.json, Tools/character/clip_speeds.json)
- no hard-coded machine path literal in Tools/ (the project may live in any ASCII folder; use WC_ROOT)
- Config/UserEngine.ini (EOS secret) is not tracked by git

Exit 0 = clean. With --hook a failure exits 2 and explains on stderr, so the agent goes back and fixes it;
after 3 failed stops in a row it lets the agent stop (counter in Saved/claude/check_fails.txt) to avoid a loop.
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = "--hook" in sys.argv
COUNTER = os.path.join(ROOT, "Saved", "claude", "check_fails.txt")
PATH_RE = re.compile(r"""["'](?:[A-Za-z]:[/\\]+(?:Dev|WC|Users)\b)""")


def problems():
    out = []
    tools = os.path.join(ROOT, "Tools")
    for d, dirs, files in os.walk(tools):
        dirs[:] = [x for x in dirs if x not in ("out", "__pycache__", ".venv")]
        for f in files:
            if not f.endswith(".py"):
                continue
            path = os.path.join(d, f)
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            src = open(path, encoding="utf-8", errors="replace").read()
            try:
                compile(src, rel, "exec")
            except SyntaxError as e:
                out.append(f"{rel}:{e.lineno}: syntax error: {e.msg}")
            for n, line in enumerate(src.splitlines(), 1):
                if PATH_RE.search(line) and rel != "Tools/check.py":
                    out.append(f"{rel}:{n}: hard-coded machine path (use WC_ROOT / project_dir): {line.strip()[:100]}")
    for rel in (".mcp.json", ".claude/settings.json", "Tools/character/clip_speeds.json"):
        p = os.path.join(ROOT, rel)
        if os.path.exists(p):
            try:
                json.load(open(p, encoding="utf-8"))
            except Exception as e:
                out.append(f"{rel}: invalid JSON: {e}")
    try:
        r = subprocess.run(["git", "ls-files", "--error-unmatch", "Config/UserEngine.ini"], cwd=ROOT,
                           capture_output=True, text=True)
        if r.returncode == 0:
            out.append("Config/UserEngine.ini is tracked by git: it holds the EOS secret; run git rm --cached on it")
    except FileNotFoundError:
        pass                                    # no git on PATH: skip this one
    return out


def main():
    bad = problems()
    if not bad:
        if os.path.exists(COUNTER):
            os.remove(COUNTER)
        print("check: ok")
        return 0
    msg = "check failed:\n" + "\n".join("  " + b for b in bad)
    if not HOOK:
        print(msg)
        return 1
    n = 0
    try:
        n = int(open(COUNTER).read().strip() or 0)
    except Exception:
        pass
    n += 1
    os.makedirs(os.path.dirname(COUNTER), exist_ok=True)
    open(COUNTER, "w").write(str(n))
    if n > 3:
        print(msg + "\n(3 tries used: stopping anyway; tell the user what is still failing)", file=sys.stderr)
        return 0
    print(msg + f"\nFix these before finishing (try {n} of 3).", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

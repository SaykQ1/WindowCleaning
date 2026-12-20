# Security scan (roadmap Phase 5)

Run before every release; nothing critical or high may be open. Script used: `Saved/claude/security_scan.bat`
(machine-local); the commands are:

    gitleaks git . --report-format json --report-path Saved/claude/gitleaks.json --redact
    semgrep scan --config p/default --metrics=off --json -o Saved/claude/semgrep.json Tools Source

## 2026-12-20 (master @ the P2 commit, 105 commits)

**gitleaks: 1 finding, accepted (low).** `Config/DefaultEngine.ini` `[AndroidFileServer…] SecurityToken`, committed
2026-11-02. It is the token Unreal's Android File Server plugin generates in the editor so a dev PC can push builds to
an Android device on the LAN; not a cloud, store or account credential, and `bIncludeInShipping=False`. Listed in
`.gitleaksignore`. If the game ever targets Android, regenerate it (Project Settings > Android File Server).
The real secret, the EOS client secret in `Config/UserEngine.ini`, is git-ignored, was never committed (not in the
105-commit history) and agents may not read it (`.claude/settings.json`).

**semgrep (p/default, 332 rules, 58 tracked files): 12 findings, all in developer tools that do not ship.**
- `exec()` in `Tools/agent/watch.py`, `Tools/ui/pres_stills*.py`, `Tools/ui/ui_step3.py`: the editor job runner and
  build steps run our own scripts from the project folder by design. Risk only if someone can write to `Saved/claude`
  on the developer's PC, which already means full access.
- `globals()[...]` in `Tools/ui/pie_lift.py`, `pie_look.py`: throwaway test scripts, fixed names, no outside input.
- `urllib` with `http://` in `Tools/mcp.py` and `Tools/audio/make_music.py`: both talk to 127.0.0.1 only (the editor's
  MCP port and the local ACE-Step server).
- No finding in `Source/` (C++: EOS sessions / login).

## 2026-12-20 (master @ the C1 commit) — trufflehog

`trufflehog git file://. --only-verified` and the same without `--only-verified` (trufflehog 3.100.2, official GitHub
release, SHA-256 checked; installed in `D:\AI\tools\trufflehog`, script `Saved/claude/trufflehog.ps1`).

**Verified secrets: 0.** Unverified matches: 2, both not secrets:
- `Config/DefaultEngine.ini` `[EOSSDK.Platform.WindowCleaning] SandboxId` (Box detector, a 32-character id). EOS
  product / sandbox / deployment ids are public identifiers that ship in every client; the secret part (client
  secret) is in the git-ignored `Config/UserEngine.ini`.
- `Plugins/VibeUE/Content/Skills/blueprint-graphs/build-graph.md` line 62 (Wit detector): an example node GUID in the
  vendored plugin's documentation.

Not run yet: a scan of a packaged build, dependency audit of the engine plugins (none added besides VibeUE, MIT,
editor-only).

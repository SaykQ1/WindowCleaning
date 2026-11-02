"""Minimal MCP HTTP client for the Unreal editor (works from any Claude Code session).

Usage:
  python -I Tools/mcp.py ping
  python -I Tools/mcp.py list
  python -I Tools/mcp.py schema <tool>
  python -I Tools/mcp.py py <file.py>              runs execute_python_code with the file's contents
  python -I Tools/mcp.py call <tool> '<json args>'
"""
import base64
import json
import os
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
URL = "http://127.0.0.1:8000/mcp"
HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}


def post(body, sid=None, timeout=600):
    h = dict(HEADERS)
    if sid:
        h["Mcp-Session-Id"] = sid
    req = urllib.request.Request(URL, json.dumps(body).encode(), h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", "replace")
        new_sid = r.headers.get("Mcp-Session-Id")
    stripped = raw.lstrip()
    if stripped.startswith("event:") or stripped.startswith("data:"):
        raw = "\n".join(line[5:] for line in raw.splitlines() if line.startswith("data:"))
    return (json.loads(raw) if raw.strip() else None), new_sid


def session():
    _, sid = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "claude-code", "version": "1"}}})
    post({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
    return sid


def main():
    cmd = sys.argv[1]
    try:
        sid = session()
    except OSError as e:
        print("MCP not reachable:", e)
        sys.exit(2)
    if cmd == "ping":
        print("OK")
        return
    if cmd in ("list", "schema"):
        r, _ = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, sid)
        for t in r["result"]["tools"]:
            if cmd == "list":
                print(t["name"], "-", (t.get("description") or "")[:150].replace("\n", " "))
            elif t["name"] == sys.argv[2]:
                print(json.dumps(t, indent=1)[:8000])
        return
    if cmd == "py":
        with open(sys.argv[2], encoding="utf-8") as f:
            name, args = "execute_python_code", {"code": f.read()}
    else:
        name, args = sys.argv[2], json.loads(sys.argv[3])
    r, _ = post({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": name, "arguments": args}}, sid)
    if "error" in r:
        print("ERROR", r["error"])
        sys.exit(1)
    for i, c in enumerate(r["result"].get("content", [])):
        if c.get("type") == "image":
            fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"shot_{i}.png")
            with open(fn, "wb") as f:
                f.write(base64.b64decode(c["data"]))
            print("IMAGE", fn)
        else:
            print(c.get("text"))
    if r["result"].get("isError"):
        sys.exit(1)


if __name__ == "__main__":
    main()

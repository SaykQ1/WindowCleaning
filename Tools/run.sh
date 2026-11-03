#!/bin/sh
# Run a Python file inside the Unreal editor (via MCP execute_python_code) and print a compact result.
python -I "$(dirname "$0")/mcp.py" py "$1" | python -I -c "import sys,json
sys.stdout.reconfigure(encoding='utf-8')
raw=sys.stdin.read()
try:
    d=json.loads(raw)
except Exception:
    print(raw[-4000:]); sys.exit()
print('OK' if d.get('success') else 'FAIL', (d.get('output') or '')[-6000:], d.get('error_message','') or d.get('error',''))"

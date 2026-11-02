#!/bin/sh
# Run a Python file inside the Unreal editor (via MCP execute_python_code) and print a compact result.
python -I "$(dirname "$0")/mcp.py" py "$1"

#!/usr/bin/env bash
set -euo pipefail

PORT="${OPENBB_WORKSPACE_MCP_PORT:-8787}"

if ! command -v workspace-mcp >/dev/null 2>&1; then
  cat >&2 <<'EOF'
workspace-mcp is not installed.

Install it with:
  uv tool install --python 3.13 https://github.com/OpenBB-finance/workspace-mcp/archive/refs/heads/main.zip

Or run OpenBB's one-line bootstrap:
  curl -LsSf https://raw.githubusercontent.com/OpenBB-finance/workspace-mcp/main/scripts/run.sh | sh
EOF
  exit 1
fi

exec workspace-mcp --host 127.0.0.1 --port "$PORT" "$@"

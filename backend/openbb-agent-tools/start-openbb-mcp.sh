#!/usr/bin/env bash
set -euo pipefail
TOOL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${OPENBB_DATA_MCP_PORT:-8790}"
exec "$HOME/OpenBB/conda/envs/openbb/bin/openbb-mcp" \
  --app "$TOOL_ROOT/scripts/workspace_app.py" \
  --transport streamable-http \
  --host 127.0.0.1 \
  --port "$PORT" \
  "$@"

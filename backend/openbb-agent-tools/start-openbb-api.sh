#!/usr/bin/env bash
set -euo pipefail
TOOL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$HOME/OpenBB/conda/envs/openbb/bin/openbb-api" \
  --app "$TOOL_ROOT/scripts/workspace_app.py" \
  --host 127.0.0.1 \
  --port 6900 \
  "$@"

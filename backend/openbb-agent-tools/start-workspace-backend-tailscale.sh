#!/usr/bin/env bash
set -euo pipefail
TOOL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IP="$(tailscale ip -4 2>/dev/null | head -1 || true)"
if [[ -z "$IP" ]]; then
  echo "Tailscale is not running or has no IPv4. Start Tailscale first."
  exit 1
fi
echo "OpenBB API backend for Workspace: http://$IP:6900"
exec "$HOME/OpenBB/conda/envs/openbb/bin/openbb-api" \
  --app "$TOOL_ROOT/scripts/workspace_app.py" \
  --host "$IP" \
  --port 6900

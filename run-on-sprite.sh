#!/usr/bin/env bash
# Run inside the Sprite (after cloning/copying this repo there).
# 1) Discover the GitHub connector and export its gateway URL, if connected:
#      sprite-env connectors find github
#    then set GITHUB_CONNECTOR_GATEWAY_URL to connector.gateway_base_url.
#    No token is needed here — the gateway attaches the credential.
# 2) Start the agent dashboard as a long-running service on port 8080.
set -euo pipefail
cd "$(dirname "$0")"
export PORT="${PORT:-8080}"
echo "Snow Globe Agent starting on :$PORT"
echo "Connector: ${GITHUB_CONNECTOR_GATEWAY_URL:-not set (offline mode)}"
exec python3 app.py

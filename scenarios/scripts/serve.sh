#!/usr/bin/env bash
# Serve the buying scenarios over http://localhost:5171/scenarios/.
#
# Serves the repo root, not scenarios/, so the pages' relative links to
# ../CustomerSetup/ (the shared stylesheet and script) resolve side by side.
# 5171 is reserved for this in ports.json;
# 5170 is CustomerSetup's own server.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

PORT="${PORT:-5171}"

echo "Scenarios at http://localhost:${PORT}/scenarios/ (Ctrl-C to stop)"
exec python3 -m http.server "$PORT" --directory "$ROOT" --bind 127.0.0.1

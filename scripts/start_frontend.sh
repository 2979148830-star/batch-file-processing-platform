#!/usr/bin/env bash
set -euo pipefail

PORT="${1:-5173}"
API_BASE="${2:-http://127.0.0.1:8000}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FRONTEND="$ROOT/frontend"

cd "$FRONTEND"
if [ ! -d node_modules ]; then
  npm install
fi

VITE_API_BASE="$API_BASE" npm run dev -- --port "$PORT"

#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .venv/bin/activate ]]; then
  echo "Crie o venv primeiro: python3 -m venv .venv && source .venv/bin/activate && pip install -e '.[dev]'"
  exit 1
fi

source .venv/bin/activate

# Para instâncias anteriores
pkill -f "uvicorn api.main:app" 2>/dev/null || true
pkill -f "ngrok http" 2>/dev/null || true
sleep 1

echo "▶ Subindo API em http://127.0.0.1:8000"
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 &
API_PID=$!

sleep 2
if ! curl -sf http://127.0.0.1:8000/health >/dev/null; then
  echo "✗ API não respondeu"
  kill "$API_PID" 2>/dev/null || true
  exit 1
fi

echo "▶ Subindo ngrok…"
ngrok http 127.0.0.1:8000 &
NGROK_PID=$!

sleep 3
URL=$(curl -sf http://127.0.0.1:4040/api/tunnels | python3 -c "
import sys, json
data = json.load(sys.stdin)
for t in data.get('tunnels', []):
    if t.get('proto') == 'https':
        print(t['public_url'])
        break
" 2>/dev/null || true)

echo ""
echo "════════════════════════════════════════"
echo "  Local:  http://127.0.0.1:8000"
if [[ -n "$URL" ]]; then
  echo "  Público: $URL"
else
  echo "  Público: veja http://127.0.0.1:4040"
fi
echo "  Inspector ngrok: http://127.0.0.1:4040"
echo "════════════════════════════════════════"
echo ""
echo "Ctrl+C para parar API e ngrok"

cleanup() {
  kill "$API_PID" "$NGROK_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

wait

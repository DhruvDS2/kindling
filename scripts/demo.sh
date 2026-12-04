#!/usr/bin/env bash
# Run by `make demo` and `make demo-stop` (see the Makefile). Works on macOS's bash 3.2.
#
#   scripts/demo.sh        API on $API_PORT (8200) + the built UI on $UI_PORT (4200); Ctrl-C stops both
#   scripts/demo.sh stop   frees both ports: kills only the processes listening on them
set -uo pipefail

API_PORT="${API_PORT:-8200}"
UI_PORT="${UI_PORT:-4200}"
cd "$(dirname "$0")/.." || exit 1

listeners() { lsof -nP -t -iTCP:"$1" -sTCP:LISTEN 2>/dev/null; }
fail() { echo "make demo: $1" >&2; exit 1; }
step() { printf '\n== %s\n' "$1"; }

if [ "${1:-}" = "stop" ]; then
  for port in "$API_PORT" "$UI_PORT"; do
    pids=$(listeners "$port")
    if [ -z "$pids" ]; then echo "port $port: already free"; continue; fi
    echo "port $port: stopping pid" $pids
    kill $pids 2>/dev/null
    for _ in 1 2 3 4 5 6 7 8 9 10; do [ -z "$(listeners "$port")" ] && break; sleep 0.5; done
    pids=$(listeners "$port")
    if [ -n "$pids" ]; then kill -9 $pids 2>/dev/null; echo "port $port: force-killed pid" $pids; fi
  done
  exit 0
fi

for port in "$API_PORT" "$UI_PORT"; do
  if [ -n "$(listeners "$port")" ]; then
    echo "make demo: port $port is already in use:" >&2
    lsof -nP -iTCP:"$port" -sTCP:LISTEN >&2
    echo "Free it with 'make demo-stop', or pick other ports: make demo API_PORT=... UI_PORT=..." >&2
    exit 1
  fi
done

# Nothing real gets sent while recording. Empty (not unset), so load_dotenv() can't refill them from .env.
# The demo path never reads ANTHROPIC_API_KEY (only the cloud n8n workflow calls Claude); blank it too.
export N8N_NOTIFY_WEBHOOK= SLACK_WEBHOOK_SALES= SLACK_WEBHOOK_CS= ANTHROPIC_API_KEY=
# n8n is off for the demo: /automations/log answers "simulated", so the UI shows "demo mode · alerts simulated".
export KINDLING_ALERTS=simulated

if [ ! -f data/kindling.duckdb ]; then
  step "Building data/kindling.duckdb"
  python3 -m kindling.simulate || fail "could not build the database"
fi

# Before the API starts: DuckDB allows one writer, and the API holds the file once it runs.
step "Saving the Pipeline's weekly PQL snapshots"
python3 -m kindling.snapshots || fail "could not write pql_snapshots (is another process using data/kindling.duckdb?)"

step "Building the UI against http://localhost:$API_PORT"
if [ ! -d frontend/node_modules ]; then (cd frontend && npm install) || fail "npm install failed"; fi
(cd frontend && VITE_API_URL="http://localhost:$API_PORT" ./node_modules/.bin/vite build --logLevel warn) \
  || fail "the UI build failed"

API_PID=
UI_PID=
stop() {
  trap - INT TERM EXIT
  if [ -n "$API_PID$UI_PID" ]; then
    echo; echo "Stopping the API and the UI..."
    kill $API_PID $UI_PID 2>/dev/null
    wait $API_PID $UI_PID 2>/dev/null
  fi
}
trap stop EXIT
trap 'exit 0' INT TERM   # a requested stop is a clean exit

step "Starting the API on $API_PORT and the UI on $UI_PORT"
python3 -m uvicorn kindling.api:app --port "$API_PORT" --log-level warning &
API_PID=$!
(cd frontend && exec ./node_modules/.bin/vite preview --port "$UI_PORT" --strictPort --logLevel warn) &
UI_PID=$!

up() { curl -fsS -o /dev/null --max-time 2 "$1" 2>/dev/null; }
ready=
for _ in $(seq 1 120); do
  kill -0 "$API_PID" 2>/dev/null || fail "the API exited while starting (see above)"
  kill -0 "$UI_PID" 2>/dev/null || fail "the UI server exited while starting (see above)"
  if up "http://localhost:$API_PORT/meta" && up "http://localhost:$UI_PORT/"; then ready=1; break; fi
  sleep 0.5
done
[ -n "$ready" ] || fail "the API and UI didn't answer within 60s"

echo
echo "  Kindling demo is up:  http://localhost:$UI_PORT"
echo "  API: http://localhost:$API_PORT   Ctrl-C stops both; 'make demo-stop' frees the ports."
echo

while kill -0 "$API_PID" 2>/dev/null && kill -0 "$UI_PID" 2>/dev/null; do sleep 1; done
fail "the API or the UI stopped, so the demo is shutting down"

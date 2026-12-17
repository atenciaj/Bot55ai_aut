#!/usr/bin/env bash
# Arranca la app web de Bot55AI (panel de despliegue) en segundo plano.
#   ./deploy.sh            → http://127.0.0.1:8755
#   PORT=9000 ./deploy.sh
#   BOT55AI_TOKEN=xxx ./deploy.sh   → exige ?token=xxx en /api/*
set -euo pipefail
cd "$(dirname "$0")"
PORT="${PORT:-8755}"
HOST="${HOST:-127.0.0.1}"
mkdir -p state
nohup python3 web/app.py --host "$HOST" --port "$PORT" \
  ${BOT55AI_TOKEN:+--token "$BOT55AI_TOKEN"} \
  > state/web.log 2>&1 &
echo $! > state/web.pid
sleep 1
echo "Bot55AI panel: http://${HOST}:${PORT}  (pid $(cat state/web.pid), log state/web.log)"

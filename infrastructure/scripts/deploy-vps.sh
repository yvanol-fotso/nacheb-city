#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
MODE="${MODE:-docker}"
if [ "$MODE" = "docker" ]; then
  PROFILE=""; grep -q '@db:5432' backend/.env 2>/dev/null && PROFILE="--profile local-db"
  docker compose -f infrastructure/docker/docker-compose.prod.yml --env-file backend/.env $([ -f frontend/.env ] && echo --env-file frontend/.env) $PROFILE up -d --build
  docker image prune -f >/dev/null
else
  (cd backend && [ -d .venv ] || python3 -m venv .venv; .venv/bin/pip install -q -r requirements.txt)
  (cd frontend && npm ci --no-audit --no-fund && VITE_API_URL="${PUBLIC_API_URL-}" npm run build)
  sudo rsync -a --delete frontend/build/ /var/www/nacheb/
  sudo systemctl restart nacheb-api
fi
echo "Déploiement terminé."

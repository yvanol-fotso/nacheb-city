#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
[ -f "$ROOT/backend/.env" ] && { set -a; . "$ROOT/backend/.env"; set +a; }

BACKUP_DIR="${BACKUP_DIR:-$ROOT/backups}"; [[ "$BACKUP_DIR" = /* ]] || BACKUP_DIR="$ROOT/${BACKUP_DIR#./}"
UPLOAD_DIR="${UPLOAD_DIR:-$ROOT/uploads}"; [[ "$UPLOAD_DIR" = /* ]] || UPLOAD_DIR="$ROOT/${UPLOAD_DIR#./}"
KEEP_DAYS="${BACKUP_KEEP_DAYS:-14}"
DEST="$BACKUP_DIR/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$DEST"

echo "==> 1/3 Base de données"
if [ "${DB_MODE:-url}" = "docker" ]; then
  CF="${COMPOSE_FILE_PATH:-$ROOT/infrastructure/docker/docker-compose.prod.yml}"
  docker compose -f "$CF" --env-file "$ROOT/backend/.env" --profile local-db exec -T db \
    pg_dump -U "${POSTGRES_USER:-nacheb}" --clean --if-exists --no-owner "${POSTGRES_DB:-nacheb}" | gzip > "$DEST/db.sql.gz"
else
  URL="${DATABASE_URL:-postgresql://${POSTGRES_USER:-nacheb}:${POSTGRES_PASSWORD:-nacheb}@${POSTGRES_HOST:-localhost}:${POSTGRES_PORT:-5432}/${POSTGRES_DB:-nacheb}}"
  URL="${URL/postgresql+psycopg2:\/\//postgresql:\/\/}"
  pg_dump --clean --if-exists --no-owner --no-privileges "$URL" | gzip > "$DEST/db.sql.gz"
fi

echo "==> 2/3 Pièces stockées en local"
if [ -d "$UPLOAD_DIR" ] && [ -n "$(find "$UPLOAD_DIR" -type f ! -name .gitkeep -print -quit)" ]; then
  tar -czf "$DEST/uploads-local.tar.gz" -C "$UPLOAD_DIR" --exclude=.gitkeep .
else
  echo "    (aucune pièce locale)"
fi

echo "==> 3/3 Pièces stockées sur R2"
if [ -n "${R2_BUCKET:-}" ] && [ -n "${R2_ACCESS_KEY_ID:-}" ]; then
  command -v aws >/dev/null || { echo "ERREUR : installez aws-cli (apt install awscli) pour sauvegarder R2"; exit 1; }
  ENDPOINT="${R2_ENDPOINT_URL:-https://${R2_ACCOUNT_ID}.r2.cloudflarestorage.com}"
  AWS_ACCESS_KEY_ID="$R2_ACCESS_KEY_ID" AWS_SECRET_ACCESS_KEY="$R2_SECRET_ACCESS_KEY" AWS_DEFAULT_REGION=auto \
    aws s3 sync "s3://$R2_BUCKET" "$BACKUP_DIR/r2-mirror" --endpoint-url "$ENDPOINT" --only-show-errors
else
  echo "    (R2 non configuré)"
fi

{ echo "date=$(date -Is)"; echo "r2_configured=$([ -n "${R2_BUCKET:-}" ] && echo yes || echo no)"; } > "$DEST/manifest.txt"
find "$BACKUP_DIR" -maxdepth 1 -type d -name '20*' -mtime +"$KEEP_DAYS" -exec rm -rf {} + 2>/dev/null || true
echo "Sauvegarde terminée : $DEST"

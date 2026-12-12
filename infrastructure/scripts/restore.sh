#!/usr/bin/env bash
set -euo pipefail
SRC="${1:?Usage : restore.sh <dossier-de-sauvegarde>}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
[ -f "$ROOT/backend/.env" ] && { set -a; . "$ROOT/backend/.env"; set +a; }
BACKUP_DIR="${BACKUP_DIR:-$ROOT/backups}"; [[ "$BACKUP_DIR" = /* ]] || BACKUP_DIR="$ROOT/${BACKUP_DIR#./}"
UPLOAD_DIR="${UPLOAD_DIR:-$ROOT/uploads}"; [[ "$UPLOAD_DIR" = /* ]] || UPLOAD_DIR="$ROOT/${UPLOAD_DIR#./}"
read -r -p "Ceci ÉCRASE la base et les pièces actuelles. Continuer ? (oui/non) " ok; [ "$ok" = "oui" ] || exit 1

echo "==> Base de données"
if [ "${DB_MODE:-url}" = "docker" ]; then
  CF="${COMPOSE_FILE_PATH:-$ROOT/infrastructure/docker/docker-compose.prod.yml}"
  gunzip -c "$SRC/db.sql.gz" | docker compose -f "$CF" --env-file "$ROOT/backend/.env" --profile local-db exec -T db psql -U "${POSTGRES_USER:-nacheb}" "${POSTGRES_DB:-nacheb}"
else
  URL="${DATABASE_URL:-postgresql://${POSTGRES_USER:-nacheb}:${POSTGRES_PASSWORD:-nacheb}@${POSTGRES_HOST:-localhost}:${POSTGRES_PORT:-5432}/${POSTGRES_DB:-nacheb}}"
  gunzip -c "$SRC/db.sql.gz" | psql "${URL/postgresql+psycopg2:\/\//postgresql:\/\/}"
fi

echo "==> Pièces locales"
if [ -f "$SRC/uploads-local.tar.gz" ]; then mkdir -p "$UPLOAD_DIR"; tar -xzf "$SRC/uploads-local.tar.gz" -C "$UPLOAD_DIR"; else echo "    (aucune)"; fi

echo "==> Pièces R2"
if [ -d "$BACKUP_DIR/r2-mirror" ] && [ -n "${R2_BUCKET:-}" ]; then
  ENDPOINT="${R2_ENDPOINT_URL:-https://${R2_ACCOUNT_ID}.r2.cloudflarestorage.com}"
  AWS_ACCESS_KEY_ID="$R2_ACCESS_KEY_ID" AWS_SECRET_ACCESS_KEY="$R2_SECRET_ACCESS_KEY" AWS_DEFAULT_REGION=auto \
    aws s3 sync "$BACKUP_DIR/r2-mirror" "s3://$R2_BUCKET" --endpoint-url "$ENDPOINT" --only-show-errors
else echo "    (rien à restaurer côté R2)"; fi
echo "Restauration terminée."

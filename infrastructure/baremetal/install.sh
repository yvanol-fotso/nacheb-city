#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
apt-get update && apt-get install -y python3-venv postgresql nginx rsync nodejs npm awscli
id nacheb >/dev/null 2>&1 || useradd --system --home /opt/nacheb --shell /usr/sbin/nologin nacheb
mkdir -p /opt/nacheb /var/www/nacheb
rsync -a --exclude node_modules --exclude .git --exclude .venv "$ROOT/" /opt/nacheb/
[ -f /opt/nacheb/backend/.env ] || { cp /opt/nacheb/backend/.env.example /opt/nacheb/backend/.env; echo ">> Éditez /opt/nacheb/backend/.env (SECRET_KEY, mots de passe, DATABASE_URL), puis relancez."; }
chown -R nacheb:nacheb /opt/nacheb
sudo -u nacheb python3 -m venv /opt/nacheb/backend/.venv
sudo -u nacheb /opt/nacheb/backend/.venv/bin/pip install -r /opt/nacheb/backend/requirements.txt
cp "$ROOT/infrastructure/baremetal/nacheb-api.service" /etc/systemd/system/
cp "$ROOT/infrastructure/baremetal/nginx.conf" /etc/nginx/sites-available/nacheb
ln -sf /etc/nginx/sites-available/nacheb /etc/nginx/sites-enabled/nacheb
(cd /opt/nacheb/frontend && VITE_API_URL="" npm ci && VITE_API_URL="" npm run build) && rsync -a --delete /opt/nacheb/frontend/build/ /var/www/nacheb/
systemctl daemon-reload && systemctl enable --now nacheb-api && nginx -t && systemctl reload nginx
echo "Installé. Pensez à : certbot --nginx -d votre-domaine (HTTPS) et à éditer server_name dans nginx.conf."

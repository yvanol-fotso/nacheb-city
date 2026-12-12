# Déploiement

## 1. Local (Docker)
```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
make dev
```
Postgres tourne dans Docker : aucune installation requise. Les pièces vont dans `./uploads` (ou R2 si renseigné).

## 2. POC gratuit : Neon + Render/Railway + hébergeur statique

**Base — Neon** : créez un projet, copiez la *connection string* (avec `sslmode=require`) dans `DATABASE_URL`.

**Backend — Render** (fichier `render.yaml` fourni) ou **Railway** (déploiement depuis le dossier `backend/`, Dockerfile détecté). Variables à renseigner : `DATABASE_URL`, `CORS_ORIGINS` (URL du frontend), `SECRET_KEY`, `ADMIN_PASSWORD`, et `R2_*` (disque éphémère). Le plan gratuit de Render s'endort après inactivité : la première requête est lente.

**Frontend — Vercel / Netlify / Cloudflare Pages** : dossier racine `frontend`, commande `npm run build`, dossier de sortie `build`, variable `VITE_API_URL` = URL publique de l'API.

**CI/CD** — `.github/workflows/ci-cd.yml` : à chaque push/PR, tests backend, build frontend, build des images Docker. Sur `main`, si tout est vert, déploiement automatique :
| Secret GitHub | Effet |
|---|---|
| *(rien)* | Render avec `autoDeployTrigger: checksPass` redéploie seul quand la CI passe ; Vercel/Netlify/Cloudflare redéploient à chaque push |
| `RENDER_DEPLOY_HOOK_URL` | déclenche Render explicitement |
| `FRONTEND_DEPLOY_HOOK_URL` | déclenche le build du frontend |
| `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY`, `VPS_PATH` (+ variable `VPS_MODE`) | déploie sur votre serveur par SSH |

Flux de correction : vous corrigez en local → test → `commit` → `push` → merge sur `main` → redéploiement automatique.

## 3. Production sur serveur (le jour où l'infra est financée)

Seules les variables changent : commentez `DATABASE_URL` (Neon) et renseignez `POSTGRES_*`, ou pointez `DATABASE_URL` vers votre Postgres.

### Option A — Docker
```bash
git clone <depot> /opt/nacheb && cd /opt/nacheb
cp backend/.env.example backend/.env        # éditer : SECRET_KEY, ADMIN_PASSWORD, SEED_DEMO=false, CORS_ORIGINS, FRONTEND_URL, SMTP_*
cp frontend/.env.example frontend/.env      # VITE_API_URL (vide = même domaine)
make prod-with-db           # Postgres dans Docker  (DATABASE_URL=postgresql://USER:PASS@db:5432/DB)
# ou : make prod            # Postgres externe
```
Frontend sur le port 8080, API sur 8000 : placez un reverse proxy (nginx/Caddy) avec HTTPS devant.

### Option B — Postgres installé, sans Docker
```bash
sudo ./infrastructure/baremetal/install.sh
sudo POSTGRES_USER=nacheb POSTGRES_PASSWORD='...' POSTGRES_DB=nacheb ./infrastructure/baremetal/setup_postgres.sh
# éditer /opt/nacheb/backend/.env : POSTGRES_HOST=localhost, mêmes identifiants, DATABASE_URL vide
sudo systemctl restart nacheb-api
```
Nginx sert le site et proxifie `/api` (fichier `infrastructure/baremetal/nginx.conf`, à adapter au domaine) ; ajoutez HTTPS avec `certbot --nginx`. Mises à jour : `MODE=baremetal ./infrastructure/scripts/deploy-vps.sh`.

### Passage Neon → serveur avec les données
```bash
pg_dump "<url neon>" --no-owner | psql "<url du nouveau postgres>"
```
Puis récupérez les pièces R2 si vous quittez R2 : `python -m app.migrate_storage --to local`.

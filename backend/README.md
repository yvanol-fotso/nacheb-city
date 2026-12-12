# Backend — API FastAPI

## Lancer en local (sans Docker)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                # puis ajustez DATABASE_URL ou POSTGRES_*
uvicorn app.main:app --reload
```
API : http://localhost:8000 · Docs : http://localhost:8000/docs · Santé : `/health`.

Au démarrage, l'API crée les tables, le compte admin (`ADMIN_USERNAME` / `ADMIN_PASSWORD`) et, si `SEED_DEMO=true`, un immeuble de démonstration. Elle réessaie la connexion à la base pendant ~1 minute (utile pour Docker et pour Neon qui se réveille).

## Mode rapide : API dans le venv, base et emails dans Docker

Sans reconstruire l'image de l'API (utile quand la connexion est lente) :

```powershell
docker compose -f ../infrastructure/docker/docker-compose.dev.yml --env-file .env up db mailpit
uvicorn app.main:app --reload
```
Pour lire les emails de test dans Mailpit (http://localhost:8025), mettez dans `backend/.env` : `MAIL_PROVIDER=smtp`, `SMTP_HOST=localhost`, `SMTP_PORT=1025`, `SMTP_SECURITY=none`, `MAIL_FROM=noreply@nacheb.local`.

## Base de données

Si le terminal affiche « Base indisponible (connection refused) », aucun PostgreSQL n'écoute sur `POSTGRES_HOST:POSTGRES_PORT`. Lancez seulement la base de développement avec `docker compose -f ../infrastructure/docker/docker-compose.dev.yml --env-file .env up db`, ou renseignez `DATABASE_URL` (Neon) dans `backend/.env`.

`DATABASE_URL` (Neon, Render, Railway…) est prioritaire ; sinon l'URL est composée depuis `POSTGRES_USER/PASSWORD/DB/HOST/PORT`. Les schémas `postgres://` et `postgresql://` sont acceptés. Pour Neon, gardez `?sslmode=require`.

> Les tables sont créées avec `create_all`. Quand le modèle évoluera en production, introduisez Alembic pour les migrations.

## Modèle de données

`Building → Level → Room` · `Tenant` (+ `Contact`, `Document`) · `Occupancy` (séjour d'un locataire dans une chambre, dates d'entrée/sortie) · `CoOccupant` · `Payment`.
Un locataire n'est jamais supprimé. Une chambre ou un niveau ayant un historique ne peut pas être supprimé.

**Calcul du solde** : mois dus (du mois d'entrée au mois courant, ou de sortie) × loyer − versements. Un solde positif = retard.

## Tests

```bash
pytest -q        # utilise SQLite, aucune base à installer
```

## Outil : migrer le stockage des pièces

```bash
python -m app.migrate_storage --to r2 [--delete-source]   # local -> R2
python -m app.migrate_storage --to local                  # R2 -> local
```

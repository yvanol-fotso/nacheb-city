# Backend (API FastAPI)

Python 3.12, FastAPI, SQLAlchemy, PostgreSQL.

## Démarrage local, dans l'ordre

Toutes les commandes se lancent depuis le dossier `backend`.

| # | Commande | Ce qu'elle fait |
|---|---|---|
| 1 | `cp .env.example .env` (Windows : `Copy-Item .env.example .env`) | Crée la configuration. |
| 2 | `docker compose -f ../infrastructure/docker/docker-compose.dev.yml --env-file .env up db mailpit` | Lance PostgreSQL (port 5432) et Mailpit (emails de test, http://localhost:8025) dans Docker. Laisser ce terminal ouvert. |
| 3 | `python -m venv .venv` | Crée l'environnement Python du projet. |
| 4 | `.\.venv\Scripts\Activate.ps1` (Linux, macOS : `source .venv/bin/activate`) | Active cet environnement. |
| 5 | `pip install -r requirements-dev.txt` | Installe les dépendances de l'API et des tests. |
| 6 | `uvicorn app.main:app --reload` | Démarre l'API sur http://localhost:8000 et la relance à chaque modification. |

L'API crée elle-même les tables et le compte super administrateur au démarrage. Documentation interactive : http://localhost:8000/docs. Santé : http://localhost:8000/health.

Pour lire les emails dans Mailpit avec ce mode, ajoutez dans `.env` : `MAIL_PROVIDER=smtp`, `SMTP_HOST=localhost`, `SMTP_PORT=1025`, `SMTP_SECURITY=none`, `MAIL_FROM=noreply@nacheb.local`. Sinon, les liens sont écrits dans le terminal de l'API.

## Autres commandes

| Commande | Ce qu'elle fait |
|---|---|
| `pytest -q` | Lance les tests (base SQLite temporaire, rien à installer). |
| `python -m app.cli seed` | Crée les données de démonstration dans une base vide. |
| `python -m app.cli seed --reset` | Efface toutes les données puis recrée la démonstration. |
| `python -m app.cli clear` | Efface toutes les données (les comptes administrateurs restent). |
| `python -m app.migrate_storage --to r2` | Déplace les pièces d'identité du disque vers Cloudflare R2 (`--to local` pour l'inverse). |

## Si « Base indisponible » s'affiche

Aucun PostgreSQL n'écoute à l'adresse indiquée. Vérifiez que la commande 2 tourne toujours et que Docker Desktop est démarré. Une base distante (Neon) peut aussi être renseignée dans `DATABASE_URL`.

## Fonctionnement

- Les tables sont créées automatiquement ; les colonnes ajoutées aux versions suivantes sont créées au démarrage (`ensure_columns`).
- Le solde d'un séjour = loyers de chaque mois commencé (au loyer en vigueur ce mois-là) moins les versements.
- Toutes les routes exigent une connexion, sauf `/api/auth/login`, `/api/auth/forgot-password`, `/api/auth/reset-password` et `/health`.
- Variables d'environnement : voir les commentaires de `.env.example`.

# Nacheb City — Gestion locative

Application d'administration, utilisable sur ordinateur, tablette et téléphone (Android et iPhone, installable sur l'écran d'accueil), pour gérer des **immeubles** (chambres, studios, appartements ou mélange), leurs **locataires successifs**, les **versements de loyer**, les **retards**, les **reçus** et les **contrats de bail**. L'historique de chaque occupant est conservé après son départ.

- Backend : FastAPI + PostgreSQL (`backend/`)
- Frontend : SvelteKit (`frontend/`)
- Infrastructure : Docker, serveur sans Docker, sauvegardes, GitHub Actions (`infrastructure/`, `.github/`)
- Documentation : `docs/`

## Documentation

| Pour qui | Document |
|---|---|
| Propriétaire et gérants (à remettre au client) | [docs/Guide-utilisation-Nacheb-City.pdf](docs/Guide-utilisation-Nacheb-City.pdf), version Markdown : [docs/GUIDE_ADMINISTRATEUR.md](docs/GUIDE_ADMINISTRATEUR.md) |
| Infrastructure, coûts et offre commerciale | [docs/Documentation-infrastructure-Nacheb-City.pdf](docs/Documentation-infrastructure-Nacheb-City.pdf) |
| Super administrateur et développeur | [docs/GUIDE_SUPER_ADMIN_DEVELOPPEUR.md](docs/GUIDE_SUPER_ADMIN_DEVELOPPEUR.md) |
| Détails techniques | [backend/README.md](backend/README.md), [frontend/README.md](frontend/README.md), [docs/DEPLOIEMENT.md](docs/DEPLOIEMENT.md), [docs/STOCKAGE_ET_BACKUPS.md](docs/STOCKAGE_ET_BACKUPS.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |

## Installation avec Docker (recommandé)

**Prérequis** : Docker Desktop installé **et démarré** (la baleine doit indiquer « Engine running »), et Git.

1. Récupérer le projet puis, à la racine, créer les fichiers de configuration :

   ```powershell
   Copy-Item backend\.env.example backend\.env
   Copy-Item frontend\.env.example frontend\.env
   ```
   (Linux, macOS : `cp backend/.env.example backend/.env` puis `cp frontend/.env.example frontend/.env`.)

2. Lancer toute l'application :

   ```powershell
   docker compose -f infrastructure/docker/docker-compose.dev.yml --env-file backend/.env up --build
   ```
   (avec `make` : `make dev`.)

3. Attendre ces deux lignes dans le terminal, puis ouvrir le site :
   - `Application startup complete` (l'API est prête) ;
   - `Local: http://localhost:5173/` (le site est prêt).

| Adresse | Contenu |
|---|---|
| http://localhost:5173 | l'application (identifiants : `ADMIN_USERNAME` et `ADMIN_PASSWORD` de `backend/.env`) |
| http://localhost:8000/docs | la documentation interactive de l'API |
| http://localhost:8025 | Mailpit : les emails de test (lien « mot de passe oublié ») |

**Ce que Docker télécharge au premier lancement** (plusieurs centaines de Mo, de quelques minutes à une heure selon la connexion) : les images `postgres:16-alpine` (base de données), `python:3.12-slim` (API), `node:22-alpine` (site) et `axllent/mailpit` (emails de test), puis les paquets Python et Node du projet. Tout est gardé en cache : les lancements suivants prennent quelques secondes. Ne faites pas Ctrl+C pendant le premier téléchargement.

**Arrêter** : `Ctrl+C`, puis `docker compose -f infrastructure/docker/docker-compose.dev.yml --env-file backend/.env down`. Les données sont conservées. Ajouter `-v` à `down` **supprime** aussi la base.

### Connexion lente ou téléchargements qui échouent

Lancez seulement la base et les emails dans Docker, et l'API depuis un environnement Python :

```powershell
docker compose -f infrastructure/docker/docker-compose.dev.yml --env-file backend/.env up db mailpit
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Puis, dans un autre terminal : `cd frontend`, `npm install`, `npm run dev`. Détails dans `backend/README.md` et `frontend/README.md`.

## Données de démonstration

Au premier démarrage sur une base vide, 5 immeubles de Bafoussam sont créés (30 chambres, 20 studios, 15 appartements, un immeuble mixte, et un immeuble mixte avec caution), avec locataires, versements, retards et anciens occupants. Commandes :

| Action | Docker | Environnement Python (dossier `backend`) |
|---|---|---|
| Remplir une base vide | `make seed` | `python -m app.cli seed` |
| Tout effacer et recréer la démo | `make seed-reset` | `python -m app.cli seed --reset` |
| Tout effacer (démo vide) | `make clear-data` | `python -m app.cli clear` |

Sans `make`, utilisez : `docker compose -f infrastructure/docker/docker-compose.dev.yml --env-file backend/.env exec backend python -m app.cli seed --reset`. Les comptes administrateurs ne sont jamais supprimés. Pour ne jamais créer la démo automatiquement, mettez `SEED_DEMO=false`.

## Déployer

Voir [docs/DEPLOIEMENT.md](docs/DEPLOIEMENT.md) : POC gratuit (Neon, Render, hébergeur statique, Cloudflare R2) puis production sur serveur avec ou sans Docker. À chaque `git push` sur `main`, GitHub Actions teste puis redéploie.

## Hors périmètre (volontairement)

- La caution est activable immeuble par immeuble (interrupteur à la création ou dans « Modifier l'immeuble ») : désactivée, elle n'apparaît nulle part.
- Tous les administrateurs voient tous les immeubles (pas de droits par immeuble).
- Pas de relance automatique par SMS ou email : la relance WhatsApp est un lien à cliquer.

## Avant la mise en production

Dans `backend/.env` ou chez l'hébergeur : `SECRET_KEY` aléatoire, `ADMIN_PASSWORD` fort, `SUPERADMIN_EMAIL` valide, `SEED_DEMO=false`, `FRONTEND_URL` et `CORS_ORIGINS` avec l'adresse publique, emails par SMTP, sauvegarde planifiée. Faites relire par un juriste la politique de confidentialité et le modèle de contrat.

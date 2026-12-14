# Guide du super administrateur et du développeur

## Partie A. Super administrateur

Le super administrateur est le compte créé au démarrage avec `ADMIN_USERNAME`, `ADMIN_PASSWORD` et `SUPERADMIN_EMAIL` (fichier `backend/.env`). Il fait tout ce que fait un gérant (voir le [guide de l'administrateur](GUIDE_ADMINISTRATEUR.md)) et dispose en plus de deux menus : **Administrateurs** et **Journal**.

### Gérer les administrateurs

Menu **Administrateurs** (en jaune dans la barre du haut).

- **Ajouter** : nom d'utilisateur, email (facultatif, utile pour le lien « mot de passe oublié ») et mot de passe de 8 caractères minimum. Le bouton « Générer » propose un mot de passe. Communiquez-le au gérant.
- **Nouveau mot de passe** : vous en définissez un ; les sessions ouvertes de ce gérant sont fermées.
- **Envoyer un lien** : un lien de réinitialisation est envoyé à l'email du gérant.
- **Désactiver, Réactiver, Supprimer** un compte.

![Administrateurs](captures/19-administrateurs.png)

### Journal d'activité

Menu **Journal** : les 200 dernières actions (entrées, départs, versements ajoutés ou supprimés, changements de loyer, modifications de fiches, suppressions, gestion des comptes), avec la personne et l'heure. Chaque versement indique aussi qui l'a saisi.

![Journal](captures/18-journal.png)

### Mot de passe oublié du super administrateur

Page « Mot de passe oublié » : le lien est envoyé à `SUPERADMIN_EMAIL`. Si l'envoi d'emails n'est pas configuré, le lien est écrit dans les logs du serveur. Si vous n'avez plus accès à cet email, sur le serveur : mettez `RESET_SUPERADMIN_PASSWORD=true` et un nouveau `ADMIN_PASSWORD` dans `backend/.env`, redémarrez, connectez-vous, puis remettez `false`.

## Partie B. Développeur

### 1. Prérequis

Docker Desktop (démarré), Git. Pour le mode sans conteneur d'API : Python 3.12 et Node 22.

### 2. Démarrer avec Docker

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
docker compose -f infrastructure/docker/docker-compose.dev.yml --env-file backend/.env up --build
```

Docker télécharge au premier lancement les images `postgres:16-alpine`, `python:3.12-slim`, `node:22-alpine` et `axllent/mailpit`, puis installe les paquets Python et Node. C'est long une seule fois. Le site est prêt quand le terminal affiche `Application startup complete` puis `Local: http://localhost:5173/`.

| Adresse | Contenu |
|---|---|
| http://localhost:5173 | l'application |
| http://localhost:8000/docs | documentation de l'API |
| http://localhost:8025 | Mailpit (emails de test) |

Arrêt : `docker compose ... down` (données conservées) ; `down -v` supprime aussi la base.

### 3. Mode rapide (API dans un environnement Python)

Quand le téléchargement des paquets dans Docker est trop lent : base et emails dans Docker (`up db mailpit`), API avec `uvicorn`, site avec `npm run dev`. Les commandes dans l'ordre sont dans [backend/README.md](../backend/README.md) et [frontend/README.md](../frontend/README.md).

### 4. Données de démonstration

| Action | Docker | Dossier `backend` |
|---|---|---|
| Remplir une base vide | `make seed` | `python -m app.cli seed` |
| Effacer et recréer la démo | `make seed-reset` | `python -m app.cli seed --reset` |
| Tout effacer | `make clear-data` | `python -m app.cli clear` |

La démo (fichier `backend/app/seed.py`) crée cinq immeubles à Bafoussam : 30 chambres, 20 studios, 15 appartements, un immeuble mixte et un immeuble mixte avec caution (les quatre autres n'ont pas de caution), avec locataires, versements, retards, avances, une augmentation de loyer et d'anciens occupants. Les données sont toujours les mêmes. Les comptes administrateurs ne sont jamais effacés. `SEED_DEMO=false` empêche la création automatique au démarrage.

### 5. Tests

```
cd backend
pytest -q
```
Ils utilisent SQLite et ne demandent aucune base. Ils tournent aussi dans GitHub Actions à chaque push.

### 6. Configuration

Tout se règle par variables d'environnement, expliquées une à une dans `backend/.env.example` et `frontend/.env.example`. Des modèles prêts à copier pour le développement, le POC et la production sont dans `infrastructure/env/`.

### 7. Structure du dépôt

| Dossier | Contenu |
|---|---|
| `backend/app` | API : `models.py`, `services.py` (calcul des loyers), `routers/`, `seed.py`, `cli.py`, `storage.py` (disque ou R2), `mailer.py` |
| `frontend/src` | `routes/` (pages), `lib/` (composants, appels API, graphiques) |
| `infrastructure/` | Docker dev et prod, serveur sans Docker, sauvegardes, modèles `.env` |
| `.github/workflows` | tests et déploiement automatique |
| `docs/` | cette documentation et `captures/` |

### 8. Déployer

[DEPLOIEMENT.md](DEPLOIEMENT.md) : POC gratuit (Neon, Render, hébergeur statique, Cloudflare R2, Resend) puis production sur serveur (Docker ou Postgres installé). Passer du POC à la production ne change que les variables d'environnement. Sauvegardes : [STOCKAGE_ET_BACKUPS.md](STOCKAGE_ET_BACKUPS.md).

### 9. Adaptation aux écrans

L'interface a été vérifiée sur 8 tailles d'écran (iPhone SE, iPhone 13, Pixel 7, petit Android 320 px, iPad en portrait et en paysage, portable 1366 px, bureau 1920 px), sur toutes les pages : aucun débordement horizontal, zones tactiles d'au moins 44 px, champs à 16 px (l'iPhone ne zoome pas), menu replié, tableaux en cartes sur téléphone. Le tableau devient une liste de cartes sous 640 px grâce aux libellés de colonnes ajoutés automatiquement dans `routes/+layout.svelte`. Les icônes d'écran d'accueil et le manifeste sont dans `frontend/static/`.

### 10. Dépannage

| Message ou symptôme | Cause et solution |
|---|---|
| `unable to get image ... failed to connect to the docker API` | Docker Desktop n'est pas démarré : lancez-le et attendez « Engine running ». |
| `Read timed out` pendant `pip install` dans Docker | Connexion lente. Relancez la même commande (le cache évite de tout retélécharger) ou utilisez le mode rapide. |
| `Base indisponible (connection refused)` | Aucun PostgreSQL n'écoute : lancez `up db mailpit`, ou renseignez `DATABASE_URL`. |
| Port 5432, 8000 ou 5173 déjà utilisé | Arrêtez l'autre programme (autre Postgres, autre API) ou changez le port. |
| « Impossible de joindre le serveur » sur la page de connexion | L'API ne tourne pas, ou `VITE_API_URL` est faux (reconstruire le frontend après modification). |
| Le lien « mot de passe oublié » n'arrive pas | Ouvrez Mailpit (développement) ou regardez les logs de l'API si aucun fournisseur d'email n'est configuré. |

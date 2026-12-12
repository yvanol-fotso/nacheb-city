# Nacheb City — Gestion locative

Interface d'administration pour piloter des **immeubles**, leurs **niveaux** (A0, A1, B0, AP0…), leurs **chambres / studios / appartements**, les **occupants successifs** de chaque logement et leurs **versements**. L'historique de chaque occupant est conservé, même après son départ.

## Fonctionnalités

- **Connexion** (identifiants définis dans `backend/.env`) avec deux rôles : **super administrateur** (vous) et **administrateurs**.
- **Super admin** : onglet « Administrateurs » (créer des admins avec leur mot de passe, réinitialiser un mot de passe, envoyer un lien par email, désactiver, supprimer) et **mot de passe oublié** par lien envoyé à votre email (`docs/ADMINISTRATION.md`).
- **Tableau de bord** : immeubles, taux d'occupation, liste des retards de paiement avec lien d'appel direct.
- **Immeuble** : création avec niveaux et chambres générés automatiquement (`A0` → chambres `A001`, `A002`…), puis correction à la main (ajouter un niveau, ajouter une chambre à un niveau).
- **Chambre** : occupant actuel (nom, pièce d'identité, téléphone, proches à joindre), **personnes déclarées** vivant dans le logement, versements et solde, départ de l'occupant, **historique** des anciens occupants.
- **Pièces d'identité** recto/verso en image ou PDF, stockées sur le disque du serveur **ou** sur Cloudflare R2 (voir `docs/STOCKAGE_ET_BACKUPS.md`).
- **Locataires** : recherche par nom, n° de pièce ou téléphone, historique complet des séjours.
- **Footer** avec page *Politique de confidentialité* (conservation des données après départ).

## Structure

| Dossier | Contenu |
|---|---|
| `backend/` | API FastAPI + SQLAlchemy + PostgreSQL (`backend/README.md`) |
| `frontend/` | Interface SvelteKit, SPA statique (`frontend/README.md`) |
| `infrastructure/` | Docker dev/prod, serveur sans Docker, backups, déploiement |
| `.github/workflows/` | CI/CD GitHub Actions |
| `docs/` | Architecture, déploiement, stockage & backups, clauses de bail |
| `uploads/` | Pièces d'identité en stockage local (non versionné) |

## Démarrage rapide (Docker)

```bash
cp backend/.env.example backend/.env      # configuration de l'API
cp frontend/.env.example frontend/.env    # configuration du frontend
make dev            # API :8000, frontend :5173, Postgres :5432, emails de test :8025
```

Sous Windows (PowerShell, sans `make`) :
```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
docker compose -f infrastructure/docker/docker-compose.dev.yml --env-file backend/.env up --build
```
Ouvrez http://localhost:5173 et connectez-vous avec `ADMIN_USERNAME` / `ADMIN_PASSWORD` de `backend/.env`. Des données de démonstration sont créées au premier lancement (`SEED_DEMO=false` pour les désactiver). Documentation interactive de l'API : http://localhost:8000/docs.

Sans Docker : voir `backend/README.md` et `frontend/README.md`.

## Du POC à la production

1. **POC (gratuit)** : Neon (base), Render ou Railway (API), Vercel/Netlify/Cloudflare Pages (frontend), Cloudflare R2 (pièces). Voir `docs/DEPLOIEMENT.md`.
2. **Production (serveur)** : seules les variables changent (`DATABASE_URL` Neon → variables `POSTGRES_*`), avec Docker **ou** Postgres installé directement. Les deux fonctionnent.
3. **CI/CD** : `git push` sur `main` → tests → redéploiement automatique (`.github/workflows/ci-cd.yml`).

## À faire avant la vraie production

- Changer `SECRET_KEY`, `ADMIN_PASSWORD`, mettre `SEED_DEMO=false`.
- Faire relire la politique de confidentialité et les clauses du bail (`docs/CLAUSES_CONTRAT.md`) par un juriste.
- Mettre en place HTTPS et une sauvegarde planifiée (`docs/STOCKAGE_ET_BACKUPS.md`).

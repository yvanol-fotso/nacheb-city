# Frontend (SvelteKit)

Site statique (SPA) : il se déploie sur Vercel, Netlify, Cloudflare Pages ou nginx.

## Démarrage local, dans l'ordre

Toutes les commandes se lancent depuis le dossier `frontend`. L'API doit déjà tourner sur http://localhost:8000.

| # | Commande | Ce qu'elle fait |
|---|---|---|
| 1 | `cp .env.example .env` (Windows : `Copy-Item .env.example .env`) | Crée la configuration (adresse de l'API, nom, devise). |
| 2 | `npm install` | Installe les dépendances dans `node_modules`. |
| 3 | `npm run dev` | Démarre le site sur http://localhost:5173 avec rechargement automatique. |

## Autres commandes

| Commande | Ce qu'elle fait |
|---|---|
| `npm run build` | Génère le site statique dans `build/`. Les variables `VITE_*` sont figées à ce moment. |
| `npm run preview` | Sert le dossier `build/` pour le tester. |

## Pages

`/login`, `/forgot-password`, `/reset-password`, `/` (mes immeubles), `/buildings/[id]` (vue d'ensemble, logements, locataires), `/rooms/[id]`, `/tenants`, `/tenants/[id]`, `/receipts/[id]`, `/contracts/[id]`, `/account`, `/admins` et `/journal` (super administrateur), `/privacy`.

## Configuration

Voir les commentaires de `.env.example` (adresse de l'API, nom de l'application, devise, indicatif WhatsApp).

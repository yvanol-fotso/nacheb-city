# Modèles de configuration par environnement

Copiez le modèle voulu en `backend/.env` (le frontend a son propre `frontend/.env`, voir `frontend/.env.example`) (ou collez ses valeurs dans les variables de l'hébergeur).

| Fichier | Quand | Base | Email | Pièces |
|---|---|---|---|---|
| `dev.env.example` | poste de développement (Docker) | Postgres Docker | Mailpit (aucun email réel) | disque local |
| `poc.env.example` | démo gratuite en ligne | Neon | Resend | Cloudflare R2 |
| `prod.env.example` | serveur définitif | Postgres du serveur (Docker ou installé) | SMTP (Resend vide) | disque local ou R2 |

Passer du POC à la production = remplacer les valeurs `DATABASE_URL` / `RESEND_API_KEY` par celles du modèle `prod`. Le code ne change pas.

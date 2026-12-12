# Architecture

```
Navigateur ── SvelteKit (SPA statique) ── HTTPS/JSON + JWT ──► FastAPI ──► PostgreSQL (Neon | Docker | installé)
                                                                  └────► Stockage pièces : disque local OU Cloudflare R2
```

## Hiérarchie des logements
Immeuble → Niveaux (`A0…An`, `B0…`, `AP0…`) → Logements. Le code d'un logement = code du niveau + numéro sur 2 chiffres (`B0` → `B007`, `B1` → `B103`, `AP0` → `AP001`). Types : chambre, studio, appartement.

## Traçabilité
Chaque arrivée crée un **séjour** (`Occupancy`) avec date d'entrée, loyer, caution. Le départ renseigne la date de sortie ; l'occupant actuel est celui sans date de sortie. Le locataire, ses proches, ses pièces et ses versements ne sont jamais supprimés. Un même locataire (même n° de pièce) qui revient est rattaché à sa fiche existante.

## Déclaration des personnes
Chaque séjour liste les personnes déclarées vivant avec le locataire (`CoOccupant`), modifiable à tout moment. Le nombre de personnes apparaît sur la vue de l'immeuble.

## Sécurité
- Authentification JWT, mots de passe hachés avec bcrypt ; toutes les routes sauf `/api/auth/login` et `/health` exigent un jeton.
- Pièces d'identité : jamais servies publiquement, uniquement via `/api/documents/{id}/file` avec jeton ; types et signature des fichiers vérifiés, taille limitée.
- CORS limité aux origines de `CORS_ORIGINS`.
- Deux rôles : `super_admin` (un seul, défini par l'environnement) et `admin`. Les sessions sont invalidées si le mot de passe change ou si le compte est désactivé.
- Limites connues du POC : pas de limitation de tentatives de connexion, jeton stocké dans `localStorage`.

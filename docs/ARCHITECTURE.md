# Architecture

```
Navigateur ── SvelteKit (SPA statique) ── HTTPS/JSON + JWT ──► FastAPI ──► PostgreSQL (Neon | Docker | installé)
                                                                  └────► Stockage pièces : disque local OU Cloudflare R2
```

## Hiérarchie des logements
Immeuble → Niveaux (`A0…An`, `B0…`, `AP0…`) → Logements. Le code d'un logement = code du niveau + numéro sur 2 chiffres (`B0` → `B007`, `B1` → `B103`, `AP0` → `AP001`). Le type (chambre, studio, appartement) est porté par chaque logement : un niveau peut donc être mixte, et la catégorie d'un immeuble (chambres, studios, appartements, mixte) se déduit de son contenu.

## Loyers
Chaque séjour a un loyer d'entrée et, au besoin, des changements datés par mois. Le dû de chaque mois est calculé avec le loyer en vigueur ce mois-là : augmenter le loyer ne modifie jamais les mois passés.

## Caution
La caution est un réglage de l'immeuble (`deposit_enabled`, désactivé par défaut). Désactivée, le champ n'est ni demandé ni affiché, et le serveur ignore toute valeur reçue. Activée, le formulaire d'entrée propose la caution (un mois de loyer par défaut), le départ propose la caution restituée (limitée à la caution versée) et le contrat comporte l'article correspondant.

## Départ d'un occupant
Libérer un logement renseigne la date de sortie, la remise des clés et une note. Le solde à la sortie compte chaque mois commencé en entier (du mois d'entrée au mois de départ). Un départ enregistré par erreur peut être annulé tant que le logement n'a pas de nouvel occupant. Deux séjours d'un même logement ne peuvent pas se chevaucher.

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

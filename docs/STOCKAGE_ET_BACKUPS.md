# Stockage des pièces d'identité et sauvegardes

## Deux modes, sans perte
| Variables `R2_*` | Où vont les **nouveaux** fichiers |
|---|---|
| vides | disque du serveur, dossier `uploads/` (`UPLOAD_DIR`) |
| renseignées | bucket Cloudflare R2 (S3 compatible, 10 Go gratuits) |

Chaque pièce enregistre en base **où elle est stockée** (`documents.backend` = `local` ou `r2`). Vous pouvez donc commencer en local, ajouter les clés R2 plus tard (ou l'inverse) : les anciens fichiers restent lisibles là où ils sont, les nouveaux vont sur le mode actif. Rien n'est perdu au changement.

Pour tout regrouper ensuite : `python -m app.migrate_storage --to r2` (ou `--to local`).

### Créer le bucket R2
1. Cloudflare → R2 → *Create bucket* (ex. `nacheb-pieces`), laissé **privé**.
2. *Manage R2 API Tokens* → créer un token *Object Read & Write* sur ce bucket.
3. Renseigner `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`.

> Sur Render ou Railway gratuits, le disque est **éphémère** : les fichiers locaux disparaissent à chaque redéploiement. Pour le POC hébergé, renseignez R2.

## Sauvegarde
```bash
./infrastructure/scripts/backup.sh
```
Produit `backups/AAAAMMJJ-HHMMSS/` avec :
- `db.sql.gz` : dump Postgres complet (inclut la table `documents` et donc l'emplacement de chaque pièce) ;
- `uploads-local.tar.gz` : pièces stockées sur le disque ;
- et met à jour `backups/r2-mirror/` : copie incrémentale du bucket R2 (jamais supprimée par la rétention).

Les deux modes sont toujours sauvegardés ensemble, quel que soit l'historique de configuration. Prérequis : `pg_dump`/`psql` (ou `DB_MODE=docker`) et `aws-cli` si R2 est utilisé.

### Restauration
```bash
./infrastructure/scripts/restore.sh backups/20261212-030000
```
Restaure la base, remet les pièces locales dans `uploads/` et resynchronise le bucket R2.

### Planifier (cron, serveur)
```
0 3 * * * cd /opt/nacheb && ./infrastructure/scripts/backup.sh >> /var/log/nacheb-backup.log 2>&1
```
Copiez ensuite régulièrement `backups/` hors du serveur (autre machine ou autre bucket).

Neon conserve aussi un historique de restauration (durée limitée en offre gratuite) : ne vous y fiez pas comme seule sauvegarde.

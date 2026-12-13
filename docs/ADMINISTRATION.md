# Comptes administrateurs

## Rôles
- **Super administrateur** : un seul compte, créé au démarrage depuis l'environnement (`ADMIN_USERNAME`, `ADMIN_PASSWORD`, `SUPERADMIN_EMAIL`). Il voit l'onglet **Administrateurs**. Il ne peut être ni supprimé ni désactivé depuis l'interface.
- **Administrateur** : accès à toute la gestion locative, mais pas à l'onglet Administrateurs.

## Ce que fait le super admin (onglet « Administrateurs »)
- Créer un administrateur (nom d'utilisateur, email facultatif, mot de passe de 8 caractères minimum, bouton « Générer »).
- Définir un nouveau mot de passe pour un admin (ses sessions ouvertes sont coupées) ou lui envoyer un lien de réinitialisation par email.
- Désactiver / réactiver / supprimer un admin.

## Journal d'activité
Le super administrateur voit dans « Journal » les 200 dernières actions : entrées, départs, versements ajoutés ou supprimés, modifications de fiches, suppressions d'immeubles, de niveaux ou de logements, gestion des comptes. Chaque versement affiche aussi qui l'a saisi.

## Mot de passe oublié (super admin ou admin)
Page `/forgot-password` → lien envoyé à l'email du compte (valable 30 min, usage unique) → page `/reset-password`. La réponse est identique que le compte existe ou non. Les sessions ouvertes sont fermées après le changement.

### Configurer l'envoi d'email : un fournisseur par environnement
Le fournisseur se choisit avec `MAIL_PROVIDER` (`smtp`, `resend`, `log` ou `auto`). Le code ne change jamais : on change seulement les variables.

| Environnement | Fournisseur | Variables |
|---|---|---|
| **Dev** (Docker) | Mailpit, intégré : aucun email réel, boîte de test sur http://localhost:8025 | rien à renseigner |
| **POC** | Resend | `MAIL_PROVIDER=resend`, `RESEND_API_KEY`, `MAIL_FROM=onboarding@resend.dev` |
| **Production** | SMTP de votre serveur ou fournisseur (Brevo, Gmail avec mot de passe d'application…) | `MAIL_PROVIDER=smtp`, `SMTP_HOST/PORT/USER/PASSWORD/SECURITY`, `MAIL_FROM` ; `RESEND_API_KEY` **vide** |

En mode `auto` : Resend si `RESEND_API_KEY` est rempli, sinon SMTP si `SMTP_HOST` est rempli, sinon le lien est écrit dans les logs. Pour le POC, Resend sans domaine vérifié n'envoie qu'à l'email du propriétaire du compte Resend : suffisant pour votre email de super admin. À ma connaissance, Render gratuit bloque le SMTP sortant : d'où Resend (API HTTPS) pour le POC.
Des modèles complets sont fournis dans `infrastructure/env/` (`dev`, `poc`, `prod`). Renseignez aussi `FRONTEND_URL`, qui sert à construire le lien.

## Si vous perdez l'accès à l'email
Sur le serveur : mettez `SUPERADMIN_EMAIL` à une adresse que vous contrôlez, redémarrez, puis refaites « Mot de passe oublié ». Si l'email est inutilisable, mettez `RESET_SUPERADMIN_PASSWORD=true` et un nouveau `ADMIN_PASSWORD`, redémarrez, connectez-vous, puis remettez `RESET_SUPERADMIN_PASSWORD=false`. Seule une personne ayant accès à la configuration du serveur peut le faire.

## Bases créées avant cette version
Les colonnes manquantes (`email`, `role`, `is_active`, `token_version`) sont ajoutées automatiquement au démarrage ; le compte existant devient super admin.

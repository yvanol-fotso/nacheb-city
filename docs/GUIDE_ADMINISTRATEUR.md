# Guide de l'administrateur (gérant)

Ce guide explique comment gérer vos immeubles au quotidien. Les captures montrent des données de démonstration.

## 1. Se connecter

Ouvrez l'adresse du site et saisissez le nom d'utilisateur et le mot de passe que le super administrateur vous a remis. L'œil à droite du mot de passe permet de l'afficher.

![Connexion](captures/01-connexion.png)

**Mot de passe oublié ?** Cliquez sur le lien, saisissez votre nom d'utilisateur ou votre email : un lien vous est envoyé (valable 30 minutes, utilisable une fois). Si vous n'avez pas d'email enregistré, demandez au super administrateur de vous donner un nouveau mot de passe.

![Mot de passe oublié](captures/02-mot-de-passe-oublie.png)

Votre mot de passe se change dans **votre nom d'utilisateur** (en haut à droite) : « Mon compte ».

## 2. Le tableau de bord : mes immeubles

La page d'accueil liste vos immeubles. Chaque carte indique :

- le nom, la ville et le quartier, et une étiquette : **Chambres**, **Studios**, **Appartements** ou **Mixte** ;
- ce que contient l'immeuble (par exemple « 11 chambres, 2 studios, 4 appartements ») ;
- une barre d'occupation et « 10 logements occupés sur 17 » ;
- l'argent **encaissé ce mois-ci** pour cet immeuble ;
- le nombre de **retards de paiement**.

En bas, la liste des immeubles qui ont des retards, avec le montant dû. **Cliquez sur un immeuble** pour ouvrir son tableau de bord.

![Tableau de bord](captures/03-tableau-de-bord.png)

## 3. Le tableau de bord d'un immeuble

L'onglet **Vue d'ensemble** montre, pour cet immeuble seulement :

- les logements occupés et libres, le nombre de locataires, l'argent encaissé ce mois sur les loyers attendus, les retards ;
- un **cercle** : logements occupés à jour, occupés en retard, libres ;
- l'occupation par type (chambres, studios, appartements) ;
- un **graphique** des loyers attendus et encaissés sur 6 mois ;
- la liste des **retards**, avec le téléphone à appeler et un lien **Relancer** par WhatsApp (seulement si le locataire a un numéro WhatsApp) ;
- l'**export des versements d'un mois** en fichier CSV, qui s'ouvre dans Excel.

![Vue d'ensemble d'un immeuble](captures/05-immeuble-vue-ensemble.png)

## 4. Ajouter un immeuble

Sur le tableau de bord, cliquez sur **Ajouter un immeuble**.

1. Donnez le nom et « Ville et quartier ».
2. Activez l'interrupteur **Cet immeuble demande une caution aux locataires** seulement si c'est le cas (voir plus bas).
3. Choisissez le type de logements : **Chambres**, **Studios**, **Appartements** ou **Mixte** (les libellés changent selon votre choix).
4. Indiquez les loyers.
5. Décrivez les niveaux : un **préfixe** (par exemple A), le **nombre de niveaux** et le **nombre de logements par niveau**. Exemple : préfixe A, 3 niveaux, 5 chambres donne les niveaux A0, A1, A2 et les chambres A001 à A005, A101 à A105, etc.
6. Si un niveau est différent des autres, cliquez sur **Ajouter un groupe de niveaux**.

![Ajouter un immeuble](captures/04-ajouter-immeuble.png)

### Avec ou sans caution

Tous les immeubles ne demandent pas de caution : elle se règle **immeuble par immeuble**.

- **Désactivée** (par défaut) : le champ « Caution » n'existe nulle part dans l'immeuble (ni à l'arrivée, ni au départ, ni dans le contrat).
- **Activée** : le champ **Caution** apparaît à l'enregistrement d'un locataire (prérempli avec un mois de loyer), puis au départ pour noter la caution restituée. Le contrat comporte un article « caution » et la vue d'ensemble affiche les **cautions détenues**.

Pour changer plus tard : **Modifier l'immeuble**, puis l'interrupteur. Les cautions déjà enregistrées ne sont pas supprimées.

![Modifier l'immeuble](captures/22-modifier-immeuble.png)

## 5. Les logements d'un immeuble

L'onglet **Logements** affiche chaque niveau et chaque logement : vert = occupé, rouge = en retard, gris = libre. Dans un immeuble mixte, des boutons permettent de n'afficher qu'un type. Cliquez sur un logement pour l'ouvrir.

![Logements](captures/06-immeuble-logements.png)

**Modifier un niveau** : renommer le niveau (les codes des logements suivent), y ajouter des chambres, studios ou appartements, ou le supprimer s'il n'a jamais eu d'occupant. Le bouton **Modifier l'immeuble** change le nom et l'adresse.

![Modifier un niveau](captures/07-modifier-niveau.png)

## 6. Enregistrer un nouvel occupant

Ouvrez un logement **libre**, puis remplissez « Enregistrer un nouvel occupant ».

- **Locataire déjà connu** (il est déjà venu) : tapez son nom ou son numéro de pièce, choisissez-le dans la liste : son historique est conservé.
- Sinon, saisissez le nom, le numéro de pièce, le téléphone et le **WhatsApp** (cochez « Le téléphone est aussi sur WhatsApp » si c'est le même numéro).
- Ajoutez **au moins un proche** à joindre, avec son lien (père, mère, frère…).
- **Personnes qui vivront avec lui** : déclarez chacune. Toute personne qui vit dans le logement doit être déclarée.
- Joignez le **recto et le verso** de la pièce d'identité (image ou PDF).

Si l'immeuble demande une caution, le champ **Caution** apparaît (prérempli avec un mois de loyer) :

![Nouvel occupant, immeuble sans caution](captures/15-logement-libre.png)

![Nouvel occupant, immeuble avec caution](captures/20-logement-libre-caution.png)

## 7. Suivre un occupant

La page d'un logement occupé regroupe : l'occupant, ses proches, les personnes déclarées, les **versements** et l'historique des anciens occupants.

- **Enregistrer un versement** : montant, date, mois concerné, moyen de paiement. Chaque versement indique qui l'a saisi.
- **Reçu** : le bouton « Reçu » d'un versement ouvre un reçu à imprimer, avec les signatures.
- Le solde se calcule tout seul : chaque mois commencé est dû. « Avance » s'affiche si le locataire a payé davantage.

![Logement occupé](captures/09-logement-occupe.png)

![Reçu](captures/14-recu.png)

## 8. Changer le loyer

Bouton **Changer le loyer** : saisissez le nouveau montant et le mois à partir duquel il s'applique. **Les mois déjà passés gardent l'ancien loyer.** L'historique des loyers est affiché, et un changement fait par erreur peut être supprimé.

![Changer le loyer](captures/11-changer-loyer.png)

## 9. Générer un contrat de bail

Bouton **Contrat de bail** : indiquez le nom du bailleur, sa pièce d'identité, son téléphone et le lieu de signature. Ces informations sont retenues pour l'immeuble. Le contrat se génère avec les informations du locataire, du logement, du loyer, de la caution et des occupants déclarés ; cliquez ensuite sur **Imprimer le contrat**.

![Formulaire du contrat](captures/12-contrat-formulaire.png)

![Contrat de bail](captures/13-contrat.png)

Le contrat est un modèle : faites-le relire par un juriste avant de l'utiliser.

## 10. Libérer un logement (départ)

Bouton **Libérer le logement** : choisissez la date de départ. L'écran calcule ce qui reste à payer (chaque mois commencé est compté en entier), permet de noter la **remise des clés**, la **caution restituée** et une remarque sur l'état des lieux. Le logement redevient libre ; l'historique de l'occupant reste consultable.

**Immeuble sans caution** : pas de champ caution.

![Libérer le logement, sans caution](captures/10-liberer-logement.png)

**Immeuble avec caution** : l'écran propose un montant à restituer (la caution moins les loyers impayés), modifiable.

![Libérer le logement, avec caution](captures/21-liberer-logement-caution.png)

Un départ enregistré par erreur s'annule avec **Annuler ce départ**, tant qu'un nouvel occupant n'est pas arrivé.

## 11. Les locataires

L'onglet **Locataires** d'un immeuble, et le menu **Locataires**, listent les locataires par immeuble. Filtrez par immeuble, par statut (actuels ou anciens) et recherchez par nom, numéro de pièce ou téléphone. Le tableau a une hauteur fixe : faites-le défiler.

![Locataires](captures/16-locataires.png)

![Locataires d'un immeuble](captures/08-immeuble-locataires.png)

La **fiche d'un locataire** montre son identité, ses proches, ses pièces d'identité et tous ses séjours. Le bouton **Modifier la fiche** corrige ses informations.

![Fiche locataire](captures/17-fiche-locataire.png)

## 12. Sur téléphone et tablette

L'application s'adapte à tous les écrans : ordinateur, tablette et téléphone (Android et iPhone). Rien à installer : ouvrez simplement l'adresse du site dans le navigateur.

Sur téléphone :

- le menu se replie sous le bouton **Menu** ;
- les tableaux s'affichent en **cartes** (une carte par ligne) ;
- les fenêtres (départ, loyer, contrat…) prennent tout l'écran, avec une croix **×** pour fermer ;
- les boutons et les champs sont agrandis pour le doigt.

![Accueil sur téléphone](captures/mobile-01-accueil.png)

![Menu sur téléphone](captures/mobile-02-menu.png)

![Logement sur téléphone](captures/mobile-03-logement.png)

![Locataires sur téléphone](captures/mobile-04-locataires.png)

Sur tablette, l'écran garde la même présentation que sur ordinateur, avec le menu replié.

![Immeuble sur tablette](captures/tablette-01-immeuble.png)

**Ajouter l'application à l'écran d'accueil** (comme une application) :

- iPhone, avec Safari : bouton Partager, puis « Sur l'écran d'accueil » ;
- Android, avec Chrome : menu ⋮, puis « Ajouter à l'écran d'accueil » ou « Installer l'application ».

## Bonnes pratiques

- Enregistrez les versements le jour même.
- Déclarez toutes les personnes qui vivent dans le logement.
- Ne partagez jamais votre mot de passe : chaque action est enregistrée au nom de la personne connectée.
- Déconnectez-vous sur un ordinateur partagé.

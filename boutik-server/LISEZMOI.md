# BoutikTak — mise en ligne

BoutikTak est une caisse, un stock et un contrôle des vendeurs, dans une seule appli. Ce dossier contient :

- `public/` : l'appli elle-même ;
- `server.js` : le petit serveur qui synchronise la boutique et le téléphone du propriétaire. Il n'a besoin d'aucune dépendance (Node 18 ou plus).

## Mettre en ligne sur Render

1. Mettez ce dossier dans un dépôt GitHub.
2. Sur Render, créez un **New → Web Service** et choisissez le dépôt.
3. Réglages :
   - Runtime : **Node**
   - Build command : *(laisser vide)*
   - Start command : `node server.js`
4. **Variables d'environnement** (Settings → Environment) :
   - `ADMIN_PASSWORD` : votre mot de passe pour la console éditeur (**10 caractères minimum**). Sans lui, la console est désactivée.
   - `SUPPORT_CONTACT` : ce que voient vos clients quand leur abonnement expire, par exemple `Egalyx — WhatsApp +225 07 00 00 00 00`.
   - `TRIAL_DAYS` : jours d'essai gratuit (défaut 14) · `GRACE_DAYS` : jours de tolérance après expiration (défaut 7).
5. **Important, pour ne pas perdre les données :** ajoutez un **Disk** (Settings → Disks), monté sur `/var/data`. Ajoutez ensuite la variable d'environnement `DATA_DIR=/var/data`.
   Sur l'offre gratuite de Render, il n'y a pas de disque : les données en ligne sont effacées à chaque redémarrage. Les téléphones gardent malgré tout leur copie et la renvoient.
6. Adresses :
   - `https://votre-adresse/` : le **site vitrine** de BoutikTak (tarif, contact, liens des stores) ;
   - `https://votre-adresse/app/` : l'**appli web**, à ouvrir dans Chrome sur le téléphone puis « Installer l'appli » ;
   - `https://votre-adresse/fabio` : votre **console éditeur** (adresse secrète, réglable avec `ADMIN_PATH`) ;
   - `https://votre-adresse/confidentialite` : la **politique de confidentialité**, demandée par Google et Apple.

## Premier démarrage

1. **Téléphone de la boutique :** créez la boutique, puis allez dans Plus → Paramètres → « Mettre ma boutique en ligne ».
2. Touchez « Connecter un autre téléphone » : un QR code s'affiche.
3. **Téléphone du propriétaire :** ouvrez la même adresse, touchez « Rejoindre ma boutique » et scannez ce QR code.

Le code de jumelage donne accès à toute la boutique. Ne le partagez qu'avec vos propres téléphones.

## Tester sur un ordinateur

```
node server.js
```

Puis ouvrez http://localhost:3000. Le port se change avec la variable `PORT`.

## Fonctions paramétrables

Dans Plus → **Fonctions de l'appli**, le propriétaire active ou coupe chaque module : crédit, Mobile Money, carton et kilo, prix de gros, marchandage, remises, photos, ouverture de caisse, comptage à l'aveugle, référence MoMo obligatoire, vérification MoMo, dépenses, fournisseurs, imprimante Bluetooth, annonces vocales, plusieurs boutiques. On y choisit aussi la langue des écrans vendeurs : français, anglais, kiswahili, hausa, wolof, bambara, dioula, lingala, ou une autre langue à écrire soi-même. Les traductions africaines sont des propositions à faire relire ; chaque phrase se corrige dans « Traductions ».

## Imprimante Bluetooth

Elle fonctionne avec les mini-imprimantes de tickets 58 mm de type ESC/POS, dans **Chrome sur Android**. La plupart sont compatibles. Testez d'abord avec « Page de test » dans Paramètres.

Sur iPhone, l'impression Bluetooth n'est pas possible : le navigateur ne le permet pas.

## Console éditeur (super-admin)

Elle se trouve à l'adresse `https://votre-adresse/fabio`, protégée par `ADMIN_PASSWORD` (identifiant `admin`). Après 6 mots de passe faux, l'accès est bloqué 15 minutes.

**Adresse secrète** : `/admin` n'existe pas (les robots la testent partout). Pour changer l'adresse, ajoutez sur Render la variable `ADMIN_PATH` (lettres, chiffres, - et _), par exemple `ADMIN_PATH=espace-k7r2x9` → `https://votre-adresse/espace-k7r2x9`. Ne la publiez nulle part.

- **Liste de toutes les boutiques clientes :** activité, ventes des 30 derniers jours, téléphones connectés, fiche client.
- **Abonnements :**
  - chaque nouvelle boutique a un essai gratuit ;
  - vous enregistrez un paiement (1, 3, 6 ou 12 mois), ce qui prolonge l'abonnement ;
  - vous pouvez offrir des jours, suspendre une boutique ou relancer le client sur WhatsApp.
- **Si l'abonnement expire** (après le délai de grâce) ou si la boutique est suspendue, ses téléphones **continuent de vendre** mais ne se synchronisent plus. Le commerçant voit un message avec votre contact.
- **Nouveau code de jumelage :** en cas de téléphone perdu ou de code divulgué. Tous les téléphones de la boutique devront se reconnecter.
- **Vos revenus** du mois et au total, et un export Excel de vos clients.

## Connexion par visage ou empreinte (propriétaire)

Dans Plus → Paramètres → Sécurité → « Activer sur ce téléphone ». Le téléphone utilise ce qu'il sait faire : Face ID, l'empreinte, le visage sous Android, ou à défaut son code de verrouillage. BoutikTak ne voit et ne stocke jamais le visage ni l'empreinte. Il faut une adresse en https, ce qui est le cas sur Render.

À activer uniquement sur le téléphone du propriétaire : toute personne enregistrée dans ce téléphone pourrait entrer. Le code secret reste toujours valable en secours.

## Site vitrine

Les textes sont dans `public/site.html`. Le prix, le WhatsApp commercial, l'e-mail, le nom de l'éditeur et les liens Google Play et App Store se règlent dans **la console → Réglages**, sans toucher au code.

## Application mobile (stores)

Voir le dossier `boutik-mobile` et son guide `GUIDE-STORES.md`.

## Assistant

L'assistant (bouton ✦ en haut de l'appli) répond **sans internet** :
- aux questions sur les ventes, le bénéfice, le stock, les vendeurs, les crédits et les fournisseurs ;
- aux questions sur l'utilisation de l'appli ;
- avec des **conseils** calculés sur les vrais chiffres.

Un vendeur n'obtient jamais les marges, les prix d'achat ni l'argent attendu.

**Option IA en ligne (facultative)** pour les questions libres :
1. Créez une clé API sur console.anthropic.com.
2. Sur Render, ajoutez la variable `ANTHROPIC_API_KEY`.
3. Facultatif : `AI_MODEL` (défaut `claude-haiku-5-5`) et `AI_DAILY_LIMIT` (questions par boutique et par jour, défaut 60).
4. Chaque boutique active ensuite « Assistant IA en ligne » dans Fonctions.

Les questions en ligne sont facturées par Anthropic sur votre compte : gardez une limite par jour.

## Tarifs, codes promo et facturation

Tout se règle dans la console (`/fabio`) → **Réglages**, et s'applique partout : site, appli, relances WhatsApp.
- **Prix catalogue** : il s'affiche barré (défaut 25 000).
- **Prix actuel** : 20 000 par mois.
- **Prix annuel** : défaut 200 000.
- **Codes promo** :
  - remise en FCFA, « par mois » ou « une fois » ;
  - date de fin et nombre maximum d'utilisations ;
  - le compteur d'utilisations monte à chaque paiement enregistré.
  - Le commerçant saisit le code dans l'appli (Paramètres → Mon abonnement BoutikTak), ou vous l'appliquez dans sa fiche.
- **Mensuel ou annuel** : à choisir boutique par boutique, dans sa fiche → **Formule**. Le montant à encaisser est calculé tout seul.

## Matériel en vente

Ajoutez dans Réglages les imprimantes et les rouleaux d'étiquettes que vous vendez : nom, prix, description, photo. Ils s'affichent :
- dans l'appli (Plus → Imprimantes et étiquettes) ;
- sur le site, avec un bouton pour commander sur votre WhatsApp commercial.

## Comptage par photo (IA)

Même clé `ANTHROPIC_API_KEY` que l'assistant. Le commerçant active « Comptage par photo (IA) » dans Fonctions. Dans le scanner, le bouton **Compter (IA)** estime le nombre d'articles sans étiquette :
- l'IA reçoit aussi les photos des produits enregistrées dans Stock (12 au plus, en petit format) pour ne pas confondre les variantes ;
- le résultat est corrigeable, puis passe par le **recensement** normal : le patron voit les écarts et coche ce qu'il corrige, et un vendeur l'envoie au patron ;
- chaque comptage par photo est noté dans le journal. Le scanner compte aussi, sans IA, les étiquettes QR visibles.

## Suppression de compte (obligatoire pour Google Play et l'App Store)

- **Dans l'appli :** le propriétaire va dans Paramètres → Compte → Supprimer mon compte. La boutique est effacée du serveur et du téléphone.
- **Sur le web :** `/suppression-compte`, avec le code de la boutique, ou par une demande. Les demandes apparaissent en haut de votre console : vérifiez l'identité, supprimez la boutique (fiche → Supprimer la boutique), puis marquez la demande traitée, sous 30 jours.
- Chaque suppression est notée dans `_deletions.json`, avec la date et le moyen utilisé, sans les données de la boutique.

## Alertes et notifications

- **Dans l'appli** : la cloche en haut (patron) affiche ce qui demande son attention :
  - stock bas, ruptures, surstock, péremptions ;
  - ventes à perte, grosses remises, ventes hors horaires, retours ;
  - manques et caisses pas fermées, annulations, Mobile Money à vérifier ;
  - produits qui ne se vendent plus.

  Le patron règle les seuils et les horaires.
- **Sur le téléphone, appli fermée** : le serveur envoie la notification dès qu'un téléphone de la boutique synchronise l'événement. Il vérifie aussi, toutes les 5 minutes, les caisses pas fermées à l'heure et envoie le point du matin vers 8 h.
  - Version web installée (Android, iPhone installé sur l'écran d'accueil) : rien à configurer. Les clés sont créées au premier démarrage dans `DATA_DIR/_vapid.json`. **Ne supprimez pas ce fichier**, sinon chaque patron devra réactiver les notifications.
  - Application des stores : variable `FCM_SERVICE_ACCOUNT` (voir `boutik-mobile/GUIDE-STORES.md`, étape 4 bis).
- Les heures des règles sont celles du téléphone du patron (fuseau envoyé par l'appli).

## Numéros de lot

À activer dans Fonctions.
- **À la réception** : n° de lot et date de péremption pour chaque produit.
- **À la vente** : sortie automatique du lot qui périme le plus tôt, ou du lot dont on scanne l'étiquette (`P0007-L2`).
- **Fiche produit** : reste par lot, et étiquette du lot à imprimer.
- **Annulations et retours** : la marchandise retourne dans son lot d'origine.

## Équipe de la console (plusieurs personnes)

- **Compte principal** : identifiant `admin` + mot de passe `ADMIN_PASSWORD` (Render). C'est le vôtre. Il a tous les droits, ne peut pas être supprimé, et son mot de passe se change dans Render.
- **Autres comptes** : console → **Équipe** → *Ajouter une personne*. Indiquez le nom, l'identifiant, le rôle et un mot de passe de 10 caractères minimum (bouton « Créer » pour en générer un). Transmettez l'adresse `/admin`, l'identifiant et le mot de passe à la personne. Elle pourra ensuite changer son mot de passe (« Mon mot de passe »).

| Rôle | Peut |
|---|---|
| Super admin | Tout : tarifs, codes promo, matériel, suspensions, suppressions, équipe, journal |
| Commercial | Voir les boutiques et l'argent encaissé, enregistrer les paiements, relancer, changer la formule et le code promo, modifier la fiche client |
| Support | Voir les boutiques (sans les paiements), modifier la fiche client, créer un nouveau code de connexion, traiter les demandes de suppression |
| Lecture seule | Consulter, sans rien modifier |

- **Couper un accès** : Équipe → *Modifier* → décocher « Compte actif ». La personne est déconnectée tout de suite.
- **Journal** : chaque connexion (et chaque essai refusé), chaque paiement, changement de formule, nouveau code, réglage et compte modifié, avec qui et quand.
- Les comptes sont dans `DATA_DIR/_admins.json` (mots de passe chiffrés) et le journal dans `_audit.json`. Ils sont inclus dans vos sauvegardes du dossier de données.

## Apparence
- Thème « Ivoire signature » par défaut, « Onyx & Or » en mode nuit : Paramètres → Apparence (Jour / Nuit / Automatique), ou Plus → Mode nuit. Réglage propre à chaque téléphone.
- Icône et écrans de démarrage : boutik-mobile/assets (splash.png clair, splash-dark.png nuit). Régénérer avec `npm run icons`.

## Photos et rayons
- Jusqu'à 3 photos par article (vignette 240 px pour la caisse, grande image 900 px pour agrandir et partager), une photo par couleur pour les modèles à tailles et couleurs.
- Les photos sont rangées dans IndexedDB sur le téléphone et sur le serveur dans DATA_DIR/photos/<boutique>/ (routes /api/photo/put et /api/photo/get). Elles sont effacées avec la boutique.
- Sous-catégories facultatives par rayon (boutons à la caisse), ventes et marge par rayon à l'accueil et dans le dossier comptable (onglet « Par rayon »).
- Crédits clients : acompte, paiement en 1 à 6 fois (semaine, 2 semaines, mois), échéancier par client, retards, relances WhatsApp/SMS journalisées, alerte dans l'appli et dans le point du matin (notification).

## Encaisser les abonnements
- Console → Réglages → « Où vos clients vous paient » : lien Wave Business, numéros Orange / MTN / Moov, virement. Affiché dans l'appli (Android, web) avec une référence BTK-xxxxxx et le montant. Après réception, Console → boutique → « Enregistrer un paiement ».
- Console → Réglages → Abonnements : activer/désactiver l'abonnement payant pour tout le monde, durée de l'essai et du délai de grâce (prioritaires sur TRIAL_DAYS / GRACE_DAYS). Fiche boutique : « Offrir » (gratuit, jamais bloquée), « Suspendre », « Offrir des jours d'essai », « Enregistrer un paiement ».

## Commandes de la vitrine : notifications et équipe (déc. 2026)
- **Qui reçoit** : le patron, plus chaque vendeuse cochée dans Équipe → sa fiche → « Reçoit les commandes en ligne » (option « seulement pendant son service »). Les autres alertes (manques de caisse, ventes à perte…) ne vont plus que sur les téléphones du patron.
- **Rapide** : appli ouverte, les téléphones de l'équipe vitrine vérifient les commandes toutes les 7 s (route `/api/vitrine/pending`) ; appli fermée, notification push qui reste affichée et vibre (tag `vo-…`).
- **Prise en charge** : « Je m'en occupe » (route `/api/vitrine/claim`) ; les autres voient « Prise par … ».
- **Sans réponse** : rappel à l'équipe après 2 min, alerte au patron après le délai choisi (3, 5, 10 ou 15 min) dans Plus → Commandes en ligne.
- Nouvel écran **Commandes en ligne** (`/app/#commandes`), ouvert directement depuis la notification.

## Vitrine « Prestige » (déc. 2026)

- Nouveau style par défaut de la vitrine, pour les boutiques et les restaurants : fond ivoire, grande typographie serif, filets dorés, bandeau défilant (délai, paiement, ville), mise en scène des photos à l'accueil, catalogue aéré.
- Boutique : 4 modèles dans Vitrine › Style : **Prestige** (clair, par défaut), **Prestige nuit** (noir et or), **Classique** (l'ancien style sombre), **Arche** (Vitrine Pro).
- Restaurant : **Prestige** (carte élégante, rubriques numérotées, pointillés jusqu'au prix) ou **Classique**. Le bouton soleil/lune passe en Noir & Or. Par défaut, le menu Prestige s'ouvre en clair.
- Nouveaux champs dans Présentation : **Phrase signature** et **Signée par** (citation affichée au-dessus de « La boutique » / « Le restaurant »). Les horaires du restaurant s'affichent dans le bloc « Le restaurant ».
- Côté serveur : `vitPublic` renvoie `skin` (`prestige`, `nuit`, `classic`), `quote`, `quoteBy`. Cache du service worker : `boutik-v82`.

## Page d'accueil « vrai site » (déc. 2026)

- Vitrine › **Page d'accueil** : interrupteur pour l'activer, puis 7 blocs à remplir. Chaque bloc n'apparaît sur la vitrine que s'il est rempli.
  1. Grande photo d'accueil : jusqu'à 5 photos qui défilent, petit titre, grand titre, phrase, texte du bouton.
  2. Nos univers : une carte photo par catégorie (photo au choix, sinon celle d'un produit).
  3. Nos coups de cœur : jusqu'à 10 produits.
  4. Notre histoire : photo, titre, texte, signature.
  5. Galerie : jusqu'à 6 photos.
  6. Infos pratiques : adresse, lien Google Maps, horaires, téléphone.
  7. Réseaux sociaux : Instagram, TikTok, Facebook.
- Chaque emplacement photo accepte une photo du téléphone ou un **visuel de la bibliothèque** (21 motifs wax, kente, bogolan, soie, raphia). Les visuels sont dessinés par l'appli (clé `lib:motif:n`), sans fichier ni droits.
- La vitrine gagne un menu ☰ plein écran, un en-tête transparent sur la grande photo, une section « Nous trouver » et un pied de page. Fonctionne aussi en mode restaurant.
- Serveur : `vitPublic` renvoie `home` (nettoyé par `vitHome`) ; les photos de la page d'accueil sont autorisées dans `/v/:slug/p/:id.jpg`. Cache du service worker : `boutik-v83`.

## Styles de la page d'accueil (déc. 2026)

- Vitrine › Page d'accueil › **Style de la page** : Prestige (plein écran), **Atelier** (magazine de mode, nom géant qui chevauche la photo, sections numérotées), **Galerie** (blanc musée, photos encadrées avec cartel), **Nuit dorée** (noir, cadre et titres dorés, arches). Champ `home.look` : `prestige`, `atelier`, `galerie`, `nuit`.
- L'interrupteur « Activer la page d'accueil » est aussi directement sur la carte Page d'accueil, avec le bouton « Personnaliser ».
- Cache du service worker : `boutik-v84`.

## Caisse « Prestige » (déc. 2026)

- Nouveau style de l'appli (caisse, accueil, stock, tables, panier, ordinateur), dans le même esprit que la vitrine Prestige : ivoire, titres en serif, filets fins, or. En mode nuit : noir et or.
- Activé par défaut. Chaque téléphone peut revenir au style d'avant : Plus › Affichage › **Style Prestige** (réglage enregistré sur le téléphone, clé `boutik_style`).
- Cache du service worker : `boutik-v85`.

## Suivi de commande sans compte (déc. 2026)

- Le client n'a jamais besoin de compte. Après sa commande, la vitrine affiche « Copier mon lien de suivi » (`/v/<boutique>?o=<id>`) : ce lien ouvre l'état de la commande depuis n'importe quel téléphone.
- Le message WhatsApp que le client envoie à la boutique contient ce lien.
- Côté caisse : après l'encaissement d'une commande de la vitrine, bouton vert « Prévenir … : commande confirmée » (message WhatsApp prêt, avec le lien de suivi). Les messages « en route » et « livrée » (Livraisons) contiennent aussi le lien ; à « Livrée », l'appli propose de prévenir le client.
- Cache du service worker : `boutik-v86`.

## Coursiers Yango (préparé, inactif tant qu'il n'y a pas de clé)

- Variables Render : `YANGO_TOKEN` (jeton OAuth fourni par Yango Delivery avec le compte entreprise), facultatif `YANGO_HOST` (par défaut `https://b2b.delivery.yango.tech` ; l'ancienne adresse est `https://b2b.taxi.yandex.net`) et `YANGO_CLASS` (par défaut `courier`, sinon `express`).
- Sans `YANGO_TOKEN`, rien ne change : la carte « Coursiers Yango » des Réglages indique « Pas encore activé ».
- Avec la clé : Réglages › Coursiers Yango (adresse, repère, « La boutique est ici »), puis Livraisons › « Commander un coursier Yango » : prix et délai avant de confirmer, coursier (nom, véhicule, plaque), statut mis à jour toutes les 45 s, annulation (gratuite avant l'arrivée du coursier). Quand le colis est récupéré, la livraison passe « En route » toute seule ; « Livrée » reste à confirmer par la boutique.
- Vitrine : bouton « Partager ma position » au moment de commander (position GPS envoyée avec la commande). Sinon, la caissière colle le lien Google Maps ou la position WhatsApp du client.
- Le client voit « Coursier Yango · … » sur sa page de suivi.
- Routes : `POST /api/yango/status|price|order|info|cancel` (authentifiées par la clé de la boutique). Méthodes Yango utilisées : `check-price`, `claims/create`, `claims/info`, `claims/accept`, `claims/cancel-info`, `claims/cancel`. À valider avec Yango Côte d'Ivoire au moment de l'ouverture (classe de véhicule, encaissement à la livraison, facturation).
- Cache du service worker : `boutik-v87`.

## Ajustements (janv. 2027)

- Caisse : choix visuel « Style de la caisse » (Classique / Prestige) dans Plus › Affichage et dans Réglages › Apparence, réglé par téléphone.
- Caisse Prestige : les photos des produits s'affichent de nouveau dans les bulles (Stock, listes).
- Vitrine : à la commande, le client donne son adresse **ou** partage sa position (l'un ou l'autre suffit). Dans l'appli, « 📍 Voir sur la carte » sur la commande et la livraison ; la position part aussi dans le message WhatsApp au livreur.
- Page d'accueil activée par défaut (désactivable) : visuel standard tant que le commerçant n'a pas mis ses photos (soie pour une boutique, raphia pour un restaurant) ; dans « Explorer », les rayons sans photo ont un émoji selon leur nom (🥫 Alimentation, 🥤 Boissons, 🧴 Hygiène, 👗 Vêtements…) sur fond coloré.
- Cache du service worker : `boutik-v88`.

## Corrections issues du test terrain (janv. 2027)

- Serveur : pages et scripts envoyés compressés (gzip) : l'appli passe de 972 Ko à 325 Ko au premier chargement (10,6 s → 3,8 s en 3G lente), la vitrine de 269 Ko à 98 Ko.
- Caisse Prestige : la carte « Pour commencer » était illisible (texte blanc sur fond ivoire) ; corrigé.
- Le bandeau « commandes en ligne » ne cache plus le bouton « Encaisser » : il se place au-dessus du panier. Texte du bandeau qui se chevauchait : corrigé.
- Caisse Prestige : les produits sans photo ont une grande tuile colorée avec leurs initiales.
- Cache du service worker : `boutik-v89`.

## Facilité de prise en main (v90)

- Création de boutique : choix du **pays** (drapeau). Il fixe la monnaie, l'indicatif WhatsApp et les Mobile Money proposés. Le fuseau horaire sert seulement à présélectionner le pays.
- Deux questions à la création : « Faites-vous crédit ? » et « Livrez-vous ? ». Un oui active la fonction directement.
- Exemples décochés par défaut, renommés « Essayer d'abord avec des exemples ». En mode essai, un bandeau « Commencer pour de vrai » efface les produits, la vendeuse et les ventes d'essai (les réglages restent).
- La question « Imprimer les étiquettes ? » ne s'affiche que si une imprimante est configurée ou si des étiquettes ont déjà été imprimées.
- Encaisser : bouton « Compte juste · montant » en haut, toujours visible sur petit écran.
- Caisse vide : gros bouton « Ajouter mon premier produit » et « Dire le produit à voix haute ».
- Alertes : au-delà de 3 ruptures (ou stocks bas), une seule alerte groupée. Badge plafonné à « 9+ ».
- Style Prestige : plus aucun texte sous 12 px.
- Numéros WhatsApp : indicatif ajouté selon le pays de la boutique (225, 221, 237…).
- Cache du service worker : `boutik-v90`.

## Face ID et assistant complet (v91)

- Après une connexion par code, l'appli propose « Entrer avec Face ID (ou votre visage / votre empreinte) la prochaine fois ? ». « Plus tard » : reposé 7 jours après ; au bout de 3 refus, plus jamais. Proposé aussi aux vendeuses si la propriétaire l'autorise. Juste après la création de la boutique, pas besoin de retaper le code.
- Assistant : mode d'emploi intégré de plus de 90 sujets (toutes les fonctions, la vitrine, Yango, Face ID, codes oubliés, sauvegarde, abonnement…), compris même avec des phrases simples ou des fautes. Chaque réponse dit si la fonction est active et propose « Activer maintenant » ou « Ouvrir ».
- « Tout ce que fait l'appli » : liste de toutes les fonctions, avec celles déjà actives.
- Question pas comprise : l'assistant propose les 3 sujets les plus proches.
- Avec l'Assistant IA en ligne, le passage du mode d'emploi qui correspond à la question est envoyé avec elle, pour que l'IA donne les vrais chemins de l'appli.
- Cache du service worker : `boutik-v91`.

## Ergonomie de la caisse réglée par la console (v92)

- Par défaut, un nouveau téléphone utilise le style **Classique** (l'ancien). Un téléphone qui avait choisi Prestige le garde.
- Console éditeur → Réglages → **Ergonomie de la caisse** (réservé à l'accès « config », donc au super admin) : cocher Classique et/ou Prestige, et choisir le style par défaut.
- Si un seul style est coché, il est imposé à toutes les boutiques : le choix disparaît de l'appli et affiche « choisi pour toutes les boutiques ». Au moins un style reste toujours coché.
- L'appli lit ce réglage au démarrage (dans /api/public) et le garde pour marcher sans internet.
- Cache du service worker : `boutik-v92`.

## Visage ou empreinte plus facile à trouver (v93)

- Nouvelle rubrique **Plus › Sécurité › Visage ou empreinte**, qui indique si c'est activé sur ce téléphone.
- Dans Paramètres, la carte Sécurité est maintenant tout en haut (avant, elle était tout en bas, sous le formulaire de la boutique).
- Cache du service worker : `boutik-v93`.

## Vendeuses sur un même téléphone et plusieurs boutiques (v94)

Vendeuses
- En se déconnectant avec sa caisse ouverte, la vendeuse choisit : « Fermer ma caisse », « Une collègue prend la suite » ou « Pause, je reviens ».
- **Passation** : si une caisse d'une collègue est restée ouverte sur ce téléphone, « Ouvrir ma caisse » propose de la reprendre. La nouvelle vendeuse compte le tiroir ; la caisse précédente est clôturée avec ce montant (écart calculé) et la nouvelle commence avec. Noté « Passation de caisse Mariam → Fatou » dans le journal. Chaque caisse retient le téléphone où elle a été ouverte.
- L'écran est vidé à chaque changement de personne (reçu, panier, fenêtres).
- Fiche vendeuse : « Vendeuse » ou « Vendeur » (au choix à la création, modifiable dans Équipe).

Plusieurs boutiques
- Toucher le nom de la boutique en haut de l'écran ouvre « Changer de boutique » ; la propriétaire passe d'une boutique à l'autre sans retaper son code.
- « Mes boutiques » apparaît en Mode simple dès que la fonction est active ou qu'il y a deux boutiques.
- Nouvelle boutique : seul le nom est demandé. Prénom, code, pays, monnaie, WhatsApp, fonctions, moyens de paiement et style sont repris ; option « Copier mes produits » (prix et photos, stock à zéro). Adresse, position, vitrine, tables, promos et objectifs ne sont pas copiés. La nouvelle boutique n'est pas en ligne tant qu'on ne la met pas en ligne.
- Tableau comparatif (aujourd'hui, 7 jours, ce mois) : ventes, bénéfice, manques, ruptures, valeur du stock, meilleure boutique en tête.
- **Transfert de stock** : Mes boutiques → Transférer du stock. Le stock baisse dans la boutique ouverte et monte dans l'autre (produit créé s'il n'existe pas), avec une ligne dans le journal des deux boutiques. Si l'autre boutique est en ligne, le transfert lui est envoyé tout de suite ; sinon, dès qu'on l'ouvre avec internet.
- Cache du service worker : `boutik-v94`.

## Inventoristes vérifiés (v95)

Parcours
1. **Inscription** : page publique `/inventoriste` (photo du visage, nom, WhatsApp, Mobile Money, ville, quartier, expérience, deux consentements). L'inventoriste reçoit le lien de son espace personnel (à garder ; bouton « M'envoyer le lien sur WhatsApp »).
2. **Vérification** : console éditeur → **Inventoristes**. Appel vidéo WhatsApp, pièce d'identité en main. La pièce n'est ni photographiée ni enregistrée : le champ « Vérification » (obligatoire pour vérifier) garde seulement le type et les 4 derniers chiffres. Actions : Vérifier, Refuser, Suspendre, Remettre en attente (message facultatif affiché à l'inventoriste). Chaque action va dans le journal de la console.
3. **Annuaire** : appli → Plus → **Inventoristes vérifiés** (boutique en ligne obligatoire). Profils vérifiés de la ville (photo, prénom + initiale, quartier, note, avis, missions), les autres villes si personne sur place. Le numéro n'est donné qu'à la boutique qui fait une demande.
4. **Mission** : date, heure, adresse, message. Bouton « Prévenir sur WhatsApp ». L'inventoriste accepte ou refuse depuis son espace. S'il accepte, l'appli crée un accès Inventaire (« Mission du jour ») avec un code à 6 chiffres affiché dans son espace le jour de la mission. L'accès disparaît de l'écran de connexion après minuit.
5. **Fin** : « Mission terminée » ferme l'accès, puis avis 1 à 5 étoiles + commentaire, visible dans l'annuaire.

Sécurité et limites
- Inscriptions : 5 par heure et par connexion, un profil par numéro. Demandes : 20 par jour et 5 missions en cours par boutique.
- Données dans `_inventoristes.json` (dossier DATA_DIR). Le code d'accès est chiffré sur le serveur et effacé à la fin de la mission.
- Le paiement de la mission se règle entre la boutique et l'inventoriste (pas encore dans l'appli).
- À faire avant le lancement : mentionner l'annuaire dans la politique de confidentialité, et vérifier les obligations de déclaration auprès de l'ARTCI.
- Cache du service worker : `boutik-v95`.

## Inventoristes : pièce d'identité et vidéo selfie (v96)

- À l'inscription : type de pièce, photo du **recto** et du **verso**, puis **vidéo selfie de 5 secondes**. Le serveur donne un code à 3 chiffres (valable 20 minutes) que la personne dit à voix haute en tournant la tête : cela prouve qu'elle est réelle et filmée au moment de l'inscription. Sans caméra utilisable dans le navigateur, l'appareil photo du téléphone prend le relais, avec le même code.
- Les fichiers sont chiffrés (AES-256-GCM) dans `DATA_DIR/_invdocs` et ne sont **jamais** copiés dans les sauvegardes automatiques.
- Console → Inventoristes → « Afficher la pièce et la vidéo » : recto, verso, vidéo et code à entendre. Chaque consultation est notée dans le journal de la console.
- **Suppression** : dès que l'équipe clique « Vérifier » ou « Refuser », la pièce et la vidéo sont effacées (fichiers écrasés puis supprimés). Sans décision, elles sont effacées 30 jours après l'envoi. Il reste seulement la note de vérification (type de pièce, 4 derniers chiffres, par qui, quand).
- Limites : 5 Mo par vidéo, 2 Mo par photo (les photos sont réduites à 1 600 px sur le téléphone).
- Cache du service worker : `boutik-v96`.

## Sécurité de l'inscription réglable dans la console (v97)

- Console → Inventoristes → **Sécurité de l'inscription** : deux interrupteurs, « Exiger la pièce d'identité » et « Exiger la vidéo selfie ». **Désactivés par défaut** : la page d'inscription n'affiche alors ni la pièce ni la vidéo, et la vérification se fait par appel vidéo WhatsApp.
- **Conservation** : « Après la décision, garder la pièce et la vidéo » — non (suppression immédiate, par défaut), 3, 6 ou 12 mois. Pendant cette durée, les fichiers restent chiffrés et consultables dans la console (chaque consultation est journalisée), puis sont supprimés automatiquement. Sans décision, suppression au bout de 30 jours (ou de la durée choisie si elle est plus longue).
- Les textes de la page d'inscription (étape 2, consentement, message d'attente) suivent ces réglages.
- Cache du service worker : `boutik-v97`.
- Site public (`/`) : nouvelle section « Inventoristes vérifiés » avant la fin de page (boutons « Devenir inventoriste » → `/inventoriste` et « Trouver un inventoriste » → l'appli) et lien « Devenir inventoriste » en bas de page. Le texte final ne parle plus de produits de démonstration automatiques.

## Restaurant : bons de cuisine et recettes (v98)

Bons de cuisine
- En mode « Maquis et restaurant », chaque plat marqué **Part en cuisine** (fiche du plat, activé par défaut pour les plats sans stock) ajouté à une table part en cuisine. Les commandes passées par les QR des tables y arrivent aussi.
- **Écran cuisine** (Tables → Écran cuisine) : commandes par table, de la plus ancienne à la plus récente, avec le temps d'attente (orange après 15 min, rouge après 25) et un son à chaque nouvelle commande. Le cuisinier touche **Prêt**.
- Le serveur est prévenu (son + message « Table 3 : plat prêt »), voit « Prêt » sur le plan des tables et dans la table, et touche **Servi**.
- Option « Imprimer un bon à chaque envoi » sur l'imprimante Bluetooth, et bouton « Réimprimer ».
- Profil **Cuisine** dans Équipe (ne compte pas dans le nombre de vendeurs) : ce profil ne voit que l'écran cuisine. Sur un autre téléphone, la boutique doit être en ligne ; l'écran se met à jour toutes les 7 secondes.

Recettes
- Fiche produit → **Cuisine et recette** : « Ingrédient, ne se vend pas » (caché de la caisse et de la vitrine) et, pour un plat, la liste de ce qu'il consomme pour une portion.
- Le stock des ingrédients baisse à l'encaissement du plat (mouvement « recette »), revient en cas d'annulation ou de retour.
- L'écran cuisine affiche les ingrédients utilisés aujourd'hui ; l'inventaire montre l'écart entre le stock prévu et le stock réel.
- Correction : annuler une vente ne donne plus de stock aux plats cuisinés sans stock.
- Cache du service worker : `boutik-v98`.

## Version ordinateur et tablette (v99)

Ordinateur (écran de 1 000 px et plus)
- Barre latérale : logo et nom de la boutique, menu, **Raccourcis** (ventes, crédits, commandes, vitrine, livraisons, équipe, dépenses, chiffre d'affaires, boutiques, paramètres selon les fonctions actives), carte de l'utilisateur, « Rechercher », « Version mobile », « Changer d'utilisateur ». Barre d'accent sur l'écran ouvert.
- **Tableau de bord** sur toute la largeur : 4 indicateurs (ventes du jour avec l'évolution par rapport à hier, bénéfice après dépenses, panier moyen, produits à racheter), graphique des 7 derniers jours avec comparaison à la semaine d'avant, cartes disposées en grille.
- **Stock en tableau** triable (produit, catégorie, achat, vente, stock, valeur, état), avec photo, code et total ; la recherche et les filtres du stock s'appliquent au tableau.
- **Recherche Ctrl K** (ou ⌘ K) : produits, écrans, actions, question à l'assistant, au clavier (↑ ↓ Entrée Échap). Dans la Caisse, choisir un produit l'ajoute au panier. « / » place le curseur dans la recherche de la caisse.
- Caisse : panier fixe à droite plus large, grille de produits plus dense. Tables et écran cuisine en grandes tuiles.
- Entre 1 000 et 1 280 px (tablette en paysage, petit portable) : **barre latérale compacte** en icônes, pour laisser la place au contenu.

Tablette en portrait (700 à 999 px)
- Contenu centré sur 820 px, grilles de produits et de tables plus riches, tableau de bord en 2 colonnes avec indicateurs et graphique.

Le téléphone garde exactement la même présentation. Le bouton « Version mobile » force l'affichage téléphone sur un grand écran.
- Cache du service worker : `boutik-v99`.

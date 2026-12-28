# BoutikTak 5.2 — refonte haut de gamme « Luxe sobre »

## Nouveau nom : BoutikTak
- Le nom affiché devient **BoutikTak** partout : appli, site vitrine, console, pages légales, manifeste, notifications, assistant, textes des autorisations iPhone, fichiers pour les stores, guides.
- Sur le site, le logo s'écrit Boutik**Tak** (Tak en orange).
- La vidéo de présentation se termine désormais sur BoutikTak, avec « Essai gratuit 14 jours » (comme sur le site ; l'ancienne vidéo annonçait 30 jours).
- Les exports s'appellent `boutiktak-sauvegarde-….json` et `boutiktak-clients.csv`. Les anciennes sauvegardes se restaurent toujours.
- **Volontairement inchangés** (sinon les commerçants perdraient leurs données ou l'appli ne se mettrait plus à jour) : l'identifiant de l'appli `com.egalyx.boutik`, les clés de stockage `boutik_…` dans le téléphone, les noms de dossiers `boutik-server` / `boutik-mobile`, et l'adresse Render actuelle. Les utilisateurs ne voient aucun de ces noms.

## Style
- Nouvelle palette : ivoire, noir encre, braise (orange BoutikTak approfondi). Le mode nuit « Onyx & Or » est conservé.
- Grands montants en Instrument Serif, texte en Manrope.
- Les polices sont **intégrées à l'appli** (dossier `boutik-server/public/fonts/`) : plus de dépendance à Google Fonts, même rendu sans internet. Licences libres (SIL OFL) dans le même dossier.
- Cartes, boutons, champs, pastilles, fenêtres et barre du bas redessinés ; nom de la boutique sur une seule ligne.

## Écrans
- **Caisse** : tuiles produit sobres, photo en grand quand le produit en a une, sinon étiquette de rayon (ALI, BOI, HYG…) ; « Plus que 3 » en rouge quand le stock est bas ; barre panier claire avec bouton « Encaisser ».
- **Caisse sur ordinateur** : le panier reste affiché à droite, avec + / − et le total.
- **Encaisser** : total en très grand ; billets FCFA à toucher (10 000, 5 000, 2 000, 1 000, pièce de 500) qui s'additionnent ; boutons « Exact » et effacer ; monnaie à rendre (ou somme manquante) dans un bandeau vert ou rouge.
- **Accueil** : bloc « Pour bien démarrer » (4 étapes) tant que la boutique n'est pas prête ; masquable.
- **Plus** : regroupé en Argent / Équipe / Boutique / Affichage, avec Mode simple (l'essentiel) et Mode complet.
- **Stock** : rappel « N produits sans photo », un geste pour les compléter.
- **Formulaire produit** : la photo d'abord (grand cadre « Prendre la photo », la caméra s'ouvre directement, lien vers la galerie) ; « Je vends à / J'achète à » ; gain par unité calculé pendant la saisie.
- **Équipe** : les réglages de chaque vendeur passent à la ligne (plus d'écrasement).

## Mode facile (nouvelle fonction, désactivée par défaut)
Pour les vendeurs qui lisent peu. À activer dans Plus → Affichage, ou dans Fonctions de l'appli.
- Tuiles produit plus grandes, prix en gros chiffres simples.
- Barre panier verte très visible.
- Bouton haut-parleur sur chaque écran : lit l'essentiel à voix haute (total du panier, ventes du jour…).
- À l'encaissement, la monnaie à rendre est annoncée à voix haute.

## Technique
- `server.js` sert `/fonts/*` et `/app/fonts/*`.
- `sw.js` : cache `boutik-v30`, polices mises en cache pour le hors connexion.
- `boutik-mobile/scripts/build.mjs` copie le dossier `fonts/` dans l'application mobile.

## Position des vendeurs (nouvelle fonction, désactivée par défaut)
À activer dans Plus → Fonctions de l'appli → Contrôle → « Position des vendeurs ».
- Le patron enregistre une fois la position de la boutique (Équipe & droits → « Je suis à la boutique : enregistrer ») et choisit un rayon : 100, 150, 300 ou 500 m.
- La position du téléphone du vendeur est enregistrée **uniquement** à l'ouverture de caisse, à chaque vente et à la fermeture. Aucun suivi en continu, rien en dehors du poste.
- Le vendeur est prévenu à sa première connexion (« Votre patron voit où le téléphone se trouve… »). S'il refuse l'autorisation, c'est signalé au patron (« position refusée »).
- Dans Contrôle : « Ouverture : à la boutique », « Fermeture : à 2,1 km de la boutique », « 1 vente hors boutique », « Dernière position » pour les vendeurs en poste. Chaque pastille ouvre la carte.
- Mobile : autorisations de position ajoutées pour Android et iPhone (`native-setup.mjs`) ; page de confidentialité complétée.

## Badge d'arrivée et de sortie, Présences (nouveau, désactivé par défaut)
À activer dans Plus → Alertes → Vos règles → « Badge d'arrivée ».
- Le patron fixe l'heure d'ouverture, le délai avant de compter un retard (15 min par défaut) et les jours de fermeture.
- Le vendeur voit « Badgez votre arrivée » avec l'heure prévue (et son retard éventuel), puis « Badger et ouvrir ma caisse ». L'heure, le retard et, si la fonction est active, la position sont enregistrés.
- Notifications envoyées par le serveur (boutique synchronisée, notifications autorisées sur les téléphones) :
  - à l'heure d'ouverture, si personne n'a badgé : « Il est 08:00 : badgez votre arrivée » ;
  - après le délai : « 08:15 : personne n'a badgé » ;
  - à chaque badge : « Awa a badgé à 08:02 — à l'heure » ou « en retard de 12 min » (réglable).
- Nouvelle page **Présences** (Plus → Équipe) : 14 derniers jours, arrivée, départ, durée, retard, position d'arrivée, et les jours où personne n'a badgé.
- Les alertes de l'appli signalent aussi « Personne n'a badgé aujourd'hui ».
- Une notification ouvre directement la bonne page (ex. Présences) après la connexion du patron.
- **Badge de sortie** : dans « Ma caisse », le vendeur touche « Badger ma sortie » (comptage de la caisse inclus). L'appli enregistre l'heure de sortie, la position si la fonction est active, et signale un départ avant l'heure de fin prévue (« Partie 1 h 35 plus tôt »).
- Réglages : heure d'arrivée, heure de sortie, tolérance (minutes) et jours de fermeture.
- Notification au patron : « Awa a badgé sa sortie à 18:10 », avec le départ anticipé éventuel et l'état de la caisse (juste, manque, surplus).
- Présences affiche l'arrivée, la sortie, le temps de travail, le retard, le départ anticipé et les positions d'arrivée et de sortie.

## Objectifs de vente (nouveau, désactivé par défaut)
À activer dans Fonctions de l'appli → « Objectifs de vente », puis Plus → Équipe → Objectifs.
- Types : chiffre d'affaires, nombre de ventes, produit à pousser (quantité), marge (visible par le patron seulement).
- Pour : toute la boutique, chaque vendeur (chacun le sien) ou un vendeur précis. Périodes : jour, semaine (lundi → dimanche), mois.
- Prime facultative par période réussie : l'appli calcule les « Primes gagnées ce mois » par vendeur (le versement reste au patron).
- Vendeur : bloc « Mes objectifs » en haut de sa caisse, avec la progression ; message « Bravo, objectif atteint ! » (dit à voix haute en mode facile). Il ne voit jamais la marge ni les chiffres des autres.
- Patron : bloc Objectifs sur l'accueil, page détaillée avec l'historique (« atteint 12 fois sur 19 jours ce mois »), pause ou suppression d'un objectif.
- Les ventes annulées ne comptent pas ; les retours se déduisent.

## Étiquettes : nombre rempli automatiquement
- En ouvrant « Étiquettes », chaque produit est déjà rempli avec le nombre d'articles en stock **qui n'ont pas encore d'étiquette**. Il suffit d'imprimer.
- L'appli suit les articles étiquetés : +1 par étiquette imprimée, −1 à chaque article vendu en scannant son étiquette.
- Après une **réception de marchandise**, l'appli propose « Imprimer 12 étiquettes pour les articles reçus ? », avec le nombre déjà rempli.
- Après la **création d'un produit** avec un stock de départ (et sans code-barres fabricant), même proposition.
- Les produits qui ont un code-barres du fabricant ne sont pas comptés automatiquement (on peut scanner leur code), mais on peut toujours leur imprimer des étiquettes.
- Boutons rapides : « Sans étiquette » (par défaut), « Tout le stock », « Tout à zéro ».

## Formules et paiements
- Trois formules : **Solo** (le patron seul, 10 000 FCFA/mois), **Contrôle** (patron + vendeurs, 20 000 FCFA/mois, prix barré 25 000), **Boutique supplémentaire** pour la formule Multi-boutiques (15 000 FCFA/mois par boutique en plus).
- Chaque formule se paie **à la semaine** (3 000 / 5 500 / 4 000), **au mois** ou **à l'année** (2 mois offerts : 100 000 / 200 000 / 150 000). Tous ces prix se changent dans la console (Réglages → Formules et tarifs).
- Console : dans la fiche d'une boutique, choix de la formule et du rythme de paiement ; enregistrement d'un paiement en semaines (1, 2, 4) ou en mois ; bouton « Pack » quand un pack est proposé.
- **Packs** (matériel + abonnement), par ex. « Pack Démarrage : imprimante + rouleaux + 3 mois Contrôle ». Un pack s'affiche sur le site et dans l'appli seulement s'il est coché « Proposé » et a un prix.
- Pendant l'essai gratuit, toutes les fonctions sont ouvertes. En **Solo**, ajouter un vendeur affiche « Passez à Contrôle » avec un bouton WhatsApp.
- Appli : « Mon abonnement » affiche la formule, le prix et le rythme, le tableau des 3 formules et les packs.
- Site vitrine : nouvelle section Tarifs avec 3 cartes et un sélecteur Semaine / Mois / Année.
- Les boutiques existantes restent en formule Contrôle, au même prix.


## Ventes à livrer et vitrine en ligne

- **Ventes à livrer** (activé par défaut) : commande WhatsApp, TikTok ou téléphone, livreur (Yango, Glovo, moto-taxi, livreur de la boutique), frais payés par le client ou la boutique, suivi À préparer → En route → Livrée, argent à récupérer par livreur, colis revenu (remise en stock), messages WhatsApp au client et au livreur.
- **Vitrine en ligne** (option, Plus → Vitrine en ligne) : un lien par boutique, `…/v/nom-de-la-boutique`, à partager sur WhatsApp et TikTok, avec une affiche QR à imprimer.
  - Montre les articles actifs, en stock et avec un prix ; le patron peut masquer un article. Les articles avec photo passent en premier ; tailles et couleurs regroupées par modèle.
  - Le client choisit ses articles, indique son nom, son numéro et son quartier, et paie à la livraison ou par le lien Wave du commerçant (après confirmation). Rien ne passe par Egalyx.
  - La commande arrive chez le patron (notification, carte sur l'accueil, liste dans Livraisons). **Accepter** ouvre l'encaissement en vente à livrer : le stock baisse seulement à ce moment-là. **Refuser** demande un motif et propose de prévenir le client sur WhatsApp.
  - Le client suit sa commande sur la vitrine : envoyée, confirmée, livrée ou non retenue.
  - Pause des commandes, commande minimum, zones et frais de livraison, délai, texte « À propos », numéro WhatsApp. Aperçu soigné du lien sur WhatsApp (titre, texte et photo).
  - Protection : 8 commandes par heure et par téléphone, 200 par jour et par boutique, stock et prix vérifiés par le serveur. La vitrine se ferme si l'abonnement est bloqué.

## Vitrine Pro et photos embellies

- **Vitrine gratuite** (incluse) : lien `…/v/nom`, 20 articles au plus, mention « créée avec BoutikTak ». Pendant l'essai, la vitrine est en Pro.
- **Vitrine Pro** (option payante, par défaut + 1 000 F/semaine, 3 000 F/mois ou 30 000 F/an, ajoutée au prix de la formule) : articles illimités, photos embellies, sans mention BoutikTak, adresse `nom.votredomaine` (réglage « Domaine des vitrines Pro » dans la console).
- **Domaine personnel** (avec Vitrine Pro, par défaut 15 000 F de mise en place puis 15 000 F/an, à enregistrer comme paiement) : saisi dans la fiche de la boutique (console). Il faut faire pointer le domaine vers le serveur et l'ajouter chez l'hébergeur.
- Pour les adresses `nom.votredomaine` : chez l'hébergeur, ajoutez le domaine `*.votredomaine` (certificat « wildcard ») pointant vers le serveur.
- **Photos embellies** : à l'ajout d'une photo, BoutikTak recadre en 4:5, corrige la lumière et les couleurs (balance des blancs, ampoule jaune, photo terne), ajoute un éclairage studio et de la netteté, dans le téléphone. Bouton « Embellie / Originale » sur la photo. Sans Vitrine Pro : bouton « Pro » qui présente l'option.
- À venir : retrait du fond par IA (modèle sur le serveur ou service payant, au choix).
- Tous les prix se règlent dans la console (Réglages → Vitrine en ligne) et s'affichent sur le site, dans l'appli et dans « Mon abonnement ».

## Contenu des formules (console)

- **Réglages → Contenu des formules** : un tableau fonctions × formules (Solo, Contrôle, Multi) + colonne Vitrine Pro. Vous cochez ce que comprend chaque formule, le nombre de vendeurs par formule (vide = illimité) et le nombre d'articles de la vitrine sans l'option « articles illimités ».
- **Fiche d'une boutique → Exceptions** : pour chaque fonction, « Selon la formule », « Offert » ou « Bloqué ».
- Pendant l'essai gratuit ou si l'abonnement est offert, tout est ouvert (sauf ce que vous bloquez en exception).
- **Dans l'appli** : une fonction non comprise apparaît avec un cadenas (« formule Contrôle », « Vitrine Pro »…) ; la toucher présente la formule ou l'option qui la contient, avec un bouton WhatsApp.
- **Vérifié par le serveur** : nombre de vendeurs (un vendeur de trop n'est pas enregistré en ligne), vitrine (activation, nombre d'articles, mention, adresse), notifications de badge.
- **Site** : la liste « ce qui est inclus » de chaque formule suit le tableau.
- Valeurs de départ : Solo sans vendeur ni badge, position, objectifs, comptage à l'aveugle ; Contrôle avec tout cela et vendeurs illimités ; Multi avec en plus plusieurs boutiques ; Vitrine Pro : articles illimités, photos embellies, sans mention, adresse à son nom.

## Console à une adresse secrète

- La console n'est plus sur `/admin` : elle est sur **`/fabio`** (identifiant `admin`, mot de passe `ADMIN_PASSWORD`).
- `/admin`, `/admin.html` et `/api/admin/…` répondent « introuvable » : les robots qui testent ces adresses ne trouvent rien.
- L'API de la console a aussi déménagé (`/fabio/api/…`).
- Pour une autre adresse : variable `ADMIN_PATH` sur Render (ex. `ADMIN_PATH=espace-k7r2x9`). Elle n'apparaît alors nulle part dans le code.

## Compte Inventaire

- **Équipe & droits → Ajouter**, rôle **Inventaire** : une personne de confiance qui compte le stock. Elle ne vend pas, n'ouvre pas de caisse, ne voit ni l'argent, ni les prix, ni les quantités prévues (comptage à l'aveugle), et n'a pas accès à l'assistant.
- À la connexion, elle voit seulement l'écran **Inventaire** : tout le stock, une catégorie, ou l'inventaire demandé par le patron. Elle scanne les étiquettes ou tape les quantités ; le brouillon est gardé si l'appli se ferme. Elle envoie au patron en un geste (les produits non trouvés peuvent compter pour zéro).
- **Patron (Plus → Inventaires)** : notification « Inventaire terminé par… », écarts produit par produit, valeur manquante au prix d'achat, vendeurs en poste depuis le dernier inventaire, validation des corrections ligne par ligne, historique.
- Les écarts sont calculés **au moment du comptage** : une vente faite après le comptage ne fausse pas le résultat.
- **Inventaire surprise** : le patron demande 10, 20 ou 40 produits tirés au hasard (surtout les plus chers et les plus vendus), pour un inventoriste ou n'importe lequel.
- Compris dans la formule Contrôle (réglable dans la console). Le serveur refuse un compte Inventaire si la formule ne le comprend pas ; un inventoriste ne compte pas dans le nombre de vendeurs.

## Propriétaire facile (mode facile côté patron)

- **Accueil simple** quand le mode facile est activé : trois grandes cartes, **Aujourd'hui** (ventes, nombre, bénéfice), **Mes vendeuses** (arrivée, retard, pas encore là) et **À vérifier** (caisses, commandes en ligne, annulations, inventaires, alertes graves), avec de gros boutons Vendre, Produit et Bilan WhatsApp. « Voir tous les chiffres » ouvre l'accueil complet.
- **Voix** : à l'ouverture, l'appli dit le résumé du jour ; chaque carte a son bouton « écouter » ; une nouvelle commande en ligne est annoncée à voix haute.
- **Produit dicté** : dans « Nouveau produit », bouton **Dire le produit** : « Savon noir, 1 500, acheté 900, j'en ai 20 » remplit le nom, le prix de vente, le prix d'achat et le stock (chiffres dits en lettres compris, tailles comme « 1 L » ou « 25 kg » gardées dans le nom). Il faut internet pour la dictée ; sinon, le micro du clavier reste possible.
- **Démarrage pas à pas** : photo du premier produit, vendeuse, vente d'essai, bilan WhatsApp. Une étape par écran, grande image, lue à voix haute, bouton « Plus tard ».

## Vitrine à l'image de la boutique

**Tout ce qui suit fait partie de l'option Vitrine Pro.** La vitrine gratuite reste comme avant (20 articles, une photo par article, mention BoutikTak). Chaque nouveauté a sa ligne dans **Contenu des formules** (couleur/logo/couverture, promos, collections, plusieurs photos, aperçu WhatsApp) : l'admin peut la donner à une formule ou à une boutique (Exceptions). Pendant l'essai gratuit, tout est ouvert. Sans l'option, le serveur n'envoie pas ces éléments à la vitrine et l'appli affiche un cadenas qui propose Vitrine Pro.

- **Style de la vitrine** (Plus → Vitrine en ligne) : 8 couleurs au choix, logo, photo de couverture. La couleur colore les boutons, les étiquettes et le bandeau ; le logo apparaît en haut de page et dans le bandeau ; la couverture remplace la mosaïque de produits. 
- **Promos** : bouton « Promo » sur chaque article. Le prix promo s'applique en boutique et en ligne ; la vitrine montre l'ancien prix barré et « −20 % ». Date de fin facultative : le prix normal revient tout seul. Une rangée « Les promos » et un filtre « Promos » apparaissent dès qu'il y a des promos.
- **Nouveau** et **Plus que N** : étiquette « Nouveau » sur les articles arrivés depuis moins de 14 jours (pas affichée quand toute la boutique est neuve) ; « Plus que 3 » quand le stock est bas, aussi pour les articles à tailles et couleurs.
- **Plusieurs photos par article** : les 3 photos de la fiche produit défilent au doigt sur la vitrine, avec des points pour savoir où l'on est.
- **Aperçu WhatsApp** : quand on partage le lien, une image 1200 × 630 apparaît avec le logo, le nom, la phrase d'accroche et les 4 plus belles photos (les promos en premier). Créée par l'appli à la publication et à chaque changement de présentation ; bouton « Mettre à jour l'aperçu ».
- **Collections** : la commerçante crée jusqu'à 12 collections (« Coffret des fêtes », « Pagnes », « Enfants »…) et y range ses articles. Chacune a sa rangée qui défile sur la vitrine et son filtre.

## Frais de livraison par quartier et compteur de visites

- **Frais par quartier** (Vitrine en ligne → Présentation) : la commerçante tape ses quartiers et ses frais (bouton « Communes d'Abidjan » pour pré-remplir), les modifie ou les retire quand elle veut. En option : livraison offerte à partir d'un montant, et « Autre quartier » (frais à confirmer) accepté ou non.
- **Côté cliente** : elle choisit son quartier dans le panier ; les frais et le total s'affichent tout de suite, avec « encore 21 000 F pour la livraison offerte ». Le serveur recalcule lui-même les frais (impossible de tricher). Le quartier et les frais apparaissent sur la confirmation, le suivi, le message WhatsApp et le lien Wave.
- **Côté patron** : la commande montre le quartier et « + 1 000 livraison » ; en l'acceptant, l'adresse et les frais (payés par le client) sont déjà remplis dans la vente à livrer.
- **Compteur de visites** (en haut de Vitrine en ligne) : visiteurs du jour et des 7 derniers jours (avec l'évolution), commandes et part des visiteurs qui commandent, barres des 14 derniers jours, et provenance (WhatsApp, affiche QR, Facebook, Instagram, TikTok, Google, lien direct). Une personne compte une fois par jour ; les robots et les aperçus de lien WhatsApp/Facebook ne comptent pas. Aucune donnée personnelle gardée (empreinte anonyme effacée chaque jour).
- Les deux sont **compris dans la vitrine gratuite** (lignes « Vitrine : frais de livraison par quartier » et « Vitrine : compteur de visites » dans Contenu des formules, modifiables).

## Assistance WhatsApp

- Bouton **« Besoin d'aide ? »** sur l'écran de connexion (pour les vendeuses aussi), dans **Plus → Assistance** et en bas de l'accueil simple. Il ouvre WhatsApp avec un message déjà rempli : nom et numéro de la boutique, qui écrit, sur quel écran.
- Le numéro se règle dans la console : **Réglages → WhatsApp assistance** (s'il est vide, le WhatsApp commercial est utilisé).

## Nouveau site haut de gamme

- **Ouverture animée** (logo qui se dessine, rideau qui s'ouvre) une fois par visite ; ignorée si le téléphone demande moins d'animations.
- **Héro** : grand titre qui se révèle ligne par ligne, téléphone 3D qui suit la souris et le défilement, avec une **vraie vidéo de l'appli** à l'intérieur (caisse, contrôle, vitrine), notifications flottantes, lumières animées.
- **Le film** (48 s) en lecture muette quand on arrive dessus, et avec le son en plein écran d'un clic.
- **Comment ça marche** : le téléphone reste à l'écran et change d'écran à chaque étape pendant qu'on défile (sur téléphone : une image par étape).
- **Fonctions** en grille « bento » avec lumière qui suit la souris ; **4 tutoriels** avec aperçu au survol et lecteur plein écran ; bandeau défilant ; questions qui s'ouvrent en douceur ; barre de lecture en haut ; menu qui se cache en descendant.
- Tarifs, options de vitrine, matériel, WhatsApp et liens des stores restent **pilotés par la console** comme avant.
- Vidéos dans `public/media/` (≈ 10 Mo en tout, servies avec lecture partielle pour iPhone). L'ancienne vidéo `boutik.mp4` est retirée.

## Monnaies

- **Chaque boutique choisit sa monnaie** (à la création, ou Paramètres → Monnaie) : franc CFA UEMOA et CEMAC, franc guinéen, congolais, rwandais, burundais, djiboutien, comorien, **euro avec centimes**, et naira, cedi, dirham, shilling. La monnaie est proposée selon le fuseau du téléphone (euro en Europe, CEMAC au Cameroun/Gabon…).
- **Euro et monnaies à centimes** : prix, monnaie rendue, reçus, totaux, vitrine et commandes en ligne au centime près (4,05 €). On peut taper « 4,50 » avec une virgule ; le clavier à virgule s'affiche.
- **Billets à toucher et comptage de la caisse** propres à chaque monnaie (euro : 50, 20, 10, 5 € et pièces de 2 et 1 € ; comptage jusqu'au centime).
- Voix dans la bonne monnaie (« euros », « francs guinéens »…). Les produits de démonstration sont convertis.
- Changer de monnaie ne convertit pas les prix déjà saisis (message d'avertissement).

## Site : monnaie des tarifs et moments « Apple »

- **Tarifs dans la monnaie du visiteur** : proposée selon son pays (fuseau horaire), il peut changer ; mémorisée. Console → Réglages → **Monnaies du site** : monnaies affichées et valeur de 1 000 FCFA dans chacune (euro fixe).
- **Phrase qui s'allume mot à mot** pendant le défilement ; **écrans de l'appli qui défilent à l'horizontale** ; **ordinateur dont l'écran s'ouvre** au défilement avec le téléphone qui le rejoint. Sur téléphone, ces moments deviennent simples et fluides.

## Codes à 6 chiffres et visage / empreinte pour tous

- **Codes secrets de 4 ou 6 chiffres** pour la propriétaire et chaque vendeuse (6 recommandé pour la propriétaire). Le pavé affiche autant de points que le code de la personne ; l'autorisation de la propriétaire (remises, annulations) suit la même longueur.
- **Visage ou empreinte pour chacune** : la propriétaire l'active dans Paramètres → Sécurité, chaque vendeuse dans « Ma caisse ». Face ID, empreinte ou reconnaissance du visage, selon le téléphone ; l'option n'apparaît que si le téléphone sait le faire.
- **Sur l'écran de connexion**, un bouton « Entrer avec mon visage ou mon empreinte » par personne qui l'a activé sur ce téléphone, et une petite empreinte sur sa carte ; la reconnaissance se lance aussi quand on touche son nom. Le code reste toujours valable en secours.
- La propriétaire peut **interdire la biométrie aux vendeuses** (Paramètres → Sécurité). Avertissement affiché : à n'activer que sur son propre téléphone, car toute personne enregistrée dans le téléphone pourrait entrer à ce nom.

## Recette complète (20/12/2026)
- 71 cas testés de bout en bout, 71 conformes (dossier `recette/`, relancer avec `python3 recette/recette.py`).
- Correction : un article retiré de la vitrine pendant une commande bloque désormais la commande avec un message clair et est retiré du panier (avant : commande envoyée sans l'article).
- Correction : quantité > 99 pour un article → message « Maximum 99 pièces » (avant : « panier vide »).

## Reçu papier amélioré (option « Imprimante Bluetooth »)
- Montants du ticket avec la monnaie de la boutique (FCFA, EUR, GNF…).
- Choix du papier 58 mm ou 80 mm (Paramètres → Imprimante Bluetooth) ; étiquettes QR adaptées.
- Logo de la boutique imprimé en noir et blanc en haut du ticket (ajout, changement, retrait).
- Nom de boutique long réparti sur 2 lignes, total en gros caractères, caractères spéciaux (·, «, €) convertis pour l'imprimante.
- Simulateur de ticket pour vérifier sans imprimante : `recette/imprimante/render.py`.

## Paiements à distance (options)
**1. Abonnements BoutikTak payés par Wave** — Console /fabio → Réglages → « Paiement automatique des abonnements par Wave » : collez votre clé API Wave Business (droit Checkout) et cochez « Activer ». Dans l'appli du commerçant, Paramètres → abonnement : bouton « Payer … avec Wave ». L'abonnement se prolonge tout seul (paiement enregistré dans la fiche client, méthode « Wave (automatique) »).
**2. Wave automatique pour le commerçant** — Paramètres → Paiements à distance : le commerçant colle SA clé Wave Business. L'argent va directement sur son compte Wave, jamais chez vous. La clé est chiffrée sur le serveur et ne revient jamais sur les téléphones.
- Vitrine : une fois la commande confirmée, le client paie le montant exact (articles + livraison). La commande passe « payée », plus rien à récupérer chez le livreur.
**3. Liens de paiement WhatsApp (sans vitrine, sans clé)** — Caisse → panier → « Client à distance : envoyer un lien de paiement », ou Plus → Liens de paiement (montant libre). Le client ouvre le lien : Wave automatique si activé, sinon les numéros Orange/MTN/Moov du commerçant ; il indique son n° de transaction. Le stock ne baisse qu'au paiement.
**4. Valider à distance** — Les paiements déclarés par les clients et les ventes Mobile Money des vendeuses arrivent en notification ; la propriétaire valide « Reçu / Pas reçu » depuis chez elle (Plus → Liens de paiement ou Vérifier le Mobile Money).
**5. SMS de paiement** — Vérifier le Mobile Money : bouton « Coller », ou sur Android (appli installée depuis Chrome) appui long sur le SMS → Partager → BoutikTak : les ventes et liens correspondants sont validés par n° de transaction ou montant.
- Sécurité : chaque paiement Wave est relu chez Wave (statut + montant exact) avant validation ; vérification toutes les 45 s même sans webhook ; webhook signé facultatif ; un lien ne peut créer qu'une seule vente.
- Réglable : « Liens de paiement » et « Paiement Wave automatique » dans Contenu des formules (console) et dans Fonctions de l'appli.
- Test sans argent réel : `recette/wave-mock/mock.js` (faux Wave) + `recette/paiements.py` (24 cas).

## Vitrine : ajout rapide et version ordinateur
- Le « + » d'une carte ajoute l'article directement au panier (sans ouvrir la fiche) quand il n'a ni taille ni couleur à choisir ; la carte affiche alors la quantité au panier. On remplit son panier en quelques touches.
- Fiche article : bouton « Voir le panier » quand l'article y est déjà.
- Ordinateur : la fiche article s'ouvre au centre de l'écran en deux colonnes (photo / infos) ; le panier s'ouvre en volet à droite sur toute la hauteur. Corrige un défaut : sur ordinateur, la fenêtre sortait en partie de l'écran.
- Téléphone : inchangé (feuille qui monte du bas).

## Alertes qui bougent + pastille sur l'icône de l'appli
- La cloche ne compte plus que les NOUVELLES alertes. En ouvrant Alertes, elles passent « vues » (étiquette « Nouveau » sur celles qu'on n'avait pas vues) et la cloche se vide. Une alerte réglée puis revenue redevient nouvelle.
- Nouvelles alertes : commandes en ligne à confirmer, paiements clients à vérifier (liens).
- Pastille avec le nombre sur l'icône : appli Android/iPhone (module @capawesome/capacitor-badge, à installer avec « npm install » avant « npx cap sync »), appli installée depuis Chrome/Edge sur ordinateur, iPhone (raccourci écran d'accueil, iOS 16.4+). Sur Android installé depuis Chrome : point de notification géré par Android.
- Notifications : le nombre affiché sur l'icône suit les alertes reçues appli fermée, remis à zéro à l'ouverture.

## Mode Essentiel (par défaut pour les nouvelles boutiques)
- La boutique démarre avec le strict nécessaire : vendre, stock, caisse, Mobile Money, remises, dépenses. Le reste (crédit, livraison, vitrine, inventaire, liens de paiement, imprimante…) s'ajoute d'un bouton : Plus → « Ajouter une fonction ».
- Vendeuse : 3 onglets seulement (Vendre, Mes ventes, Ma caisse).
- Caisse : toucher un produit = +1, la quantité s'affiche en badge sur la case ; barre « Panier · Encaisser » toujours visible.
- Encaisser : total, mode de paiement, billets ; remise, marchandage, livraison, mixte rangés sous « Plus d'options ».
- Ouvrir sa caisse : « Il y a bien 10 000 F » en un geste (fond d'hier), lu à voix haute ; sinon « Ce n'est pas le même montant ».
- Accueil patronne : chiffres du jour, vendeuses, « À vérifier » (alertes importantes et stock bas, avec bouton direct).
- Les boutiques existantes ne changent pas ; on peut passer en mode Essentiel ou le quitter dans Plus → Fonctions.

## Vitrine en un geste
- « Créer ma vitrine maintenant » (accueil, Plus → Vitrine ou Ajouter une fonction) : met la boutique en ligne si besoin, active la vitrine avec les réglages par défaut et affiche le lien à partager sur WhatsApp. Aucun réglage obligatoire ; « Embellir plus tard » pour les photos, couleurs, quartiers.
- La vitrine elle-même (la page vue par les clients) ne change pas.

## Mode Ultra simple (activable / désactivable par personne)
- Plus → « Mode de l'appli » : Ultra simple, Essentiel ou Complet pour la patronne, et un interrupteur « Ultra simple » par vendeuse. Rien n'est effacé en changeant.
- Nouvelles vendeuses : Ultra simple par défaut (« Elle préfère les photos et les gros chiffres ? » à la création, décochable). La vendeuse de démo aussi.
- Vendeuse : grandes cases photo + prix (nom en petit), toucher = 1 de plus, toucher le chiffre = 1 de moins ; énorme bouton vert avec le total ; « Effacer tout » (avec confirmation) et « Ma caisse ». Deux onglets seulement.
- Payer : total géant, on touche les billets reçus, « À rendre » en vert (dit à voix haute), puis « C'est payé » ; ou « Téléphone » → Wave / Orange / MTN / Moov : le paiement part dans « À vérifier » chez la patronne.
- Patronne : « Vendu », « Dans la caisse », un voyant vert ou orange avec les choses à voir (boutons directs), Vendre / Produit.
- Ajouter un produit en 3 étapes : photo, prix (gros clavier), quantité ; le nom est facultatif.
- Bouton haut-parleur sur chaque écran. Sécurité inchangée : ouverture/fermeture de caisse, comptage à l'aveugle, codes, journal.
- Recette : `recette/ultra.py`.

## « Vitrine introuvable » après un redéploiement : reconnexion automatique
- Cause : sur Render sans disque, chaque redéploiement efface les données du serveur (boutiques, vitrines). Le téléphone gardait l'ancien lien → « Vitrine introuvable ».
- Désormais, quand le serveur ne connaît plus la boutique, le téléphone de la patronne la recrée tout seul et renvoie tout (produits, ventes, photos, vitrine). Message « Boutique reconnectée » ; les autres téléphones la rejoignent avec un code. Test : `recette/reconnexion.py`.
- La console /fabio affiche une alerte rouge tant que le disque n'est pas branché (Render sans DATA_DIR).
- À faire une fois : Render → Disks → Mount path /var/data, puis Environment → DATA_DIR=/var/data.

## Vitrine : description et infos de base des articles
- Fiche produit (appli) : champ « Description (pour la vitrine) », 600 caractères, retours à la ligne gardés.
- Les infos déjà saisies selon le rayon (marque, taille, pointure, contenance, matière, origine, modèle, mémoire…) s'affichent sur la vitrine dans un encadré « Infos », avec le rayon.
- Tailles et couleurs des modèles : toujours en boutons de choix sur la fiche.
- Plusieurs photos (jusqu'à 3) : galerie de la Vitrine Pro ; pour l'offrir à toutes les formules : console → Contenu des formules → « Galerie ».

## 5.3 — Fidélité, codes promo, correction de vente, sécurité (22/12/2026)

**Sécurité**
- Les codes secrets (patronne, vendeuses) ne sont plus gardés en clair : empreinte salée. Les anciens codes sont convertis tout seuls au premier démarrage, rien à refaire.
- Console : **double vérification** (Google Authenticator / Microsoft Authenticator) dans « Sécurité », et liste des connexions depuis une nouvelle adresse.
- **Sauvegarde de nuit** de tout le serveur (14 gardées dans `_sauvegardes/`) + bouton « Faire et télécharger une sauvegarde » dans la console.
- Remettre une sauvegarde : serveur arrêté, `node outils/restaurer.js boutiktak-....json.gz`.

**Ventes**
- **Fidélité** (Fonctions → Fidélité et codes promo) : le client donne son numéro, cadeau au Nᵉ achat (montant ou %). Page « Fidélité et promos » avec les meilleurs clients.
- **Codes promo** : %, montant, minimum, date de fin, nombre d'utilisations ; en caisse, et sur la vitrine avec Vitrine Pro.
- **Corriger une vente** (ou modifier une commande pas encore partie) : la vente revient dans le panier ; à l'encaissement l'ancienne est annulée, stock remis, journal « avant → après ». Une vendeuse a besoin du code de la patronne.
- Les remises de fidélité/codes ne déclenchent pas l'alerte « remise » (seules les remises manuelles comptent).

**Gestion**
- **Bilan du soir** automatique (Alertes → Bilan du soir, heure réglable) : la notification ouvre le bilan prêt à envoyer sur WhatsApp.
- **Commande fournisseur** : Stock → Stock bas → « Commander au fournisseur sur WhatsApp », quantités proposées selon 2 semaines de ventes.
- **Vitrine** : articles les plus regardés et ajouts au panier (7 jours), avec un conseil quand un article est vu sans être acheté.

## 5.3.1 — Mode nuit lisible et bouton voix (23/12/2026)
- Mode nuit : les cartes foncées (Aujourd'hui, Vendu, total à payer, bouton Produit, Accueil) devenaient blanches avec un texte blanc. Elles sont maintenant ardoise avec un filet or. Texte foncé sur les boutons dorés et verts. Vérifié automatiquement : plus aucun texte illisible sur les écrans simples et Ultra simple.
- Voix : un seul bouton haut-parleur fixe en haut de l'écran (doré = voix allumée, barré = coupée), présent sur toutes les pages en Essentiel, mode facile et Ultra simple. Il remplace la bulle flottante qui apparaissait et disparaissait selon la page. Le choix est gardé par téléphone. Aussi dans Plus → Mode de l'appli et dans Affichage.
- Les petits boutons « Écouter » d'une carte parlent toujours, même voix coupée.
- Correction : le montant n'était plus lu (« Total à payer » sans le chiffre, monnaie à rendre muette). Le chiffre est de nouveau lu. En Ultra simple, le total est annoncé à l'ouverture du paiement.

## 5.3.2 — La voix parle la langue de l'appli (23/12/2026)
- La voix suit la langue de la personne connectée (langue de la boutique, ou celle du vendeur dans Équipe). Chaque téléphone peut aussi choisir une autre langue : Plus → Mode de l'appli → Langue de la voix.
- **Lues par le téléphone** quand il a la voix : français, anglais, arabe ; kiswahili et haoussa sur les téléphones qui ont ces voix (traductions à faire relire). Phrases traduites : total, monnaie à rendre, compte juste, il manque, consignes de l'Ultra simple, vendu aujourd'hui, ajout de produit.
- **Langues sans voix sur les téléphones** (dioula, baoulé, bété, wolof, bambara, lingala, langue ajoutée) : la patronne enregistre les 12 phrases avec sa voix (5 s chacune). Elles passent sur tous les téléphones de la boutique. Les montants sont dits en français à la suite. Sans enregistrement, la voix parle français.
- « Écouter un essai » pour vérifier la langue sur le téléphone.
- En Ultra simple, la voix dit aussi « Il manque… » quand les billets ne suffisent pas.
- Appli mobile : autorisation du micro ajoutée (relancer `node scripts/native-setup.mjs` après `npx cap add`).

## 5.3.3 — Voix plus naturelle (23/12/2026)
- **Appli Android/iPhone** : la voix passe par la synthèse du téléphone (voix Google sur Android, voix Apple sur iPhone) grâce au module `@capacitor-community/text-to-speech`, au lieu du navigateur intégré. Faire `npm install` puis `npx cap sync`.
- **Meilleure voix choisie toute seule** : les voix « naturelles », « réseau », Google ou Apple améliorées passent devant ; les voix robot (eSpeak, Pico…) sont écartées.
- **Réglages de la voix** (Plus → Mode de l'appli → Langue de la voix) : choisir la voix du téléphone, la vitesse (lente, normale, rapide), « Écouter un essai ».
- **« La voix fait robot ? »** : sur Android, ouvre l'installation des voix Google ; ailleurs, explique comment télécharger une voix de haute qualité (Android et iPhone).
- **Votre propre voix aussi en français** : la patronne peut enregistrer les 12 phrases avec sa voix (ou celle d'une vendeuse) ; seuls les montants sont dits par le téléphone.
- Texte plus fluide à l'oral (pauses, montants groupés), vitesse normale à 1 au lieu de 0,93.
- La monnaie tapée à la main est annoncée une seule fois, après la frappe.

## 5.4 — Prêt pour le pilote (23/12/2026)
- **Correction importante** : au-delà d'environ 15 000 ventes, le téléphone n'enregistrait plus (mémoire « localStorage » pleine, vers 5 millions de caractères). Les données vont maintenant aussi dans IndexedDB (des centaines de Mo). La copie la plus récente est reprise au démarrage. Les empreintes de synchronisation sont 10 fois plus petites.
- **Téléphones modestes et grandes boutiques** : la caisse, le stock et l'Ultra simple affichent 60 produits, puis « Afficher plus ». La sauvegarde se fait juste après l'affichage, et tout de suite si l'appli passe en arrière-plan. Mesures (processeur ralenti 6×, 2 000 produits, 20 000 ventes) : caisse 1,7 s → 0,17 s, encaisser 2,0 s → 0,17 s, stock 2,3 s → 0,16 s.
- **Relevé pilote** (console → Pilote) : par boutique et sur 28 jours, temps médian d'une vente de 3 articles, ventes corrigées ou annulées, jours utilisés, jours où le patron regarde, erreurs de l'appli, écrans jamais ouverts. En vert, le seuil du plan pilote est tenu. Compteurs anonymes : aucun client, montant ni produit.
- **Erreurs de l'appli** remontées automatiquement au serveur (20 au plus par jour et par téléphone).
- **Page de santé** `/healthz` pour la surveillance (UptimeRobot) : 200 si le serveur écrit bien ses données, 503 sinon. Indique aussi l'âge de la dernière sauvegarde et si le disque est configuré.

## 5.4.1 — Photos de caisse (23/12/2026)
- Les photos de la caisse et de l'Ultra simple ne sont plus recadrées. Le produit est montré en entier, centré, avec des coins arrondis et une ombre douce, sur un fond flou tiré de sa propre photo. Vignettes carrées.
- Photos deux fois plus nettes : vignettes de 480 px au lieu de 240 (600 px pour les photos embellies). Les anciennes photos sont refaites en arrière-plan à partir de la grande photo, 30 par démarrage.
- Mode nuit : fond foncé, ombre adaptée.

## 5.5 — Importer une liste de produits (24/12/2026)
- **Stock → Importer une liste** (patronne) : un fichier Excel (.xlsx) ou CSV, une ligne par produit. Tout se lit dans le téléphone, rien n'est envoyé ailleurs.
- Les colonnes sont reconnues par leur titre : nom ou désignation, prix de vente, prix d'achat, quantité, seuil, catégorie ou famille, code-barres, prix de gros, unité. On peut changer chaque colonne avant d'importer. Un titre ou des lignes vides au-dessus du tableau sont sautés. Un fichier sans titres est deviné (texte = nom, puis les colonnes de chiffres = prix et stock).
- Montants compris dans toutes les écritures : « 18 500 », « 18500 FCFA », « 1.500 », « 1 400,50 ». CSV en ; , ou tabulation, accents Windows compris.
- Aperçu avant l'import : nouveaux produits, produits déjà présents (même code-barres ou même nom), lignes ignorées (sans nom, sans prix, en double) avec leur numéro.
- Produits déjà présents : « Ne pas toucher » ou « Mettre à jour prix et stock ». Le stock passe par une correction, notée au journal.
- **Annuler cet import** juste après : les produits créés sont retirés, les produits mis à jour reviennent comme avant.
- Modèle à remplir téléchargeable. Jusqu'à 5 000 lignes. Testé avec 240 articles de quincaillerie.
- Le message « Beaucoup de produits à saisir ? Importer » s'affiche dans le stock tant qu'il y a moins de 15 produits.

## 5.5.1 — Accueil rapide et journal de secours (24/12/2026)
Mesures sur un téléphone modeste simulé (processeur ralenti 6 fois, 2 000 produits, 20 000 ventes) :
- **Accueil du patron** : 2,7 s → 0,07 s en mode complet, 0,53 s → 0,07 s en Essentiel. Le calcul du jour de chaque vente est gardé en mémoire, et les ventes du jour sont trouvées sans parcourir toute l'année.
- **Liste des ventes du jour**, bilan, chiffres du jour : même principe, 5 à 10 fois plus rapides.
- **Alertes** : calculées une seule fois par écran au lieu de trois (accueil, cloche, pastille), et de nouveau dès qu'une donnée change.
- **Encaisser dans une grosse boutique** : l'écriture sur le téléphone attend un moment libre (une seule pour une série de ventes rapprochées), donc la caisse ne se fige plus après chaque vente.
- **Journal de secours** : si l'appli est fermée pendant l'écriture, les dernières ventes, mouvements et réglages sont gardés à part puis remis au démarrage. Testé : vente puis rechargement immédiat, rien de perdu.

## 5.6 — Vitrine haut de gamme (24/12/2026)
La vitrine garde sa structure, ses couleurs et sa façon de commander ; seule la finition change.
- **Photos jamais recadrées** dans la grille, la fiche produit et la galerie : le produit entier, centré, coins arrondis, ombre douce, sur un fond flou tiré de sa propre photo (même principe que la caisse). Léger soulèvement au survol sur ordinateur.
- **Bandeau** : une seule photo mise en valeur (le produit entier sur son flou, apparition douce) au lieu de la mosaïque de 3 photos de boutique. La photo de couverture (Vitrine Pro) reste prioritaire.
- **Produits sans photo** : initiale sur un fond légèrement teinté de la couleur de la boutique ; catégorie en bas à gauche, jamais coupée ni cachée par le bouton +.
- Espacement plus généreux de la grille sur grand écran.
- Bandeau sur ordinateur : suppression du fin trait clair entre le texte et la photo de couverture.
- `recette/ameliorations/build.py` + `render.py` : crée une boutique de démonstration « Maison Awa » (8 soins, couverture, logo, promos, collection) pour les captures commerciales.

## 5.6.1 — Flèche retour (24/12/2026)
- Une flèche « retour » en haut à gauche sur toutes les pages qui ne sont pas un onglet du bas (Voix, Équipe, Fidélité, Paramètres…), dans tous les modes et en mode nuit. Elle ramène à la page précédente, ou à l'onglet principal si on est arrivé directement (par une notification). Sur ces pages, la pastille du nom laisse la place à la flèche, pour que le nom de la boutique ne soit pas coupé.
- Le geste depuis le bord gauche et le bouton retour d'Android marchent toujours.

## 5.7 : film d'ouverture de la vitrine et vidéo pour les statuts (Vitrine Pro)
- À l'arrivée sur la vitrine, un court film (environ 9 s) : le nom de la boutique, puis 4 produits en photo avec leur prix (promos et nouveautés d'abord), puis « Entrer dans la boutique ». Barres de progression façon statut, bouton « Passer », un toucher n'importe où arrête le film.
- Joué une seule fois par visite ; jamais quand le client revient d'un paiement ou d'un lien de commande ; jamais si le téléphone demande moins d'animations ; il faut au moins 3 produits avec photo.
- Sans photo de couverture, le bandeau du haut fait ensuite défiler doucement les photos des produits.
- Dans l'appli, Vitrine > « Film et vidéo » : interrupteur du film et bouton « Créer la vidéo pour mes statuts ». Le téléphone fabrique une vraie vidéo verticale de 15 s (MP4 quand le téléphone le permet, sinon WebM) avec 5 produits, prix, couleur, logo et lien de la vitrine, à partager en statut WhatsApp, TikTok ou Instagram, ou à enregistrer.
- Réservé à la formule Vitrine Pro (droit « vitFilm », réglable dans la console).

## 5.8 : maquis et restaurant (tables et additions)
- Nouvelle fonction à activer : Plus > Fonctions de l'appli > « Maquis et restaurant ». L'onglet Caisse devient « Tables ».
- Plan des tables (8 par défaut ; le patron les nomme : Terrasse 1, VIP…). Table libre en pointillé, table occupée en sombre avec le montant, la durée et la serveuse ; contour orange au-delà de 4 h.
- Toucher une table libre ouvre la caisse habituelle avec un bandeau « Table 3 » : on touche plats et boissons puis « Envoyer à la table ». On rajoute autant de fois qu'il faut pendant le repas.
- Addition : Encaisser tout, Payer une partie (chacun ses plats), Diviser (montant par personne), Montrer ou envoyer l'addition provisoire, Changer de table, Annuler l'addition (raison + code du patron).
- Retirer un article : seul juste après l'avoir ajouté (5 min), sinon avec le code du patron. Tout est noté au journal.
- La vente et le stock ne sont comptés qu'au paiement ; chaque vente garde le nom de sa table.
- Produits « Plat cuisiné, sans stock » (garba, poulet braisé…) : pas de comptage ni d'alerte de rupture. Les boissons gardent leur stock.
- Plusieurs serveuses sur plusieurs téléphones : les additions se fusionnent ligne par ligne, rien ne se perd.
- « Vente au comptoir, à emporter » reste disponible depuis le plan des tables.
- Accueil du patron : « N tables en cours · montant ».
- Pas encore en mode Ultra simple.

## 5.8.1 : badge refusé hors de la boutique (option)
- Équipe & droits > Position des vendeurs : nouvel interrupteur « Refuser le badge hors de la boutique » (visible une fois la position de la boutique enregistrée).
- À l'ouverture de caisse, le téléphone vérifie la position avant d'ouvrir. Loin de la boutique, ou localisation refusée / introuvable : le code (ou l'empreinte) du patron est demandé ; sans code, la caisse reste fermée avec un message « Badge impossible ici » et un bouton « Réessayer ».
- GPS imprécis (> 300 m) : deuxième mesure automatique avant de refuser.
- Chaque refus est noté au journal et remonte dans les alertes du patron ; un badge forcé avec le code affiche « Badgé hors boutique avec votre code » dans Contrôle.
- Chaque boutique garde sa position et son rayon ; option éteinte : comportement d'avant (badge permis, signalé si loin).

## 5.8.2 : badge validé à distance par le patron
- Badge refusé hors de la boutique : la vendeuse choisit « Demander au patron à distance », « Le patron est là : son code » ou « Je vais à la boutique ».
- À distance : la demande part par la synchronisation (vérifiée toutes les 4 s pendant l'attente) ; le patron reçoit une notification sur son téléphone (si les notifications sont activées), la demande s'ouvre d'elle-même dans l'appli et apparaît dans ses alertes, avec « Voir où elle se trouve » sur la carte, puis Accepter ou Refuser.
- La vendeuse voit un écran d'attente avec le temps écoulé ; accepté : la caisse s'ouvre seule ; refusé ou sans réponse après 15 min : « Badge impossible ici ».
- Tout est noté au journal ; dans Contrôle : « Badge hors boutique validé à distance ».
- Serveur : nouvelle collection « reqs » et notification « … demande à badger hors de la boutique ».

## 5.8.3 : vitrine des maquis et restaurants
- Avec « Maquis et restaurant », les plats marqués « sans stock » restent commandables sur la vitrine (avant : affichés « Épuisé ») et portent la mention « Préparé à la commande ». Les boissons gardent leur stock réel.
- La commande arrive dans l'appli comme d'habitude (à livrer ou à emporter) ; à l'encaissement, seul le stock des boissons baisse.

## 5.8.4 : recette du parcours client (79/79) et corrections
- Maquis : deux téléphones qui ouvrent la même table avant la synchro → les additions se fondent en une seule (paiement compté même sur l'ancienne).
- Contrôle : « saisi à la main » seulement pour les produits avec code-barres ou étiquettes.
- Accueil : vendeuse partie → « Partie à 00:22 » au lieu de « Pas encore arrivée ».
- Produits sans photo : initiales du produit sur une couleur de catégorie (au lieu de 3 lettres de catégorie).
- En-tête : « En service » / « Vendeur » quand l'ouverture de caisse n'est pas utilisée.
- Scénario rejouable : recette/ameliorations/parcours-client.py (+ captures dans parcours-client/).

## 5.9 : chiffre d'affaires par période
- Nouvel écran « Chiffre d'affaires » (Plus › Argent, carte « Aujourd'hui » de l'accueil simple, bouton sous le chiffre de l'accueil complet).
- Jour (par heure), Semaine (lundi → dimanche, par jour), Mois (par jour), Année (par mois), Dates au choix (par jour, ou par mois au-delà de 2 mois).
- Flèches pour remonter le temps (semaine dernière, décembre 2025…). Comparaison avec la période d'avant ; si la période est en cours, au même moment (ex. lundi → mercredi contre lundi → mercredi).
- Ventes, panier moyen, marge, dépenses, bénéfice net, meilleur jour/mois, paiements, meilleurs produits, par vendeur, par rayon.
- Envoi du bilan de la période sur WhatsApp, export Excel (CSV) des ventes de la période.
- Correction : le bouton « Voir tous les chiffres » de l'accueil simple ne répondait plus depuis la 5.8.

## 5.10 : parrainage et agents commerciaux
- Chaque boutique en ligne a un code de parrainage (6 caractères). Appli : Plus › Argent › « Parrainer une boutique » : code, envoi WhatsApp avec le lien, copie du lien, inscrites et jours gagnés.
- Lien du site avec ?ref=CODE : bandeau « Invitée par … », le code suit jusqu'à l'inscription. Champ « Code de parrainage (facultatif) » à la création de la boutique et à la mise en ligne, vérifié en direct.
- Au PREMIER abonnement payé de la filleule (console ou Wave), les deux boutiques gagnent des jours offerts (30 par défaut, réglables ou à arrêter dans la console). Une seule fois par filleule.
- Console › « Agents et parrainage » : agents commerciaux avec code AG…, % et durée de commission (30 % pendant 3 mois par défaut), boutiques apportées, payantes, commission gagnée, versements notés (annulables), message WhatsApp pour donner son code à l'agent.
- Fiche boutique : « Apportée par » (agent ou boutique), rattachement à la main, son propre code et ses filleules.

## 5.11 : visite guidée à la première utilisation
- À la première ouverture, une courte visite éclaire les vrais boutons un par un (le reste s'assombrit), avec Passer, Retour, Continuer et « 2 sur 4 ».
- Une visite par personne : patronne (journée, caisse ou tables, Contrôle, assistant, Plus), vendeuse (ouvrir sa caisse, vendre, encaisser), vendeuse en ultra simple (3 grandes étapes, lues à voix haute si la voix est activée), serveuse de maquis (table libre, commande, table occupée, comptoir).
- Un bouton absent (fonction éteinte) : l'étape est retirée. La visite ne revient plus une fois finie ou passée, sur ce téléphone. Plus › Boutique › « Revoir la visite guidée ».
- Bulles « Nouveau » la première fois qu'on ouvre Chiffre d'affaires, Contrôle, Stock, Vitrine, Parrainage, Équipe, Alertes et Tables : une phrase, fermée d'un geste, ne revient plus.
- Les robots de test (navigator.webdriver) ne voient pas la visite, sauf demande explicite.

## 5.12 : scan malin, facture en photo, réassort, bilan du mois, annuaire
- **Scan qui remplit la fiche** : « Scanner le code-barres » en haut d'un nouveau produit (ou code tapé). D'abord le catalogue partagé BoutikTak (nom, rayon, unité déjà donnés par d'autres boutiques ; jamais les prix ni le nom de la boutique ; une voix par boutique), sinon Open Food Facts (nom, marque, contenance, photo). « Utiliser » remplit la fiche ; il reste le prix. Un code inconnu scanné à la caisse par la patronne propose de créer le produit.
- **Facture fournisseur en photo** (fonction « Facture fournisseur en photo (IA) », serveur avec clé IA) : Stock › « Photo de la facture » ou depuis la Réception. Lignes lues, cartons convertis en unités, rapprochées des produits (code, nom), hausses de prix d'achat signalées, nouveau produit ou ligne ignorée au choix, puis la Réception habituelle s'ouvre déjà remplie (fournisseur, note, montant).
- **« Il vous reste 4 jours »** : rythme de vente sur 28 jours, jours de stock restants, alerte avant la rupture (délai de livraison + 2 jours), bandeau en haut du Stock, écran « À commander » avec quantités pour 14 jours (réglables), commande fournisseur WhatsApp préremplie.
- **Bilan du mois** : écran « Bilan de novembre » (CA comparé au mois d'avant, bénéfice net, meilleur jour, meilleure vendeuse, manques en caisse, top 3, produits qui dorment et l'argent immobilisé), envoi WhatsApp ; carte sur l'accueil du 1er au 10 ; notification du serveur le 1er à 9 h ; lien depuis Chiffre d'affaires › Mois.
- **Annuaire des vitrines** : /boutiques, /boutiques/abidjan/yopougon… Inscription volontaire dans Vitrine › « Apparaître dans l'annuaire » (ville, quartier, type). Recherche par boutique, produit ou quartier, filtres par quartier et type. Lien dans le pied de page du site.

## 5.12.1 — La visite guidée ne se cache plus
- La visite attend que les fenêtres du début (avis de position, messages, code, scanner) soient fermées avant de commencer.
- Si une fenêtre s'ouvre pendant la visite, la visite se met en pause puis reprend à la même étape.

## 5.12.2 — Compteur visible sur les photos
- Dans la caisse (et en mode Ultra simple), le nombre d'articles ajoutés reste au-dessus de la photo du produit au lieu d'être caché dessous.

## 5.12.3 — La voix parle partout dans la langue choisie
- Avant, seules les phrases de la caisse (total, monnaie, « touchez la photo »…) suivaient la langue de la voix. Maintenant aussi : le résumé de l'accueil et les boutons « Écouter » des cartes, les étapes du démarrage, la visite guidée, le comptage du tiroir, « boutique prête », les nouvelles commandes en ligne, l'objectif atteint et « produit ajouté ».
- Anglais et arabe : phrases traduites, lues avec la voix du téléphone.
- Baoulé, bété : pas de voix sur les téléphones, donc français, sauf les phrases enregistrées dans Réglages › Voix.
- Restent en français : les réponses de l'assistant et la lecture des autres écrans, qui sont écrits en français.

## 5.13 — Vitrine encore plus belle (sans changer sa structure)
- Produit sans photo : une étiquette imprimée, teintée selon sa catégorie, avec l'initiale, le nom et la catégorie (au lieu d'une simple lettre).
- En-tête : grain de papier, lumière plus douce, grande initiale en filigrane quand il n'y a pas de photo, reflet sur le bouton « Découvrir ».
- Petits titres au-dessus des rubriques (Catalogue, Bonnes affaires, Sélection), cartes de confiance avec pastille, produits avec ombre et léger soulèvement au survol.
- « Ajouté au panier » s'affiche en bas et ne cache plus le titre du panier.

## 5.14 — Modèle de vitrine « Arche » (Vitrine Pro)
- Nouveau choix dans Vitrine › Style de la vitrine › Modèle : Classique ou Arche.
- Arche : produits dans des arches, grand produit vedette avec macaron promo et étiquette de prix, bandeau qui défile, catégories en ronds (comme les statuts), promos en mosaïque, bloc « La boutique » aux couleurs de la boutique, barre panier arrondie.
- Réservé à Vitrine Pro, comme la couleur, le logo et la photo de couverture.
- Pour toutes les vitrines : bouton « Ajouter » écrit (au lieu de « + »), « Dans le panier » sur les articles pris, petites photos des articles dans la barre du panier.

## 5.15 — Vitrine « Menu » pour les restaurants
- En mode restaurant, la vitrine devient un menu : rubriques (Plats, Grillades, Boissons…) avec onglets qui suivent, plats en liste avec photo, description et prix.
- Mode sombre ou clair : choisi par la patronne (Sombre, Clair, Selon le téléphone) ; le client peut basculer d'un geste.
- Plat du jour mis en avant (étoile dans « Menu du jour »).
- Plats épuisés aujourd'hui : grisés sur la vitrine et dans la caisse jusqu'au lendemain, refusés par le serveur.
- Horaires d'ouverture : « Ouvert jusqu'à 23 h » / « Fermé · ouvre à 11 h » ; hors horaires, on ne peut pas commander.
- Livraison, à emporter, sur place à l'avance : la patronne choisit ce qu'elle propose.
- Choix des plats (accompagnement, piment, cuisson, suppléments payants) et mot pour la cuisine. Se règlent dans la fiche produit : « Accompagnement* : Attiéké, Alloco +500, Riz ».
- Commande depuis la table : QR code à imprimer pour chaque table (Tables › QR des tables). Le client scanne, choisit, envoie ; la commande arrive directement dans l'addition de la table, marquée « Client », sans doublon même avec plusieurs téléphones.
- Correction : l'alerte « Synchronisation arrêtée » s'affichait avec jusqu'à 15 s de retard.

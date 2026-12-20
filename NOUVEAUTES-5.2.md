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

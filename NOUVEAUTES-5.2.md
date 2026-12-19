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

# Boutik 5.2 — refonte haut de gamme « Luxe sobre »

## Style
- Nouvelle palette : ivoire, noir encre, braise (orange Boutik approfondi). Le mode nuit « Onyx & Or » est conservé.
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

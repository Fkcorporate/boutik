| N° | Module | Scénario | Attendu | Statut |
| --- | --- | --- | --- | --- |
| A01 | Installation | Monnaie proposée selon le pays du téléphone (Abidjan) | Franc CFA UEMOA | OK |
| A02 | Installation | Code secret de 5 chiffres refusé | Refus | OK |
| A03 | Installation | Création de la boutique (code à 6 chiffres, démo) | Boutique créée, produits et vendeuse de démo | OK |
| A04 | Accès | Mauvais code propriétaire refusé et tracé | Pas de connexion, « Code erroné » au journal | OK |
| A05 | Accès | Connexion propriétaire avec code à 6 chiffres | Accueil propriétaire | OK |
| A06 | Accès | Connexion vendeuse avec code à 4 chiffres | Écran Caisse vendeuse | OK |
| A07 | Accès | Connexion propriétaire par visage ou empreinte | Bouton sur l'écran de connexion, connexion réussie | OK |
| A08 | Accès | Interdire la biométrie aux vendeuses | Réglage enregistré | OK |
| B01 | Stock | Créer un produit avec photo (formulaire) | Prix 650, coût 480, 1 photo, code article | OK |
| B02 | Stock | Produit dicté à voix haute | Nom, prix, coût et stock remplis | OK |
| B03 | Stock | Réception de marchandise | Stock = 48 | OK |
| B04 | Stock | Préparer les étiquettes QR | Feuille d'étiquettes proposée | OK |
| B05 | Stock | Alerte de stock bas calculée | Au moins un article sous le seuil après ventes | OK |
| C01 | Caisse | Ouvrir sa caisse avec fond de caisse | Poste ouvert | OK |
| C02 | Caisse | Vente en espèces avec billets et monnaie | Total 1 950 + 650 (scan), monnaie affichée, reçu | OK |
| C03 | Caisse | Vente enregistrée au nom de la vendeuse, stock décrémenté | user = vendeuse, stock baissé | OK |
| C04 | Caisse | Vente Mobile Money avec référence | pay = momo, opérateur, référence | OK |
| C05 | Caisse | Vente à crédit (client, échéance) | pay = credit, client enregistré | OK |
| C06 | Caisse | Remise par une vendeuse = code de la propriétaire | Pavé d'autorisation, remise appliquée après code | OK |
| C07 | Caisse | Demande d'annulation envoyée à la propriétaire | Demande en attente | OK |
| C08 | Caisse | Vente sans internet | Vente enregistrée hors connexion | OK |
| D01 | Contrôle | Fermeture de caisse comptée à l'aveugle | La vendeuse ne voit pas le montant attendu | OK |
| D02 | Contrôle | Écart calculé à la fermeture | Manque de 500 | OK |
| D03 | Contrôle | La propriétaire voit le manque | « Manque 500 » sur Contrôle | OK |
| D04 | Contrôle | Valider le poste | Statut vérifié | OK |
| D05 | Contrôle | Annulation validée, stock remis | Vente annulée | OK |
| D06 | Pilotage | Chiffres du jour sur l'accueil | Chiffre d'affaires, marge, ventes | OK |
| E01 | Inventaire | Créer un compte Inventaire (code 6 chiffres) | Compte rôle inv | OK |
| E02 | Inventaire | L'inventoriste ne voit que l'inventaire | Un seul onglet, accès stock redirigé | OK |
| E03 | Inventaire | Comptage à l'aveugle envoyé à la propriétaire | Comptage en attente de validation | OK |
| F01 | Synchro | Mettre la boutique en ligne | Boutique créée sur le serveur | OK |
| F02 | Synchro | Rejoindre la boutique avec le code à 6 chiffres | Même boutique, produits et ventes | OK |
| F03 | Synchro | Vente faite sur le 2e téléphone visible chez la propriétaire | Vente reçue | OK |
| F04 | Vitrine | Publier la vitrine | Page publique avec les articles en stock | OK |
| F05 | Vitrine | Aperçu de partage (balises og) | og:title présent | OK |
| F06 | Vitrine | Commande en ligne avec frais du quartier | Total 1300, frais 1 000 | OK |
| F07 | Vitrine | Quartier inconnu refusé | Refus 400 | OK |
| F08 | Vitrine | Commande au-delà du stock refusée | Refus 409 | OK |
| F09 | Vitrine | « Autre quartier » : frais à confirmer | fee = null | OK |
| F10 | Vitrine | Accepter la commande → vente à livrer, stock mis à jour | Panier rempli, quartier et frais repris, stock -2 | OK |
| F11 | Vitrine | La cliente voit sa commande acceptée | Statut ok ou liv | OK |
| F12 | Vitrine | Refuser une commande | Statut no | OK |
| F13 | Vitrine | Compteur de visites (robots et aperçus exclus) | ≥ 5 visiteurs, aperçus WhatsApp non comptés | OK |
| F14 | Vitrine | Promo (prix barré) et collection visibles pendant l'essai | was présent, collection « Essentiels » | OK |
| F15 | Vitrine | Panier client : quartier et frais ajoutés au total | Total = article + 1 500 | OK |
| G01 | Monnaies | Boutique en euros (proposé en France), démo convertie | EUR, prix de démo en euros | OK |
| G02 | Monnaies | Vente en euros au centime, monnaie rendue | 4,05 €, rendre 0,95 | OK |
| G03 | Monnaies | Billets et comptage de caisse adaptés à l'euro | Billets €, comptage au centime | OK |
| I01 | Console | Ancienne adresse /admin cachée | 404 | OK |
| I02 | Console | Console sur /fabio | 200 | OK |
| I03 | Console | Mot de passe faux refusé | Refus | OK |
| I04 | Console | Connexion à la console | Jeton reçu | OK |
| I05 | Console | Liste des boutiques en ligne | La boutique de la recette apparaît | OK |
| I06 | Console | Activer un abonnement payé | Abonnement prolongé | OK |
| I07 | Console | Sans Vitrine Pro : promos et collections masquées | Pas de prix barré ni collection | OK |
| I08 | Console | Activer Vitrine Pro → options visibles | Promo et collection de retour | OK |
| I09 | Console | Monnaies du site et WhatsApp assistance réglables | Taux GNF 15 000, numéro enregistré | OK |
| J01 | Site | Tarifs dans la monnaie du visiteur (Abidjan) | FCFA | OK |
| J02 | Site | Tarifs dans la monnaie du visiteur (Paris) | € | OK |
| J03 | Site | Tarifs dans la monnaie du visiteur (Conakry) | GNF | OK |
| J04 | Site | Vidéos servies en lecture partielle (iPhone) | 206 | OK |
| J05 | Site | Tutoriel en plein écran sur téléphone, pas de débordement | Lecteur ouvert, largeur 390 | OK |
| K01 | Sécurité | Synchro refusée avec une mauvaise clé | Refus 401/403 | OK |
| K02 | Sécurité | Nom de produit piégé (HTML) neutralisé sur la vitrine | Aucun code exécuté | OK |
| K03 | Sécurité | Limite anti-spam des commandes (8 par heure et par adresse) | Refus 429 au-delà | OK |
| K04 | Sécurité | Données conservées après redémarrage du serveur | Vitrine toujours là | OK |
| L01 | Simplicité | Accueil simple pour la propriétaire (mode facile) | Cartes simples + voix | OK |
| L02 | Simplicité | Bouton « Besoin d'aide ? » sur l'écran de connexion | Présent | OK |
| Z01 | Qualité | Aucune erreur JavaScript pendant toute la recette | 0 erreur | OK |

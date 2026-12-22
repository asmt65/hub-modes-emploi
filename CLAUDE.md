# Hub des modes d'emploi ASMT 65

Site statique (GitHub Pages) destiné aux collaborateurs de l'ASMT 65. Aucun build côté GitHub : les fichiers générés sont commités.

## Structure
- `index.html` : l'application (accueil, filtres, recherche, lecture d'un document). Ne contient aucun contenu.
- `data.js` : généré. Catalogue + texte de recherche.
- `docs/<slug>/pNN.webp` : généré. Pages du PDF rendues en images.
- `contenu/<slug>/fiche.json` + `source.pdf` : la source de chaque mode d'emploi.
- `outils/construire.py` : régénère `data.js` et `docs/`.

## Ajouter ou mettre à jour un mode d'emploi
1. Récupérer le PDF joint à la conversation et la consigne (titre, logiciel, thématique, public, nouveau ou mise à jour, note, référence du dépôt).
2. Créer `contenu/<slug>/` et y placer `source.pdf`. **Flouter ensuite les noms avant toute publication : le site est public.**
   - `python3 outils/noms.py reperer <slug>` liste, page par page, les mots en capitales, les e-mails et les mots à majuscule lus dans les captures.
   - Y relever tout ce qui désigne une personne ou une entreprise réelle : salariés, adhérents, contacts, médecins, collègues, identifiants de connexion, e-mails. Les données de test évidentes (« ENTREPRISE TEST », « Test Médecin ») peuvent rester.
   - `python3 outils/noms.py flouter <slug> nom1 nom2 …` ajoute les zones dans `fiche.json`, qui doit déjà exister : écrire la fiche de l'étape 3 avant cette commande (suffixe `=` pour une correspondance exacte, utile pour les mots courts ou ambigus).
   - Regarder ensuite en image les pages à captures : la reconnaissance rate les textes très petits (rendez-vous d'agenda, lignes de tableau). Compléter à la main dans `masques` (fractions de la page : `[x0, y0, x1, y1]`), champ par champ (nom, date de naissance, adresse, téléphone, e-mail, adhérent). **Ne jamais flouter une capture entière** : l'écran doit rester lisible, seules les données personnelles disparaissent.
   - **Ne montrer que ce qui sert à l'étape** (consigne de Florent) : dans `retouches` de `fiche.json`, par numéro de page, `caches` recouvre une zone d'un aplat (`[x0, y0, x1, y1]`) et `coupes` retire une bande horizontale (`[y0, y1]`), en fractions de l'image publiée et non de la page du PDF. Y mettre les bouts d'écran sans rapport, les lignes de dossiers réels en trop, les diagnostics et résultats de santé même de démonstration, les adresses de connexion avec jeton. Pour un nom, préférer un aplat au flou, qui peut rester devinable.
   - Toute information de santé liée à une personne ou à une entreprise identifiable : masquer la zone entière et le signaler à Florent.
   - Ne proposer le PDF d'origine en téléchargement (`pdf_telechargeable: true`) que s'il ne contient aucune donnée de ce type. En cas de doute, publier sans captures (`"captures": false`).
3. Écrire `contenu/<slug>/fiche.json` (voir `contenu/pulse-teleconsultation/fiche.json`). Découper en chapitres avec leurs numéros de pages. Rédiger `essentiel` selon la section « Rédiger la synthèse » ci-dessous : fidèle au document, étapes numérotées, phrases courtes, vouvoiement, libellés exacts de l'écran entre « ». Ne rien inventer ; ne pas reprendre les notes de travail du rédacteur (« capture à refaire », « lien à afficher »), mais les signaler à Florent.
4. Mise à jour : même slug, remplacer `source.pdf`, incrémenter `version`, changer `date`, renseigner `note`.
5. `python3 outils/construire.py <slug>`, vérifier le rendu, commiter, pousser sur `main`.
6. Passer le dépôt en `statut: "publie"` dans le journal de la page « Dépôt des modes d'emploi » (artifact, collection `depots`).

## Rédiger la synthèse : utile avant tout
Le lecteur est un collaborateur devant son écran, qui veut faire quelque chose maintenant. La synthèse n'est pas un résumé du PDF : c'est ce qu'il lui faut pour y arriver.

- **Découper par tâche, pas par chapitre du PDF.** Un titre d'étape répond à « je veux… » : « Créer une demande d'intervention », pas « Chapitre IV ». Fusionner les chapitres trop minces, scinder ceux qui couvrent plusieurs tâches. Viser 4 à 12 étapes par document.
- **Ne perdre aucun contenu** (consigne de Florent) : tout ce que dit le document doit se retrouver dans la synthèse, y compris l'écran d'accueil, les menus et les descriptions d'écran. Reformuler à la marge, regrouper, mettre en ordre pour que ce soit facile à utiliser, mais ne rien retirer et ne jamais changer le sens.
- **Chasser les coquilles** : relire la fiche publiée mot à mot, et lister à Florent les coquilles du document source.
- **Commencer par le geste.** Étapes numérotées, un geste par ligne, le libellé exact du bouton entre « ». Le contexte vient après, en une phrase, seulement s'il change ce que fait le lecteur.
- **Faire ressortir les pièges et les règles maison** (encadré `alerte`) : cases cochées par défaut, champs à remplir en premier, valeurs imposées à l'ASMT, erreurs fréquentes. C'est souvent la partie la plus utile du document.
- **Dire ce qui n'est pas utilisé à l'ASMT** en une ligne, pour éviter au lecteur de chercher.
- **Rester lisible.** Une étape couvre une tâche : si elle s'allonge, la scinder plutôt que couper du contenu.
- **Ne rien inventer, ne rien deviner.** Si le PDF est flou ou incomplet sur un point, ne pas combler : le signaler à Florent.
- **Chaque capture sous le geste qu'elle illustre** (consigne de Florent) : dans `essentiel`, `[[6a|légende]]` insère la capture `6a`, et `[[.coeur]]` une petite icône dans la ligne. Déclarer chaque capture dans `vues` de la fiche : `"6a": [page, x0, y0, x1, y1]`, en fractions de l'image publiée (masques et coupes compris). Reprendre les libellés exacts de l'écran, et citer les pastilles numérotées de la capture (« repère 2 »). Ne pas y mettre une capture illisible. Les pages complètes restent repliées en bas de l'étape.
- **Icônes du logiciel dans le texte** (consigne de Florent) : chaque fois que le document montre une icône ou un bouton (⋮, ⊕, œil, crayon, onglet, bouton coloré), l'insérer telle quelle avec `[[.id]]`, jamais la remplacer par un caractère ou un mot. `python3 outils/vues.py <slug> <dossier>` repère toutes les images du PDF (captures et icônes), donne leurs coordonnées dans l'image publiée et écrit une planche d'icônes numérotées à regarder. Attention : les `coupes` de `retouches` décalent les coordonnées de la page concernée.
- **Légendes numérotées complètes** : quand une capture porte des pastilles ou des numéros, chaque numéro apparaît dans le texte, dans l'ordre, avec son icône. Un numéro que le document n'explique pas est cité quand même (« non décrit dans ce guide ») et signalé à Florent. Les listes visibles seulement sur une capture (statuts, motifs, délais, modèles) sont reprises en texte.
- Contrôle final : ouvrir chaque étape dans un navigateur et la suivre comme un utilisateur, texte et capture ensemble.
- **Les captures servent de preuve, pas de contenu.** Le lecteur doit pouvoir réussir avec le texte seul.
- **Contrôle de cohérence page par page** avant de publier : repasser le document source page par page (texte et pages à captures) et vérifier que chaque information figure dans la fiche, au bon endroit, avec le même sens. Signaler ce que le document annonce sans le montrer (schéma absent, renvoi vide).
- Avant de publier, relire chaque étape avec une question : « un collègue qui n'a jamais fait cette manipulation y arrive-t-il avec ça ? »

## Règles
- Recherche : sans accents, tolérante aux fautes de frappe, triée par pertinence. Les synonymes et abréviations maison sont dans la constante `SYNONYMES` de `index.html` (un groupe de termes équivalents par ligne, sans accents) ; la compléter quand Florent signale un terme que les collaborateurs utilisent.
- `"captures": false` dans une fiche publie le document sans ses pages d'origine (cas d'un PDF dont les captures contiennent des données réelles). Remettre à `true` une fois le PDF nettoyé.
- Les `source.pdf` ne sont pas versionnés (`.gitignore`) : le dépôt est public et un PDF peut contenir des données que les masques ne couvrent pas. Pour régénérer les images d'un document, redemander le PDF. Sans `source.pdf`, `construire.py` conserve l'entrée déjà publiée dans `data.js` : on peut donc ajouter un document sans avoir les PDF des autres.
- Identité visuelle et ton : ceux de l'extranet ASMT (choix de Florent). Fond bleu profond : bleu vif de l'extranet en halo en haut de page, descendant vers le bleu nuit (compromis retenu après essais du bleu clair et du bleu nuit), cartes blanches très arrondies, accents en dégradé rose #EF599A → orange #F37537, bleu #2091D0, police Lato, titres de carte en capitales bicolores avec épingle et soulignement pointillé, listes à puces bleues. Libellés simples et directs, comme sur l'extranet (« Rechercher un mode d'emploi », « Toutes les étapes », « [NOUVEAU] », « Ajouté le… »). Documents et étapes présentés en cartes avec un émoji (champ `icone` de la fiche, un par document et par étape, choisi pour évoquer la tâche). Pas de slogans, pas de violet.
- Netteté (consigne de Florent) : les pages sont rendues à 220 DPI, proche de la résolution des captures collées dans les documents. Ne pas redescendre. Un Word reconverti en PDF peut décaler le texte de quelques lignes : revérifier alors chaque masque.
- Le site ne doit pas être indexé (`noindex`, `robots.txt`).

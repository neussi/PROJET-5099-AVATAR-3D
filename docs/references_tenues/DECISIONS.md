# Décisions du groupe sur les tenues (15 décembre 2026)

Ce fichier tranche les propositions et les questions du [README](README.md) (sections 2 et 3).
En cas de différence avec le README ou une fiche, **ce fichier fait foi**.

## 1. Tenues à produire (ordre de priorité pour les phases 2 et 3)

Objectif : **le maximum de tenues documentées**, modélisées dans cet ordre.

| # | Identifiant (`OutfitStyleId`) | Tenue | Aire culturelle | Genre | Remarque |
|---|---|---|---|---|---|
| 1 | `traditional_boubou` | Grand boubou (gandoura) | Soudano-sahélienne | Homme | Remplace le kimono japonais |
| 2 | `traditional_pagne` | Kaba ngondo | Sawa, national | Femme | Remplace la robe générique ; **plus de bascule vers le sandja** |
| 3 | `traditional_sandja` (nouveau) | Sandja | Sawa | Homme | Remplace la tunique grecque antique |
| 4 | `traditional_toghu` (nouveau) | Toghu (atoghu) | Grassfields | Mixte | |
| 5 | `traditional_obom_ceremonie` (nouveau) | Obom cérémoniel | Fang-Beti | Mixte | |
| 6 | `traditional_ndop_moderne` (nouveau) | Ndop, imprimé moderne | Grassfields | Mixte | Version riche réservée au preset « chef » (section 3) |
| 7 | `traditional_pagne_mayafi` (nouveau) | Pagne + voile, Grand-Nord | Soudano-sahélienne | Femme | |
| 8 | `contemporary_wax` (nouveau) | Tenue urbaine en wax | National | Mixte | Motifs wax originaux uniquement |
| 9 | `traditional_bamoun` (nouveau) | Boubou bamoun (*tiè-yàa*) | Grassfields | Homme | Bordures rouges autorisées (section 4) |

Les identifiants `traditional_boubou` et `traditional_pagne` sont conservés : les 12 presets et les tests
existants continuent de fonctionner.

## 2. Décisions par tenue

- **Grand boubou** : nom affiché dans l'interface « **Grand boubou (gandoura)** ».
- **Sandja** : identifiant propre `traditional_sandja`. Le parseur envoie « pagne » + homme vers
  `traditional_sandja`, et « pagne » + femme vers `traditional_pagne` (kaba ngondo).
  Aspect par défaut : **pagne noir uni** (`#18191C`) jusqu'aux chevilles, **chemise blanche** (`#F6F7F9`)
  à manches longues **portée par-dessus** le haut du pagne. La couleur du pagne reste modifiable par le curseur.
  Les termes duala de la fiche (*sandja / sanja*, *shurti*, *wangisi*, *mboto*, *silipasi*, *Sanj'Ebolo*,
  *Sanja Batétè*) sont validés tels quels.
- **Obom** : robe cérémonielle (femme) ou tunique (homme) **en tissu avec empiècements d'obom** au col et
  aux manches. Pas de version entièrement en écorce ni de version « cache-sexe ».
  Pour le mariage coutumier Beti / Bulu / Ewondo : pagnes de l'aire Fang-Beti, ou **imprimés léopard /
  panthère** (motif à nombreuses taches). À prévoir comme texture en phase 2.
- **Tenue féminine du Grand-Nord** : le **lafaya** désigne le **grand voile drapé** (tête et corps, Kanouri,
  Kotoko, Extrême-Nord). Le *mayafi* reste le voile souple du quotidien.

## 3. Ndop, insignes et preset « chef »

- **Pour tous les avatars** : seulement un **imprimé moderne « style ndop »** (indigo et blanc, motifs
  géométriques neutres) et des **couvre-chefs populaires** (bonnet brodé simple Grassfields, bonnet
  cylindrique du Nord, foulard de tête, *mboto* simple).
- **Dans un preset explicite « chef / notable »** uniquement : ndop plus riche, plumes de touraco,
  chasse-mouches, turban de Lamido, attributs de chefferie Sawa.
- **Toujours exclus**, même dans le preset « chef » : les **coiffes-masques perlées** des sociétés secrètes
  (masque éléphant *Kuosi*) et tout motif initiatique du ndop rituel.

## 4. Tenue bamoun

Les bordures rouges et bandes noires des boubous du Nguon sont **autorisées librement** (décision du
groupe ; la fiche `tenue_bamoun.md` signalait que ce point n'était pas confirmé par une source).

## 5. Règles pour la phase 2 (textures)

- Tous les motifs sont **créés de zéro** : on s'inspire des photos, on ne les décalque pas. 17 des 20 images
  sont en CC BY-SA : une texture copiée d'après elles devrait aussi être publiée en CC BY-SA.
- Pas de copie de motifs commerciaux (Vlisco, CICAM).
- Les photos de personnes du dossier `images/` restent des **références internes**, pas des visuels de
  présentation.

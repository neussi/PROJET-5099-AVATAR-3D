# Références documentaires des tenues traditionnelles camerounaises (Phase 1)

Ce dossier rassemble la recherche documentaire et les références visuelles libres de droits nécessaires aux phases suivantes du projet **AVATAR 3D** (création de textures originales en phase 2, modélisation 3D et conversion `.mhclo` sous MakeClothes/MPFB en phase 3, intégration dans `core/schema.py` et `core/generator.py` en phase 4).

> **Les propositions et questions ci-dessous ont été tranchées par le groupe : voir [DECISIONS.md](DECISIONS.md), qui fait foi.**

L'inventaire suit le découpage en **quatre aires culturelles du Cameroun** utilisé dans les travaux universitaires camerounais (Atoukam Tchefenjem, Université de Ngaoundéré, 2022) : **Grassfields**, **Sawa**, **Soudano-sahélienne** et **Fang-Beti**, complété par une rubrique **nationale et contemporaine**.

---

## 1. Tableau récapitulatif des 10 tenues et ensembles documentés

| Tenue (fiche) | Aire culturelle | Région(s) | Genre | Occasions principales | Restrictions de port et respect | Priorité projet | Justification de la priorité |
|---|---|---|---|---|---|---|---|
| [Gandoura et grand boubou brodé](gandoura_grand_boubou.md) | Soudano-sahélienne | Adamaoua, Nord, Extrême-Nord | Homme | Quotidien, vendredi, fêtes religieuses (Tabaski, Aïd), mariages, cérémonies | Ouvert à tous en version courante ; éviter les attributs royaux de Lamido (grand turban couvrant la bouche, manteau d'apparat royal) sur un avatar ordinaire | **Haute** | Remplace directement le kimono japonais qui sert actuellement de `traditional_boubou` ; silhouette immédiatement reconnaissable dans tout le Cameroun |
| [Kaba ngondo](kaba_ngondo.md) | Sawa (diffusé au niveau national) | Littoral (Douala), Sud-Ouest, puis tout le pays | Femme | Ngondo, mariages, associations, église, deuils, quotidien | Aucune restriction sacrée ; privilégier la coupe ample jusqu'aux chevilles en contexte cérémoniel Sawa | **Haute** | Remplace la robe générique pour `traditional_pagne` côté féminin ; silhouette très inclusive (tous âges et morphologies) et réutilisable avec n'importe quel pagne wax |
| [Sandja (sanja)](sandja.md) | Sawa | Littoral (Douala), Sud-Ouest | Homme | Ngondo, mariages coutumiers, réunions de cantons, fêtes familiales | Port de base (pagne + chemise blanche) ouvert à tous ; éviter les attributs de chefferie (sceptre, chasse-mouches, *mboto* à plumes) et le nouage de notable (*Sanja Batétè*) sans contexte adapté | **Haute** | Corrige le second défaut critique actuel : remplace la tunique grecque antique qui sert aujourd'hui de pagne masculin |
| [Toghu (atoghu)](toghu.md) | Grassfields | Nord-Ouest (Bamenda), Ouest | Mixte | Cérémonies, mariages, dots, fêtes nationales, galas, diaspora | Jadis royal, aujourd'hui largement démocratisé comme emblème camerounais ; éviter d'y associer des plumes de touraco ou attributs de sociétés secrètes sur un personnage ordinaire | **Haute** | Tenue emblématique du Cameroun à l'international ; offre deux coupes très visuelles (tunique large homme, robe/kaba toghu femme) sur fond velours noir brodé |
| [Ndop](ndop.md) | Grassfields | Ouest, Nord-Ouest (filage/teinture historiques au Nord) | Mixte | Funérailles, cérémonies royales, Nguon, mariages, galas (copies modernes) | **Forte vigilance** : le ndop artisanal authentique et surtout le ndop rituel (cauris, plumes, écorces) restent réservés aux chefs (*Fô*) et notables ; en 3D, représenter uniquement des imprimés « style ndop » contemporains sans motifs initiatiques | **Haute** | Classé patrimoine national en 2020 et déjà mentionné dans les presets/mots-clés du parseur (`ndop`) ; texture géométrique indigo/blanc très identifiable si traitée en version contemporaine respectueuse |
| [Obom et tenues cérémonielles Fang-Beti](obom_fang_beti.md) | Fang-Beti (Ekang) | Centre, Sud, Est | Mixte | Cérémonies coutumières, festivals Ekang, mariages coutumiers, intronisations | Pas d'interdit de caste en version vêtement contemporain, mais éviter toute caricature de type « cache-sexe » : privilégier la robe ou tunique structurée à empiècements d'obom | **Haute (ou moyenne selon charge 3D)** | Assure la couverture de la 4e aire culturelle camerounaise (Centre, Sud, Est) avec une matière végétale unique (écorce battue) |
| [Tenues féminines soudano-sahéliennes](tenues_feminines_nord.md) | Soudano-sahélienne | Adamaoua, Nord, Extrême-Nord | Femme | Quotidien (pagne + *mayafi*), mariages et fêtes religieuses (bazin brodé, *lafaya*) | Aucune interdiction de caste ; respecter les codes de pudeur (longueur chevilles, épaules et bras couverts, voile *mayafi* souple) | **Moyenne** | Très utile pour représenter avec justesse les femmes du Grand-Nord (Foulbé, Mbororo, Kanouri, Kotoko) ; le drapé souple du voile *mayafi* / *lafaya* demande un soin particulier en rigging 3D |
| [Pagne wax, pagnes commémoratifs et tenues mixtes](pagne_wax_national.md) | National et contemporain | Toutes les régions (10 régions) | Mixte | Quotidien, bureau, église, associations, 8 mars, 20 mai, mariages | Aucune restriction coutumière ; en phase 2, créer des motifs wax originaux (ne pas copier un motif commercial protégé Vlisco ou CICAM) | **Moyenne** | Complète les tenues contemporaines existantes avec des vêtements urbains très courants (deux pièces wax femme, chemise col officier à empiècements ndop/toghu homme) |
| [Tenue cérémonielle et royale bamoun](tenue_bamoun.md) | Grassfields | Ouest (département du Noun, Foumban) | Mixte | Festival du Nguon (UNESCO 2023), cérémonies du palais, fêtes religieuses | Attributs royaux du Sultan (*Mfon*), prêtres (*Fonangouon*) et insignes de cour réservés ; règles exactes des bordures rouges sur le boubou *tiè-yàa* à vérifier | **Basse** | Coupe très proche du grand boubou en ndop (déjà couverte par les fiches `ndop.md` et `gandoura_grand_boubou.md`) ; peut être déclinée en variante texture ultérieure après validation des codes bamoun |
| [Coiffes et bonnets des notables Grassfields](coiffes_grassfields.md) | Grassfields | Ouest, Nord-Ouest | Principalement homme (quelques variantes femmes) | Quotidien (bonnet simple), funérailles et danses (coiffes à plumes), rites (masques) | **Restrictions strictes** : bonnets crochetés simples ouverts à tous ; plumes de touraco réservées aux dignitaires ; coiffes-masques perlées strictement réservées aux sociétés secrètes (à exclure des avatars ordinaires) | **Basse (accessoire)** | Accessoire complémentaire (un seul bonnet crocheté/brodé non rituel suffira en phase 3 pour accompagner le toghu et le ndop) |

---

## 2. Proposition de correspondance avec le projet AVATAR 3D

Aujourd'hui, `core/schema.py` définit 5 styles de tenues (`contemporary_casual`, `contemporary_urban`, `contemporary_sport`, `traditional_boubou`, `traditional_pagne`), et `core/generator.py` associe les deux styles traditionnels à des assets MakeHuman inadaptés (un kimono japonais et une tunique grecque antique).

Pour corriger ce défaut d'authenticité tout en gardant un volume réaliste de modélisation 3D en phase 3, nous proposons **6 tenues prioritaires** (ou un socle minimum de **4 tenues** si le calendrier est serré), couvrant **hommes et femmes** ainsi que les **4 aires culturelles du Cameroun**.

### 2.1 Remplacement des 2 identifiants traditionnels existants (compatibilité assurée)

| Identifiant actuel dans `core/schema.py` | Asset actuel (défaut) | Remplacement proposé | Aire culturelle | Coupe 3D cible (phase 3) | Texture cible (phase 2) |
|---|---|---|---|---|---|
| `traditional_boubou` | Kimono japonais | **Gandoura / Grand boubou brodé** (voir [gandoura_grand_boubou.md](gandoura_grand_boubou.md)) | Soudano-sahélienne | Grand boubou ample longueur mollet/cheville à larges ouvertures latérales + pantalon droit/fuselé dessous (version homme, adaptable en grand boubou féminin en bazin sans pantalon) | Bazin damassé brillant (`primary_color_hex`) + plastron brodé autour du col V (`secondary_color_hex`, par défaut or `#D9A441`) |
| `traditional_pagne` | Tunique grecque antique (homme) / robe générique (femme) | **Kaba ngondo** (voir [kaba_ngondo.md](kaba_ngondo.md)) ; un « pagne » masculin est dirigé vers le nouvel identifiant `traditional_sandja` (voir ci-dessous et [DECISIONS.md](DECISIONS.md)) | Sawa et National | Robe longue très ample jusqu'aux chevilles, empiècement de poitrine, fronces denses, col carré ou rond, manches courtes ou coude | Motif wax géométrique original raccordable (teintable selon `primary_color_hex` et `secondary_color_hex`) |

> Note d'intégration pour la phase 4 : conserver les identifiants `traditional_boubou` et `traditional_pagne` dans `OutfitStyleId` évite de casser les 12 presets JSON existants (`presets/*.json`) et les tests unitaires actuels, tout en remplaçant leurs maillages 3D par d'authentiques tenues camerounaises.

### 2.2 Nouvelles tenues prioritaires à ajouter (en `snake_case`)

| Nouvel identifiant proposé | Tenue documentée | Aire culturelle | Genre | Coupe 3D cible (phase 3) | Texture cible (phase 2) |
|---|---|---|---|---|---|
| `traditional_sandja` | [Sandja (sanja)](sandja.md) | Sawa (Littoral, Sud-Ouest) | Homme | Pagne cylindrique droit noué à la taille (longueur chevilles, pan rabattu) + chemise droite à manches longues portée par-dessus la taille | Pagne noir mat par défaut (`#18191C`) ou jacquard/wax teintable + chemise blanche (`#F6F7F9`) |
| `traditional_toghu` | [Toghu (atoghu)](toghu.md) | Grassfields (Nord-Ouest, Ouest) | Mixte | Homme : large tunique ample longueur genou/mi-mollet + pantalon droit ; Femme : robe kaba toghu ample longueur mi-mollet/cheville à manches trois-quarts | Velours noir (`#141518`) + broderies géométriques multicolores (bandes aux bordures + losanges/étoiles en `#E5A924`, `#C82822`, `#DF5A1E`, `#F2EFE8`) |
| `traditional_ndop_moderne` | [Ndop (version moderne non rituelle)](ndop.md) | Grassfields (Ouest) | Mixte | Homme : demi-boubou droit ample à manches courtes/mi-longues + pantalon droit sombre ; Femme : robe droite ou ensemble deux pièces (haut + jupe longue) | Motif original « style ndop » inspiré de la teinture à réserve (fond indigo `#1B355C`, motifs géométriques blancs `#EFECE4` sans attributs initiatiques) |
| `traditional_obom_ceremonie` | [Obom cérémoniel Fang-Beti](obom_fang_beti.md) | Fang-Beti (Centre, Sud, Est) | Mixte | Femme : robe cérémonielle mi-mollet/cheville à encolure carrée et manches courtes/cloches ; Homme : tunique courte droite à col en V + pantalon droit sombre | Texture fibreuse organique d'écorce battue ocre doré (`#C8A25B`) à brun roux (`#7E472A`) + bordure décorative de cauris/perles |

### 2.3 Option socle réduit (4 tenues) et extensions (phase ultérieure)

- **Si la phase 3 doit se limiter à 4 tenues** : prioriser `traditional_boubou` (Gandoura, Soudano-sahélienne, homme), `traditional_pagne` (Kaba ngondo, Sawa/National, femme), `traditional_sandja` (Sandja, Sawa, homme) et `traditional_toghu` (Toghu, Grassfields, mixte). On obtient déjà 3 aires culturelles, hommes et femmes, et le remplacement complet du kimono et de la tunique grecque.
- **Extensions recommandées ensuite (priorité moyenne)** :
  - `traditional_pagne_mayafi` : tenue féminine soudano-sahélienne (pagne long + haut fluide + voile *mayafi*), afin que les femmes du Grand-Nord disposent d'une silhouette dédiée en plus du kaba.
  - `contemporary_wax` : tenue urbaine contemporaine en pagne wax (deux pièces féminin ou chemise masculine en wax/mixte).
  - **Accessoires de tête non rituels** (si gérés en accessoires séparés) : bonnet cylindrique brodé du Grand-Nord (`hula`/chéchia), bonnet crocheté/brodé simple des Grassfields, bonnet noir *mboto* simple (sans plumes de chef), foulard de tête assorti au kaba.

---

## 3. Questions à faire valider par le groupe (regard local, cahier des charges §3.3 et §4.2)

Avant de dessiner les textures (phase 2) et de modéliser les maillages (phase 3), les points suivants doivent être tranchés collectivement par les membres camerounais du groupe :

1. **Ndop et respect des interdits coutumiers** :
   - Confirmez-vous qu'il faut **exclure totalement** les attributs rituels du ndop authentique (cauris rituels, plumes, écorces, motifs de sociétés secrètes) et ne proposer dans l'outil qu'un **imprimé moderne « style ndop »** (analogue aux tissus contemporains portés en ville) ?
   - Quels motifs géométriques précis (losanges, cercles, lignes brisées, spirales) sont considérés comme neutres et acceptables pour une texture originale générique ?
2. **Coiffes et insignes de chefferie** :
   - Validez-vous de **ne jamais associer automatiquement** à un avatar standard : les plumes rouges de touraco, les masques-coiffes perlés (éléphant *Kuosi*), le turban de Lamido couvrant la bouche, ou le chasse-mouches royal ?
   - Faut-il inclure uniquement des couvre-chefs populaires non rituels (bonnet brodé simple Grassfields, bonnet cylindrique du Grand-Nord, foulard de tête) ?
3. **Sandja (Sawa)** :
   - Pour le modèle par défaut de `traditional_sandja`, préférez-vous le **pagne noir uni** avec chemise blanche (tenue classique de dignité) ou un **pagne coloré/wax** modifiable par le curseur de couleur ?
   - Préférez-vous la chemise portée **par-dessus le haut du pagne** (comme sur `images/ekang_et_sawa_ceremonie.jpg`) ou rentrée dans le pagne avec nœud apparent ?
   - Pouvez-vous vérifier l'orthographe et l'usage en langue duala des termes relevés dans la presse culturelle (*sandja / sanja*, *shurti*, *wangisi*, *mboto*, *silipasi*, *Sanj'Ebolo*, *Sanja Batétè*) ?
4. **Grand-Nord (aire soudano-sahélienne)** :
   - Dans l'interface en français du projet, faut-il nommer le vêtement masculin « Grand boubou / Gandoura brodé » (les deux mots étant souvent employés comme synonymes au Cameroun) ?
   - Concernant les femmes du Grand-Nord, le *lafaya* désigne-t-il prioritairement pour vous le grand voile drapé porté dans l'Extrême-Nord (Kanouri, Kotoko) ou la dentelle brodée ? Entre `traditional_obom_ceremonie` (aire Fang-Beti) et `traditional_pagne_mayafi` (femme du Grand-Nord), lequel jugez-vous prioritaire si l'on s'arrête à 5 ou 6 tenues ?
5. **Aire Fang-Beti (obom)** :
   - La représentation de l'obom sous forme de **robe structurée ou tunique cérémonielle** (entièrement en écorce battue ou en empiècements sur coton/pagne) vous semble-t-elle fidèle et respectueuse de la culture Ekang contemporaine ?
   - Quels détails vestimentaires caractérisent aujourd'hui un mariage coutumier Beti / Bulu / Ewondo (couleurs, pagnes, accessoires) ?
6. **Tenue bamoun (*tiè-yàa*)** :
   - Les bordures rouge vif et bandes noires observées sur les boubous en *tiè-yàa* lors du Nguon (`images/bamoun_sultan_shomelueu.jpg`) sont-elles réservées aux dignitaires du palais ou librement utilisables ?

---

## 4. Inventaire des images libres téléchargées (`images/`)

Toutes les images stockées dans `docs/references_tenues/images/` proviennent de Wikimedia Commons, sont sous licence libre (**Domaine public**, **CC0**, **CC BY 2.0** ou **CC BY-SA 4.0**), respectent la limite de **20 fichiers maximum**, pèsent chacune **moins de 300 Ko** et mesurent au maximum **960 px** de large. Les crédits complets et liens figurent dans chaque fiche correspondante.

| # | Fichier local | Tenue associée | Auteur | Licence |
|---|---|---|---|---|
| 1 | `images/ndop_batie_tissu.jpg` | Ndop | Ji-Elle | CC BY-SA 4.0 |
| 2 | `images/ndop_batie_detail.jpg` | Ndop | Ji-Elle | CC BY-SA 4.0 |
| 3 | `images/ndop_boubou.jpg` | Ndop | serieminou | CC BY-SA 4.0 |
| 4 | `images/toghu_regalia_homme.jpg` | Toghu / Coiffes / Mixte | OlgaEmma | CC BY-SA 4.0 |
| 5 | `images/toghu_atoghu_femme.jpg` | Toghu | Dohsen Margaret | CC BY-SA 4.0 |
| 6 | `images/coiffe_bamileke_bonnet.jpg` | Coiffes Grassfields | Ann Porteus | CC BY 2.0 |
| 7 | `images/coiffe_bamileke_masque_perles.jpg` | Coiffes Grassfields | Daderot | Public domain |
| 8 | `images/bamoun_sultan_shomelueu.jpg` | Tenue bamoun | Simbanematick | CC BY-SA 4.0 |
| 9 | `images/bamoun_sultan_nguon.jpg` | Tenue bamoun | Simbanematick | CC BY-SA 4.0 |
| 10 | `images/kaba_ngondo_groupe.jpg` | Kaba ngondo / Wax | Hikoadjom | CC BY-SA 4.0 |
| 11 | `images/kaba_ngondo_femme.jpg` | Kaba ngondo | Mbiele Happi | CC BY-SA 4.0 |
| 12 | `images/sandja_ngondo_prince.jpg` | Sandja | BACHELOR45 | CC BY-SA 4.0 |
| 13 | `images/sandja_roi_douala.jpg` | Sandja | Mbiele Happi | CC BY-SA 4.0 |
| 14 | `images/gandoura_lamido_maroua.jpg` | Gandoura / Grand boubou | Marouaseywo'ota | CC0 |
| 15 | `images/gandoura_lamido_archive.jpg` | Gandoura / Grand boubou | Frédéric Gadmer | CC BY-SA 4.0 |
| 16 | `images/bazin_tissu.jpg` | Gandoura / Femmes Nord | Jeemala | CC0 |
| 17 | `images/femme_nord_mbororo_1997.jpg` | Tenues féminines Nord | Angeline A. van Achterberg | CC BY-SA 4.0 |
| 18 | `images/obom_tenue_cameroun.jpg` | Obom Fang-Beti | Simbanematick | CC BY-SA 4.0 |
| 19 | `images/ekang_et_sawa_ceremonie.jpg` | Obom Fang-Beti / Sandja | Patrick Yakeu | CC BY-SA 4.0 |
| 20 | `images/pagne_wax_kaba.jpg` | Pagne wax / 8 mars / Kaba | Photokadaffi | CC BY-SA 4.0 |

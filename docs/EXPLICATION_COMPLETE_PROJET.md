# Guide Complet de Maitrise du Projet AVATAR 3D (Studio Mboa Motion)

Ce document explique tout le projet de A a Z, doucement et sans jargon inutile, pour te permettre de comprendre chaque fichier, chaque morceau de code important, le workflow global, ce qui a ete fait, ce qui n'a pas encore ete fait, et de repondre avec assurance a toutes les questions d'un jury ou d'un professeur.

---

## 1. L'idee centrale du projet en une phrase

Permettre a un studio d'animation africain (**Studio Mboa Motion**) de fabriquer en quelques secondes (ou minutes) un **personnage 3D complet, habille et pret a etre anime**, soit en **ecrivant une phrase en francais**, soit en **reglant des curseurs** dans Blender ou sur une interface Web, **100% en local sans internet**.

---

## 2. Le Workflow Global Pas a Pas (de la phrase au personnage 3D)

Voici le chemin exact que suit une demande, que tu passes par **Blender**, par le **Site Web**, ou par la **ligne de commande** :

```text
[1. Entree utilisateur]
   Phrase en francais ("Un lamido en toghu bleu") OU choix d'un Preset OU curseurs
        |
        v
[2. Analyse semantique : core/nlp_parser.py]
   parse_description() lit les mots, evite les pieges ("visage rond", "grand boubou")
   et produit une fiche structuree : AvatarConfig (core/schema.py)
        |
        v
[3. Generation 3D dans Blender : core/generator.py -> build_avatar()]
   - Mode Principal (MPFB2 actif) : cree un vrai corps humain selon l'age (0-95 ans),
     le genre, le poids, les muscles ; pose le squelette Mixamo (52 os) ;
     habille avec yeux, sourcils, coiffure, tenue et chaussures sans trous ;
     ajoute 2 animations 4D (Respiration_Studio et Marche_4D).
   - Mode de Secours (sans MPFB2) : ouvre assets/base/base_humanoid.blend
     et deforme les Shape Keys + active la coiffure et la tenue correspondantes.
        |
        v
[4. Apercu & Export : core/exporter.py -> export_avatar()]
   Selectionne automatiquement uniquement les objets visibles du personnage
   et exporte en .glb (Web / Blender), .fbx (Mixamo / Unity / Unreal) ou .obj.
```

---

## 3. A quoi sert chaque dossier et chaque fichier ?

### 3.1 Le coeur Python (`core/`)
C'est le cerveau du projet. Il est partage par l'add-on Blender, le site Web et la ligne de commande.

| Fichier | Role exact | Fonctions / Classes cles a connaitre |
| :--- | :--- | :--- |
| `core/schema.py` | Definit la "fiche d'identite" officielle d'un avatar et verifie que toutes les valeurs sont valides (ex: age entre 0 et 95 ans, couleur `#RRGGBB` valide). | `AvatarConfig`, `SkinConfig`, `MorphologyConfig`, `FacialTraitsConfig`, `HairConfig`, `OutfitConfig`, `ExportConfig` |
| `core/nlp_parser.py` | Lit une phrase en francais et la convertit en `AvatarConfig` en moins de 50 ms, 100% hors-ligne. | `parse_description()`, `_normalize()`, `_extract_age()`, `_extract_gender()`, `_extract_skin()`, `_extract_hair()`, `_extract_morphology()`, `_extract_outfit()` |
| `core/generator.py` | Construit le personnage 3D dans Blender (mode dynamique MPFB2 ou mode de secours Base Mesh). | `build_avatar()`, `_build_dynamic_mpfb_avatar()`, `_mpfb_age_value()`, `_build_macro_details()`, `_add_4d_animations()`, `apply_morphology()`, `apply_skin_shader()` |
| `core/skin.py` | Calculs de couleur de peau continue (melanine + sous-ton + rugosite) compatibles Blender et glTF. | Fonctions de conversion melanine vers RGBA lineaire |
| `core/rigging.py` | Liste les os standard Mixamo et transfere les poids du corps vers les vetements pour qu'ils bougent avec le corps. | `transfer_weights_to_outfit()` |
| `core/exporter.py` | Selectionne automatiquement les objets visibles de l'avatar et exporte vers `.glb`, `.fbx` ou `.obj` avec des noms de fichiers surs. | `select_avatar_objects()`, `export_avatar()`, `build_export_path()`, `safe_file_stem()` |
| `core/presets_manager.py` | Liste, charge, sauvegarde les presets JSON, cree des variantes et fusionne les curseurs de Blender sans perdre les champs caches. | `list_presets()`, `load_preset()`, `save_preset()`, `create_variant()`, `config_from_ui()`, `apply_ui_overrides()` |
| `core/cli.py` | Interface en ligne de commande pour tester rapidement ou fabriquer le `.zip` de l'add-on Blender. | `list-presets`, `parse`, `variant`, `package-addon` |

### 3.2 L'extension Blender (`blender_addon/`)
C'est l'interface graphique directement integree dans Blender 4.2 (barre laterale `N` > onglet **Mboa Avatar**).

| Fichier | Role exact |
| :--- | :--- |
| `blender_addon/__init__.py` | Declare l'add-on a Blender (`bl_info`) et enregistre toutes les classes au demarrage. |
| `blender_addon/properties.py` | Definit tous les champs et curseurs du panneau (`description_text`, `age`, `melanin`, `height_scale`, etc.) avec la fonction `update=_realtime_preview_update` qui met a jour la vue 3D en temps reel quand on glisse un curseur. |
| `blender_addon/operators.py` | Contient les actions des boutons : `1. Analyser la description` (`MBOA_OT_AnalyzeText`), `2. Generer l'avatar 3D` (`MBOA_OT_GenerateAvatar`), `Generer en 1 clic` (`MBOA_OT_GenerateFromText`), Charger/Sauvegarder preset, Creer variante, Exporter. |
| `blender_addon/panels.py` | Dessine l'interface visuelle dans le panneau `N` de Blender. |

Quand on lance `python3 -m core.cli package-addon`, le systeme fabrique `dist/mboa_avatar_3d_addon.zip` en y embarquant une copie isolee de `core/` et des 12 `presets/` pour que l'add-on fonctionne sur n'importe quel PC sans dependre du dossier source.

### 3.3 L'application Web 3D/4D locale (`web_app/`)
C'est le Studio de previsualisation 3D/4D pour les realisateurs et les commerciaux, 100% hors-ligne.

| Fichier | Role exact |
| :--- | :--- |
| `web_app/server.py` | Serveur HTTP local (`http://127.0.0.1:8088`). Expose `/api/parse`, `/api/presets`, `/api/preset`, `/api/jobs` (qui lance Blender en arriere-plan et suit la progression en %), `/api/job`, `/exports/` et `/vendor/`. Detecte Blender sous Linux et Windows. |
| `web_app/index.html` | Interface sombre verre depoli en 3 etapes (`1. Decrire` avec spinner d'analyse pas a pas -> `2. Ajuster` -> `3. Exporter`), avec selecteur d'environnements 360 (`Scene Blanche` par defaut, `Studio Sombre`, `Cyber Studio`, `Coucher Soleil`), controles 4D (`Respiration`, `Marche 4D`) et telechargement direct `.GLB` / `.FBX`. |
| `web_app/vendor/model-viewer.min.js` | Copie locale (914 Ko) du lecteur 3D navigateur pour fonctionner sans internet. |

### 3.4 Les scripts utilitaires, scenes et textures (`scripts/`, `presets/`, `docs/`)
- `presets/` : 12 fichiers JSON officiels couvrant hommes, femmes, ados, seniors, sportifs, artistes, tenues traditionnelles et contemporaines.
- `scripts/build_base_assets.py` : fabrique `assets/base/base_humanoid.blend` (corps de base, yeux, sourcils, chaussures, coiffures, tenues, armature Mixamo).
- `scripts/build_demo_scene.py` et `scripts/build_pilot_scene.py` : fabriquent les scenes `.blend` de demonstration animees (compatibles Eevee 4.x et 5.x + Cycles).
- `scripts/textures_builder.py` : genere de maniere deterministe des textures originales de tissus camerounais (`bazin_damasse`, `toghu_velours_noir`, `toghu_bordure`, `wax_kaba_01`, `sandja_pagne_noir`, `obom_ecorce`, `ndop_moderne`, `tie_yaa_bamoun`, etc.).
- `scripts/mesh_builder.py`, `scripts/outfits_builder.py`, `scripts/assets_builder.py` : anciens scripts de prototypage de maillage procedural conserves dans le depot (remplaces par le pipeline MPFB2/Base Mesh).
- `docs/references_tenues/` : fiches documentaires de recherche sur les tenues traditionnelles camerounaises (`toghu.md`, `kaba_ngondo.md`, `ndop.md`, `sandja.md`, `gandoura_grand_boubou.md`, `obom_fang_beti.md`, etc.).
- `docs/rapport_avatar3d.tex` / `.pdf` et `docs/presentation_avatar3d.tex` / `.pdf` : rapport et diaporama LaTeX ENSPY en Times New Roman.

### 3.5 Les tests automatises (`tests/` et `.github/workflows/ci.yml`)
10 fichiers de tests (`test_schema.py`, `test_nlp_parser.py`, `test_generator.py`, `test_exporter.py`, `test_presets_and_cli.py`, `test_cli.py`, `test_skin.py`, `test_textures_builder.py`, `test_web_server.py`, `test_clothes_assets.py`) totalisant **165 tests qui passent** (1 ignore si Blender GUI/assets absents en environnement CI), plus un workflow GitHub Actions (`ruff check` + `pytest -v`).

---

## 4. Explication pas a pas des parties cles du code

### 4.1 Comment `core/nlp_parser.py` comprend le francais sans erreur ?
1. **`_normalize(text)`** : passe tout en minuscules et retire les accents (`é` -> `e`, `à` -> `a`) pour que `bebe` et `bébé` donnent le meme resultat.
2. **Protection contre les pieges (`FACE_PART_PHRASE` et `NON_HEIGHT_GRAND`)** :
   - Le mot `"visage"` contient `"age"`, et `"visage rond"` ne veut pas dire que le corps est gros ! Avant d'analyser la corpulence, le code supprime temporairement les groupes `visage <mot>`, `levres <mot>`, `nez <mot>`.
   - De meme, `"grand-mere"` et `"grand boubou"` sont retires avant de chercher si la personne est grande (`height_scale = 1.07`), pour qu'une grand-mere ou un boubou ne deviennent pas geants.
3. **Ages complets (`_extract_age`)** :
   - Chiffres : `2 ans`, `15 ans`, `78 ans`, ou `X mois` (renvoie `1` an).
   - Mots-cles : `bebe/nourrisson` -> `1`, `bambin` -> `3`, `enfant/ecolier` -> `12`, `ado/lyceen` -> `16`, `etudiant/jeune` -> `22`, `maman/papa/tante/oncle` -> `42`, `notable/senior/vieux` -> `66`, `grand-mere/mamie/grand-pere/papi/lamido/fon/mbombog` -> `74`, `octogenaire` -> `82`.
4. **Couleurs sans confusion peau/vetement** :
   - Si tu ecris `"peau noire en chemise rouge"`, le parseur ignore `"noire"` apres `"peau"` pour ne pas colorier la chemise en noir, et recupere bien `#B83227` (rouge) pour la tenue.
5. **Tenue traditionnelle selon le genre** :
   - `"un homme en tenue traditionnelle"` -> `TRADITIONAL_BOUBOU`.
   - `"une femme en tenue traditionnelle"` -> `TRADITIONAL_PAGNE`.

### 4.2 Comment `core/generator.py` fabrique le personnage 3D et 4D ?
1. **Courbe d'age realiste (`_mpfb_age_value(age)`)** :
   - Convertit l'age `0..95` ans en curseur anatomique MakeHuman `0.0..1.0` (`0.0` = bebe, `0.28` = ado 15 ans, `0.50` = adulte, `0.90-1.0` = senior 75-90 ans) et baisse la fermete (`firmness`) a partir de 50 ans pour marquer naturellement les traits.
2. **Origine par defaut (`_build_macro_details`)** :
   - Garde les proportions faciales africaines majoritaires par defaut (`african: 0.78-0.85`) meme pour les carnations claires/metissees, et ne bascule vers `caucasian` ou `asian` que si le texte le demande explicitement.
3. **Peau compatible Blender ET Web (`_melanin_to_rgba`)** :
   - Les exportateurs `.glb` ignorent les noeuds de shader complexes. Le code calcule donc directement une couleur RGB lineaire depuis `melanin` et `undertone` et l'injecte dans `Principled BSDF -> Base Color`.
4. **Animations 4D (`_add_4d_animations`)** :
   - Cree deux pistes d'animation NLA sur `Mboa_Armature_Mixamo` : `Respiration_Studio` (bras naturellement relaches a -22/+22 degres, respiration douce) et `Marche_4D` (mouvement jambes, genoux, bras et buste).
5. **Teinture des vetements (`_apply_outfit_color`)** :
   - Insere un noeud `ShaderNodeMix` en mode `COLOR` entre la texture d'origine du vetement et le shader pour changer la couleur (ex: robe rouge) tout en gardant les plis et ombres du tissu.

### 4.3 Comment l'add-on Blender fonctionne en 3 temps (`blender_addon/`) ?
- `MBOA_OT_AnalyzeText` (`1. Analyser la description`) appelle `parse_description`, remplit les curseurs et met a jour `analysis_summary` sans bloquer la scene.
- Les curseurs dans `properties.py` appellent `_realtime_preview_update` des qu'on les bouge pour modifier la peau et la morphologie en direct si `Mboa_Base_Body` est deja present.
- `MBOA_OT_GenerateAvatar` (`2. Generer l'avatar 3D`) lit tous les curseurs actuels via `config_from_ui(props)` et appelle `build_avatar(cfg)`.
- `MBOA_OT_ExportAvatar` enregistre dans `//exports/` en appelant `export_avatar()`, qui selectionne automatiquement uniquement les objets visibles du personnage.

---

## 5. Bilan honnete : Ce qui a ete fait vs Ce qui n'a pas ete fait

### Ce qui EST fait et verifie
- Chaine complete integree a Blender 4.2 (`blender_addon/`) avec workflow Analyser -> Ajuster -> Generer, curseurs temps reel, presets et export.
- Moteur dynamique MPFB2 couvrant tous les ages (0 a 95 ans), les 2 genres + neutre, carnation continue, 8 styles de coiffures, squelette Mixamo (52 os) et 2 animations 4D (`Respiration_Studio`, `Marche_4D`).
- Mode de secours Base Mesh + Shape Keys quand MPFB2 n'est pas installe.
- Analyseur semantique francais 100% local (< 50 ms) gerant synonymes familiaux et appellations camerounaises (`lamido`, `toghu`, `ndop`, `kaba`, `sandja`, `gandoura`).
- 12 presets officiels JSON + sauvegarde/variantes completes sans perte de champs.
- Generateur de textures originales de tissus camerounais (`scripts/textures_builder.py`) + fiches documentaires (`docs/references_tenues/`).
- Studio Web 3D/4D 100% hors-ligne (`web_app/`, `model-viewer.min.js` local) avec progression %, spinner d'analyse, 4 environnements 360 (`Scene Blanche` par defaut) et telechargement direct `.glb` / `.fbx`.
- Exports valides en `.glb`, `.fbx` et `.obj`.
- 165 tests automatises qui passent + CI GitHub + rapport LaTeX (17 pages) et presentation Beamer (20 slides) en Times New Roman.

### Ce qui N'EST PAS encore fait (limites assumees et perspectives)
1. **Modelisation 3D sur mesure des tenues traditionnelles camerounaises** : les motifs et couleurs camerounaises existent deja en textures (`scripts/textures_builder.py`), mais les formes 3D actuelles utilisent encore des coupes CC0 MakeHuman adaptees (kimono/tunique/robe). La prochaine etape est de sculpter de vrais `.mhclo` (`toghu`, `kaba ngondo`, `sandja`, `gandoura`) avec MakeClothes.
2. **Animations faciales / Synchronisation labiale (lipsync)** : hors perimetre du cahier des charges initial (§2.3), prevu en perspective pour faire parler les personnages.
3. **Simulation physique complexe de tissus/cheveux** : hors perimetre initial.
4. **Animations 4D en mode de secours (sans MPFB2)** : le mode de secours gere la morphologie et l'export avec armature, mais les 2 pistes 4D automatiques sont generees dans le mode principal MPFB2.
5. **Generation de foule automatique en un clic** : aujourd'hui on cree un personnage ou une variante a la fois (perspective d'evolution).

---

## 6. Questions probables du Jury / Professeur et Reponses Pretes

**Q1 : Pourquoi utiliser MakeHuman/MPFB2 au lieu de tout modeliser de zero ?**
> Recoder un moteur anatomique humain complet de 0 a 95 ans en 6 semaines n'est ni realiste ni demande par le cahier des charges (qui parle de partir d'une base commune). MPFB2 joue le role d'un moteur anatomique libre, exactement comme un moteur de jeu. Notre valeur ajoutee est toute la couche metier africaine par-dessus : analyse du francais et des appellations camerounaises, carnation continue, proportions africaines par defaut, coiffures, 12 presets, textures camerounaises originales et chaine d'export Mixamo automatisee.

**Q2 : Pourquoi ne pas avoir utilise un LLM (ChatGPT, Ollama) pour l'analyse de texte ?**
> Le cahier des charges exige un outil 100% local, rapide (< 15 min, ici < 50 ms pour l'analyse) et utilisable directement dans Blender sans carte graphique lourde ni serveur tiers. Un analyseur deterministe par regles et dictionnaires est instantane, explicable, testable unitairement (nous avons des tests precis sur les pieges lexicaux) et fiable hors-ligne.

**Q3 : Pourquoi vos avatars web utilisent-ils `.glb` alors que le studio veut du `.fbx` pour Mixamo ?**
> L'application genere les deux fichiers en meme temps : le `.glb` sert a l'affichage 3D/4D instantane dans le navigateur et s'importe aussi directement dans Blender avec les materiaux et animations ; le `.fbx` est fourni simultanement pour Mixamo, Unity, Unreal ou Blender.

**Q4 : Pourquoi voit-on des boules grises quand on importe le `.glb` dans Blender ?**
> Ce ne sont pas des defauts du maillage : ce sont simplement les aides visuelles des 52 os du squelette Mixamo affichees par defaut par Blender. Il suffit d'appuyer sur `Alt + Shift + Z` (ou desactiver Overlays) pour les masquer, et sur `Espace` pour jouer l'animation.

**Q5 : Comment garantissez-vous que la page Web est vraiment 100% locale sans internet ?**
> Nous avons telecharge `model-viewer.min.js` localement dans `web_app/vendor/` et notre serveur Python (`web_app/server.py`) le sert sur `/vendor/model-viewer.min.js`. Aucune requete n'est envoyee vers Google ou un serveur externe, ce qui est verifie par un test automatique dans `tests/test_web_server.py`.

**Q6 : Pourquoi certaines tenues traditionnelles ressemblent-elles a une tunique ou une robe simple ?**
> Nous assumons cette limite de facon transparente : pour garantir zero trou et zero clipping sur tous les ages (de 2 ans a 80 ans), nous utilisons les coupes 3D CC0 eprouvees de MakeHuman comme base geometrique, combinees a nos textures camerounaises originales (`scripts/textures_builder.py`). La modelisation de coupes `.mhclo` sur mesure (`toghu`, `kaba ngondo`, `sandja`) avec MakeClothes est la suite directe du projet.

**Q7 : Comment prouvez-vous la fiabilite du code ?**
> Par notre suite de **165 tests automatises** (`pytest -v`) couvrant le schema, l'analyseur, le generateur, les textures, l'exportateur, le CLI et le serveur Web, ainsi que par l'integration continue GitHub Actions (`.github/workflows/ci.yml`) qui lance `ruff` et `pytest` a chaque modification.

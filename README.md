# AVATAR 3D - Studio Mboa Motion

Outil de generation d'avatars 3D humanoides stylises a partir de descriptions physiques et de parametres morphologiques, concu pour s'integrer directement dans le pipeline Blender 4.x de Studio Mboa Motion.

Projet realise dans le cadre de l'UE **ANI IA 5099 - Projets d'IA et d'Art Technologique Tutore** (ENSPY, Departement de Genie Informatique, Filiere Arts Numeriques, Option Arts et Intelligence Artificielle).

- **Encadrant academique** : Dr. TCHAGNA KOUANOU AURELLE
- **Maitre d'ouvrage** : Studio Mboa Motion (Yaounde)
- **Annee academique** : 2026-2027

---

## Equipe projet (Groupe 1)

| N° | Nom et Prenoms | Matricule | Role principal |
| :--- | :--- | :--- | :--- |
| 1 | **NEUSSI NJIETCHEU PATRICE EUGENE** | `24P820` | Architecture logicielle, moteur Python et integration NLP locale |
| 2 | **TAMBA MBE YOHAN MIGUEL** | `22P005` | Modelisation Base Mesh, topologie quads et Shape Keys |
| 3 | **ESSOUCK IRIS CLARA** | `22P031` | Rigging standard Mixamo, transfert de poids et tests d'export |
| 4 | **KENNE TAKOUDJOU FRANCK MANUEL** | `24P817` | Direction artistique, carnation continue, coiffures et presets |
| 5 | **GOUFAN A ETONG ARMEL KEVIN** | `22P015` | Add-on Blender 4.x (UI N-Panel) et outils d'organisation |
| 6 | **NDOMKEU NZONLIE CHARLES BENZOLIES** | `21P553` | Bibliotheque de vetements, textures PBR et documentation |

---

## Objectifs du projet

1. **Rapidite** : passer de plusieurs semaines de modelisation manuelle a moins de 15 minutes pour obtenir un personnage pret pour l'animation.
2. **Diversite et authenticite** : representer sans stereotype la variete des morphologies, carnations (palette continue), coiffures (afro naturel, tresses, locks, crane rase, cheveux courts ou longs), traits du visage et ages africains.
3. **Double mode de creation** : generation directe depuis une description textuelle en francais et ajustement fin par curseurs en temps reel.
4. **Compatibilite pipeline** : maillage majoritairement en quads, squelette standard compatible Mixamo, rendu temps reel sous Eevee et rendu final sous Cycles, export en **FBX**, **OBJ** et **glTF**.
5. **Autonomie et souverainete** : interface utilisable sans savoir programmer, execution entierement locale sans envoi de donnees vers un service tiers, outils et formats ouverts.

---

## Architecture du depot

```text
AVATAR-3D/
├── assets/
│   ├── base/                  # Base mesh (.blend) en quads, UV et armature Mixamo
│   ├── hair/                  # Coiffures modulaires (afro, tresses, locks, rase...)
│   ├── outfits/               # Tenues traditionnelles (boubou, pagne) et contemporaines
│   └── textures/              # Cartes de pores, normales et motifs textiles
├── blender_addon/             # Add-on Blender 4.x installable (panneau N-Panel)
│   ├── __init__.py
│   ├── operators.py           # Actions : generer depuis texte, variante, export
│   ├── panels.py              # Interface utilisateur Blender
│   └── properties.py          # Curseurs et proprietes de l'avatar
├── core/                      # Moteur Python decouple de l'interface
│   ├── __init__.py
│   ├── exporter.py            # Export FBX, OBJ, glTF et nommage automatique
│   ├── generator.py           # Application des shape keys, shader peau et assemblage
│   ├── nlp_parser.py          # Analyse de description physique FR -> AvatarConfig
│   ├── rigging.py             # Transfert de poids et validation squelette Mixamo
│   └── schema.py              # Modele de donnees Pydantic (AvatarConfig)
├── docs/
│   ├── ARCHITECTURE.md        # Choix techniques et flux de donnees
│   ├── GUIDE_CONTRIBUTION.md  # Conventions Git, branches et qualite
│   └── ORGANISATION.md        # Repartition detaillee et jalons sur 6 semaines
├── presets/                   # Presets JSON de reference (exemples Annexe 7.2 et suite)
├── tests/                     # Tests automatises (pytest)
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## Stack technique

- **3D et Rendu** : Blender 4.2 LTS, Eevee (previsualisation temps reel), Cycles (rendu final).
- **Generation des humains** : extension MPFB 2 (MakeHuman pour Blender) et son pack `makehuman_system_assets`.
- **Developpement** : Python 3.11+, API Blender (`bpy`, `bmesh`, `mathutils`).
- **Validation et donnees** : `dataclasses` (bibliotheque standard Python, zero dependance externe dans Blender), JSON pour les presets.
- **Analyse de description (NLP local)** : analyseur lexical/semantique deterministe en Python pur, sans connexion externe requise.
- **Exports** : FBX, OBJ, glTF 2.0 (`.glb` / `.gltf`), armature compatible Mixamo.
- **Qualite et versioning** : Git (les `.blend` sont suivis directement, sans Git LFS), `pytest`, `ruff`.

## Tenues camerounaises

L’add-on Blender propose neuf tenues, également accessibles en ligne de commande
avec `variant --outfit` et depuis une description en français.

| Tenue | Identifiant |
| --- | --- |
| Grand boubou (gandoura) | `traditional_boubou` |
| Kaba ngondo / pagne | `traditional_pagne` |
| Sandja | `traditional_sandja` |
| Toghu | `traditional_toghu` |
| Obom (cérémonie Fang-Beti) | `traditional_obom_ceremonie` |
| Ndop (imprimé moderne) | `traditional_ndop_moderne` |
| Pagne et mayafi (Grand-Nord) | `traditional_pagne_mayafi` |
| Wax contemporain | `contemporary_wax` |
| Boubou bamoun (tiè-yàa) | `traditional_bamoun` |

Les vêtements sont fournis dans le dépôt et dans le ZIP de l’add-on. Leur ajustement au corps
utilise MPFB 2 et son pack d’assets de base. Le guide détaille les coupes, les couleurs et le mode
de secours. [Guide utilisateur](docs/GUIDE_UTILISATEUR.md#choisir-une-tenue-camerounaise)

---

## Installation et demarrage rapide

### 1. Cloner le depot

```bash
git clone <url-du-depot>
cd AVATAR-3D
```

### 2. Environnement Python (tests et outils hors Blender)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Lancer les tests unitaires

```bash
pytest
```

### 4. Installer l'add-on dans Blender 4.2

Prerequis : **Blender 4.2 LTS**, l'extension **MPFB 2** et son pack `makehuman_system_assets`
(procedure detaillee dans le [guide utilisateur](docs/GUIDE_UTILISATEUR.md)).

1. Creer l'archive : `python -m core.cli package-addon` (resultat : `dist/mboa_avatar_3d_addon.zip`).
2. Dans Blender : `Edit > Preferences > Add-ons`, menu deroulant, `Install from Disk...`, puis activer **Mboa Avatar 3D Generator**.
3. Ouvrir le panneau lateral du Viewport 3D (touche `N`) sous l'onglet **Mboa Avatar**.

---

## Feuille de route (6 semaines)

| Phase | Periode | Travaux principaux | Livrable |
| :--- | :--- | :--- | :--- |
| **Cadrage** | Semaine 1 | Cahier des charges, moodboard, schema de donnees, depot Git | Cahier des charges + moodboard + squelette |
| **Conception** | Semaine 2 | Base mesh quads, rig Mixamo, shape keys, shader peau, maquettes UI | Specifications techniques + base 3D |
| **Developpement** | Semaines 3-4 | Moteur parametrique, parseur de descriptions, add-on Blender, exports | Prototype fonctionnel |
| **Diversite et finition** | Semaine 5 | >= 10 presets valides, bibliotheque coiffures/tenues, tests QA | Version quasi finale |
| **Recette** | Semaine 6 | Scene de demo, guides utilisateur/integration, rapport, recette client | Version finale + documentation |

---

## Documentation complementaire

- [Organisation de l'equipe et jalons](docs/ORGANISATION.md)
- [Architecture technique](docs/ARCHITECTURE.md)
- [Guide de contribution Git et code](docs/GUIDE_CONTRIBUTION.md)

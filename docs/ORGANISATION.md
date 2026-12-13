# Organisation du projet et repartition des taches

Ce document definit la repartition des responsabilites entre les 6 membres du Groupe 1 et le suivi des jalons sur les 6 semaines prevues par le cahier des charges.

---

## 1. Repartition des roles et responsabilites

### Membre 1 : NEUSSI NJIETCHEU PATRICE EUGENE (24P820)
- **Pole** : Architecture logicielle, Moteur Python et IA locale.
- **Responsabilites** :
  - Structure du depot Git, configuration Git LFS, CI locale (`pytest`, `ruff`).
  - Conception du schema de donnees `core/schema.py` (parametres morphologiques, carnation, coiffure, tenue, age).
  - Developpement du parseur de descriptions physiques `core/nlp_parser.py` (conversion texte francais vers configuration JSON, 100% local).
  - Coordination technique et integration des modules Python dans `core/`.

### Membre 2 : TAMBA MBE YOHAN MIGUEL (22P005)
- **Pole** : Modelisation 3D, Topologie et Morphologie.
- **Responsabilites** :
  - Creation et validation du Base Mesh humanoide stylise en quads (`assets/base/base_humanoid.blend`).
  - Controle du budget polygonal (adapte au temps reel Eevee et au rendu Cycles) et absence de n-gones genants.
  - Creation des Shape Keys (corpulence, taille, formes de visage, nez, levres, yeux, machoire, signes d'age).

### Membre 3 : ESSOUCK IRIS CLARA (22P031)
- **Pole** : Rigging, Skinning et Pipeline d'export.
- **Responsabilites** :
  - Mise en place de l'armature standard compatible Mixamo.
  - Weight painting de reference et automatisation du transfert de poids (`core/rigging.py`) sur les vetements et accessoires.
  - Implementation et tests de `core/exporter.py` (FBX, OBJ, glTF) avec reimportation propre dans Blender 4.x.

### Membre 4 : KENNE TAKOUDJOU FRANCK MANUEL (24P817)
- **Pole** : Direction artistique, Diversite et Coiffures.
- **Responsabilites** :
  - Constitution du moodboard et de la grille de controle de diversite (eviter tout stereotype ou caricature).
  - Conception du shader procedural de carnation continue (spectre melanine, sous-tons, subsurface scattering).
  - Modelisation des coiffures africaines (`assets/hair/` : afro naturel, tresses, locks, crane rase, cheveux courts et longs).
  - Creation et validation des 10+ presets officiels dans `presets/`.

### Membre 5 : GOUFAN A ETONG ARMEL KEVIN (22P015)
- **Pole** : Interface Blender et Experience Utilisateur.
- **Responsabilites** :
  - Maquettes de l'interface pour artistes non-programmeurs.
  - Developpement de l'add-on Blender 4.x (`blender_addon/` : `properties.py`, `operators.py`, `panels.py`).
  - Fonctions de confort : apercu temps reel, sauvegarde/rechargement de presets, duplication et creation de variantes en un clic, nommage automatique des fichiers.

### Membre 6 : NDOMKEU NZONLIE CHARLES BENZOLIES (21P553)
- **Pole** : Bibliotheque Vestimentaire, Textures et Documentation.
- **Responsabilites** :
  - Modelisation modulaire de la bibliotheque de vetements et accessoires (`assets/outfits/` : tenues traditionnelles comme le boubou brode et le pagne, tenues contemporaines comme veste, pantalon, sneakers).
  - Creation des textures PBR (`assets/textures/`).
  - Redaction du guide utilisateur illustre, de la fiche d'integration au pipeline Blender et participation au rapport technique.

---

## 2. Jalons et criteres de validation par semaine

| Semaine | Phase | Objectifs cles | Validation |
| :--- | :--- | :--- | :--- |
| **S1** | Cadrage | Depot Git pret, moodboard valide, schema `AvatarConfig` fige, premiers presets JSON. | Revue d'equipe + encadrant |
| **S2** | Conception | Base Mesh quads valide, squelette Mixamo teste, premiers Shape Keys, maquette N-Panel. | Test d'animation Mixamo dans Blender 4.x |
| **S3** | Dev (1/2) | `core/generator.py` fonctionnel, `core/nlp_parser.py` operationnel sur les cas de l'Annexe 7.2. | Generation d'un avatar par script |
| **S4** | Dev (2/2) | Add-on Blender complet (texte + curseurs + export FBX/OBJ/glTF), transfert de poids sur tenues. | Prototype fonctionnel bout-en-bout |
| **S5** | Diversite | 10+ presets valides, bibliotheque complete de coiffures et tenues, tests automatises (`pytest`). | Grille de diversite + temps < 15 min |
| **S6** | Recette | Scene Blender de demonstration, guides finalises, repetition et soutenance de recette. | Signature du proces-verbal de recette |

---

## 3. Rituels de suivi

- **Reunion hebdomadaire** : point de 30 minutes en debut de semaine pour verifier les jalons et debloquer les dependances entre poles (ex. : topologie Base Mesh avant Shape Keys et Rigging).
- **Revue croisee (Pull Requests)** : chaque ajout de code ou d'asset passe par une branche dediee et une relecture avant fusion sur `main`.
- **Points encadrant et client** : demonstration rapide a la fin de chaque phase majeure (fin S2, fin S4, fin S5).

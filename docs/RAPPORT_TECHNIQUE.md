# Rapport technique - AVATAR 3D (Studio Mboa Motion)

Ce document presente les choix de conception, l'architecture retenue, la couverture des exigences du cahier des charges et les limites connues du projet.

---

## 1. Rappel du besoin et des contraintes

Studio Mboa Motion souhaite reduire le temps de creation d'un personnage 3D pret pour la production de plusieurs semaines a moins de 15 minutes, tout en garantissant :
- Une representation fidele et sans stereotype des morphologies, carnations, coiffures et tenues africaines.
- Une integration directe dans Blender 4.x (Eevee en temps reel, Cycles en rendu final) avec exports **FBX**, **OBJ** et **glTF** sur un squelette standard type **Mixamo**.
- Un fonctionnement 100% local, open source et utilisable par des artistes sans competences en programmation.

---

## 2. Choix de conception retenus

### 2.1 Zero dependance externe dans le coeur Python (`core/`)
Le module `core/` repose exclusivement sur la bibliotheque standard Python (`dataclasses`, `json`, `re`, `unicodedata`, `pathlib`, `zipfile`). Ce choix garantit que l'add-on fonctionne immediatement dans l'interpreteur Python interne de Blender 4.x sur n'importe quel poste du studio, sans installation complexe de paquets tiers.

### 2.2 Double pilotage : Description textuelle + Curseurs temps reel
- Le module `core/nlp_parser.py` transforme une description en francais (exemples de l'Annexe 7.2) en une configuration `AvatarConfig` validee en moins de 50 ms.
- L'artiste conserve un controle total via les curseurs du panneau Blender (`blender_addon/panels.py`) pour affiner le resultat en temps reel.

### 2.3 Carnation continue et modularite
- La carnation est pilotee par deux parametres continus (`melanin` de `0.0` a `1.0` et `undertone` de `-1.0` a `+1.0`) plutot que par des categories figees.
- Les coiffures (8 variantes) et les tenues (5 categories traditionnelles et contemporaines) sont gerees de maniere modulaire avec transfert automatique des poids de squelette (`core/rigging.py`).

### 2.4 Bibliotheque de 12 presets de reference
Le dossier `presets/` regroupe 12 configurations JSON validees (dont les 3 cas tests de l'Annexe 7.2), couvrant les ages de 16 a 70 ans, toutes les coiffures et toutes les tenues du cahier des charges.

---

## 3. Verification des criteres d'acceptation

| Critere | Exigence CdC | Statut et methode |
| :--- | :--- | :--- |
| Parametrage morphologique | Curseurs visage, corpulence, taille | Implemente dans `core/schema.py` et `blender_addon/` |
| Traits africains | Carnation continue, coiffures, traits, age | Implemente (melanine continue, 8 coiffures, 12 presets) |
| Export multi-format | FBX, OBJ, glTF + rig Mixamo | Implemente dans `core/exporter.py` et `core/rigging.py` |
| Performance | < 15 minutes | Parseur < 50 ms, generation parametrique instantanee |
| Securite locale | Aucune donnee envoyee vers un tiers | 100% local, aucune requete reseau sortante |
| Tests automatises | Validation du schema et du parseur | Couvert par `pytest` (`tests/`) |

---

## 4. Limites connues et perspectives

1. **Hors perimetre respecte** : l'animation faciale avancee (lipsync), la simulation physique complexe de tissus/cheveux et la generation de decors ne sont pas incluses, conformement a la section 2.3 du cahier des charges.
2. **Assets `.blend` finaux** : les scripts `scripts/build_base_assets.py` et `scripts/build_demo_scene.py` automatisent l'initialisation des scenes et materiaux dans Blender 4.x ; la sculpture fine des Shape Keys et des tenues detaillees reste a valider visuellement sous Blender par les artistes 3D lors de la recette.
3. **Evolution NLP** : le parseur deterministe peut etre complete par un modele de langage local (via Ollama) si le studio souhaite traiter des descriptions tres nuancees.

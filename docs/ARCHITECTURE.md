# Architecture technique - AVATAR 3D

Ce document decrit les choix d'architecture retenus pour repondre aux exigences fonctionnelles et non fonctionnelles du cahier des charges.

---

## 1. Principes directeurs

1. **Separation stricte Moteur / Interface** :
   Toute la logique metier reside dans `core/`. L'add-on Blender (`blender_addon/`) n'est qu'une couche d'interface qui lit et modifie une configuration `AvatarConfig`, puis appelle les fonctions de `core/`. Cette separation permet de tester `core/` automatiquement hors interface et de faire evoluer l'outil facilement.
2. **Execution 100% locale** :
   Aucune donnee visuelle, description ou configuration n'est envoyee vers un service cloud externe. Le parseur de texte (`core/nlp_parser.py`) fonctionne entierement en local.
3. **Standardisation des echanges par JSON** :
   Un avatar est entierement decrit par un fichier JSON valide par `core/schema.py` (`AvatarConfig`). Ce meme format sert pour les presets officiels (`presets/`), la sauvegarde utilisateur et la sortie du parseur de descriptions.

---

## 2. Flux de generation d'un avatar

```text
Description texte (FR) ---> [ core/nlp_parser.py ] ---> AvatarConfig (JSON)
                                                              |
Curseurs Blender UI  -----------------------------------------+
                                                              v
                                                    [ core/generator.py ]
                                                     - Shape Keys (visage, corps, age)
                                                     - Shader peau (melanine, sous-ton)
                                                     - Coiffure + Tenue modulaires
                                                              |
                                                              v
                                                     [ core/rigging.py ]
                                                     - Armature Mixamo
                                                     - Data Transfer poids vetements
                                                              |
                                                              v
                                                     [ core/exporter.py ]
                                                     - FBX / OBJ / glTF 2.0
                                                     - Nommage standardise studio
```

---

## 3. Conception du maillage et des materiaux

### Base Mesh (`assets/base/base_humanoid.blend`)
- **Topologie** : maillage continu a dominante de quads (`quads >= 95%`), boucles d'aretes propres autour des yeux, de la bouche, des epaules et des genoux pour supporter la deformation.
- **Shape Keys** :
  - Morphologie globale : `body_weight`, `muscularity`, `height_scale`, `shoulder_width`, `hip_width`.
  - Traits faciaux : `face_roundness`, `jaw_width`, `cheekbone_height`, `nose_width`, `nose_bridge`, `lip_fullness`, `eye_size`, `eye_tilt`.
  - Age apparent : `age_youth`, `age_mature`, `age_elder` (modulation des traits et du micro-relief).

### Shader de carnation continue
- Au lieu d'utiliser des textures figees par categorie, le materiau de peau combine :
  - Un parametre continu `melanin` (`0.0` a `1.0`) controlant la luminance de base de la peau.
  - Un parametre `undertone` (`-1.0` froid a `+1.0` chaud) ajustant la teinte rouge/doree/olive.
  - Des reglages calibres de *Subsurface Scattering* (SSS) et de rugosite pour conserver un rendu naturel sous Eevee et Cycles, y compris sur les carnations tres foncees.

### Squelette standard Mixamo
- L'armature suit la hierarchie et la convention de nommage Mixamo (`mixamorig:Hips`, `mixamorig:Spine`, etc.).
- Les vetements modulaires sont lies a la meme armature via un transfert automatique des groupes de sommets (*Data Transfer* depuis le corps de base).

---

## 4. Module d'analyse de descriptions (`core/nlp_parser.py`)

Le module convertit une phrase en francais (exemples de l'Annexe 7.2) en `AvatarConfig` :
- **Couche deterministe locale (active par defaut)** : extraction par expressions regulieres et dictionnaires de traits africains pour le genre, l'age, la carnation, la coiffure, la morphologie et la tenue. Temps d'execution inferieur a 50 ms, sans dependance externe dans Blender.
- **Couche LLM locale optionnelle** : possibilite d'activer un modele local via Ollama (ex. `qwen2.5:3b`) pour des descriptions complexes, avec validation stricte du JSON produit et repli automatique sur l'analyseur deterministe en cas d'indisponibilite.

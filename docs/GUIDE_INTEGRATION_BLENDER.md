# Fiche d'integration au pipeline Blender - Studio Mboa Motion

Cette fiche technique decrit l'integration de l'outil **AVATAR 3D** dans le pipeline de production existant de Studio Mboa Motion sous **Blender 4.x**.

---

## 1. Prerequis poste de travail

- **Logiciel** : Blender 4.0 ou superieur (Eevee Next pour la previz, Cycles pour le rendu final).
- **Materiel recommande** : carte graphique dediee (CUDA/OptiX/HIP/Vulkan selon le poste) et 16 Go de RAM.
- **Reseau et confidentialite** : aucun acces Internet requis en production. Tous les presets, textures et scripts s'executent en local.

---

## 2. Initialisation de la scene de base

Avant la premiere utilisation sur un nouveau poste de travail, generer le fichier de base `assets/base/base_humanoid.blend` si celui-ci n'est pas deja recupere via Git LFS :

```bash
blender --background --python scripts/build_base_assets.py
```

Pour generer la scene de demonstration studio (eclairage 3 points + configuration Eevee) :

```bash
blender --background --python scripts/build_demo_scene.py
```

---

## 3. Compatibilite Squelette et Animations Mixamo

- L'armature de reference se nomme `Mboa_Armature_Mixamo` et suit le nommage standard `mixamorig:Hips`, `mixamorig:Spine`, `mixamorig:Spine1`, `mixamorig:Spine2`, `mixamorig:Neck`, `mixamorig:Head`, etc.
- **Import d'animations Mixamo** :
  1. Exporter le personnage depuis l'add-on au format **FBX (.fbx)** ou **glTF (.glb)**.
  2. Importer le fichier sur Mixamo ou appliquer directement une action `.fbx` Mixamo existante dans Blender (*Dope Sheet > Action Editor*).
  3. Les vetements modulaires recoivent automatiquement les groupes de sommets du corps via `core/rigging.py` (`Data Transfer`).

---

## 4. Convention de nommage et organisation des exports

Les fichiers generes par `core/exporter.py` sont automatiquement ranges selon le schema :

```text
exports/
└── <Nom_Personnage>/
    ├── <Nom_Personnage>_<Coiffure>_<AAAAMMJJ>.glb
    ├── <Nom_Personnage>_<Coiffure>_<AAAAMMJJ>.fbx
    └── <Nom_Personnage>_<Coiffure>_<AAAAMMJJ>.obj
```

Ce rangement evite les ecrasements entre versions et facilite l'importation par les animateurs dans les scenes de plans (*shots*).

---

## 5. Integration par ligne de commande (Batch / CI studio)

Le studio peut generer des configurations JSON en lot sans ouvrir l'interface graphique Blender :

```bash
python3 -m core.cli parse "Femme de 28 ans, carnation ambree, afro court" --name Perso_Pub --out presets/perso_pub.json
python3 -m core.cli variant personnage_a --suffix senior --age-delta 25
```

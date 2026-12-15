# Fiche d'integration au pipeline Blender - Studio Mboa Motion

Cette fiche technique decrit l'integration de l'outil **AVATAR 3D** dans le pipeline de production existant de Studio Mboa Motion sous **Blender 4.x**.

---

## 1. Prerequis poste de travail

- **Logiciel** : Blender 4.2 LTS (Eevee Next pour la previz, Cycles pour le rendu final).
- **Extension MPFB 2** et son pack `makehuman_system_assets` : l'add-on genere le corps, le rig et
  les vetements avec MPFB et refuse de generer sans eux (installation : `docs/GUIDE_UTILISATEUR.md`, section 1).
- **Materiel recommande** : carte graphique dediee (CUDA/OptiX/HIP/Vulkan selon le poste) et 16 Go de RAM.
- **Reseau et confidentialite** : Internet n'est utile qu'a l'installation de MPFB et du pack. Ensuite, les presets, textures et scripts s'executent en local.

---

## 2. Scripts hors add-on (scene de base, demo)

L'add-on n'a pas besoin de ces fichiers. Les scripts de verification et de demonstration du depot
utilisent une scene de base `assets/base/base_humanoid.blend` ; pour la regenerer si elle est absente :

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

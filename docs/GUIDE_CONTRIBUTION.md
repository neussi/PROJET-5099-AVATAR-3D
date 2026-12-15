# Guide de contribution - AVATAR 3D

Ce document fixe les regles de travail collaboratif sur le depot Git pour garder un code propre et des fichiers 3D exploitables par toute l'equipe.

---

## 1. Gestion des branches Git

- `main` : branche stable contenant uniquement du code teste et des assets valides. Aucun push direct non verifie sur `main`.
- Branches de travail nommees selon le format `<type>/<pole>-<description>` :
  - `feat/core-nlp-parser`
  - `feat/addon-ui-panels`
  - `art/base-mesh-topology`
  - `art/hair-afro-braids`
  - `fix/export-fbx-scale`
  - `docs/user-guide`

---

## 2. Conventions de commits

Utiliser des messages clairs et concis en francais :
- `feat: ajout du generateur de variantes en un clic`
- `art: ajout de la coiffure tresses courtes`
- `fix: correction de l'orientation lors de l'export FBX`
- `docs: mise a jour du guide d'integration Blender`
- `test: ajout des tests de validation des presets`

---

## 3. Regles pour les fichiers 3D (`.blend` et textures)

1. **Fichiers binaires suivis directement par Git** (pas de Git LFS) : garder les `.blend` legers et ne jamais committer un fichier de plus de 50 Mo (seuil d'avertissement de GitHub).
2. **Nettoyage avant commit** : purger les donnees orphelines dans Blender (`File > Clean Up > Purge Unused Data`) avant de sauvegarder.
3. **Echelle et orientation** : travailler en metres (`Unit Scale = 1.0`), personnage oriente face a `-Y`, pieds poses a `Z = 0`.
4. **Nommage des objets** :
   - Corps de base : `Mboa_Base_Body`
   - Armature : `Mboa_Armature_Mixamo`
   - Coiffures : `Hair_<Nom>` (ex. : `Hair_Afro_Short`)
   - Tenues : `Outfit_<Nom>` (ex. : `Outfit_Boubou_Embroidered`)

---

## 4. Qualite du code Python

- Respecter les annotations de type Python 3.11+ et la validation de `core/schema.py`.
- Formater et verifier le code avec `ruff check .` avant de commiter.
- Executer `pytest` pour s'assurer qu'aucune regression n'est introduite.

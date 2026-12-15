# Guide utilisateur - Mboa Avatar 3D

Ce guide explique comment utiliser l'outil **Mboa Avatar 3D** dans Blender 4.x sans aucune connaissance en programmation.

---

## 1. Installation de l'add-on dans Blender 4.x

1. Generer ou recuperer l'archive `mboa_avatar_3d_addon.zip` (via `python -m core.cli package-addon`).
2. Ouvrir Blender 4.x.
3. Aller dans `Edit > Preferences > Add-ons`.
4. Cliquer sur `Install...` et selectionner `mboa_avatar_3d_addon.zip`.
5. Cocher la case **Mboa Avatar 3D Generator** pour l'activer.

---

## 2. Ouvrir le panneau de creation

1. Dans la vue 3D principale (*Viewport 3D*), appuyer sur la touche `N` pour afficher la barre laterale droite.
2. Cliquer sur l'onglet **Mboa Avatar**.
3. Passer le rendu du Viewport en mode **Material Preview** ou **Rendered (Eevee)** pour voir les modifications de carnation et de volumes en temps reel.

---

## 3. Creer un personnage depuis une description

1. Dans la section **Description physique (FR)**, saisir le nom du personnage (ex. `Personnage_Pub_01`).
2. Ecrire une phrase simple decrivant le personnage, par exemple :
   - *"Femme de 28 ans, carnation ambree, cheveux courts en afro naturel, morphologie athletique, tenue contemporaine."*
   - *"Homme de 55 ans, carnation foncee, crane rase, corpulence forte, boubou brode."*
3. Cliquer sur **Generer depuis la description**.
4. Tous les curseurs (age, melanine, morphologie, coiffure, tenue) se reglent automatiquement.

---

## 4. Utiliser et sauvegarder des presets

- **Charger un preset** : choisir un modèle parmi les 19 de la liste **Presets de diversite**, puis cliquer sur **Charger le preset**.
- **Ajuster a la main** : modifier librement les curseurs (age apparent, carnation, sous-ton, taille, corpulence, musculature, rondeur du visage, largeur du nez, volume des levres), la coiffure et la tenue.
- **Sauvegarder** : cliquer sur **Sauvegarder comme preset** pour enregistrer la configuration dans `presets/` et la reutiliser sur d'autres plans.

### Choisir une tenue camerounaise

Choisissez le style dans le panneau Blender, ou décrivez-le en français. Par
exemple, « Homme en demi-boubou imprimé ndop » choisit le ndop. La présentation neutre utilise
la coupe masculine.

| Style | Coupe masculine | Coupe féminine |
| --- | --- | --- |
| Grand boubou (gandoura) | Gandoura et pantalon droit | Grand boubou |
| Kaba ngondo / pagne | Pagne sandja et chemise | Kaba ngondo |
| Sandja | Pagne sandja et chemise | Kaba ngondo |
| Toghu | Tunique et pantalon sombre | Kaba toghu |
| Obom (cérémonie Fang-Beti) | Tunique et pantalon sombre | Robe en obom |
| Ndop (imprimé moderne) | Demi-boubou et pantalon sombre | Robe imprimée |
| Pagne et mayafi (Grand-Nord) | Gandoura et pantalon droit | Pagne, haut et mayafi |
| Wax contemporain | Chemise et pantalon sombre | Ensemble wax |
| Boubou bamoun (tiè-yàa) | Boubou et pantalon sombre | Boubou |

Les champs **Teinte principale** et **Teinte secondaire** modifient les zones prévues dans
chaque tissu. Les motifs, la trame et les détails de couleur fixe restent visibles. Le mayafi couvre
la tête et le générateur masque automatiquement la coiffure lorsqu’il est porté.

Installez MPFB 2 avec son pack de base pour porter ces vêtements (section 1). Sans eux, le
panneau affiche un cadre rouge « Generation impossible » qui indique l'étape manquante. [Planche des 18 variantes](references_tenues/apercu_integration.png)

---

## 5. Creer une variante en un clic

Pour decliner rapidement une foule ou un meme personnage a un autre age :
1. Cliquer sur **Creer une variante**.
2. L'outil cree une nouvelle configuration suffixee `_var` avec une variation legere prete a etre ajustee.

---

## 6. Exporter pour l'animation

1. Choisir le format souhaite dans **Variantes et Export** :
   - **glTF (.glb)** : recommande pour le web, la previz rapide et les echanges legers.
   - **FBX (.fbx)** : recommande pour importer des animations Mixamo et l'integration Blender/Unity/Unreal.
   - **OBJ (.obj)** : maillage statique sans squelette.
2. Cliquer sur **Exporter l'avatar**.
3. Le fichier est automatiquement range et nomme dans `exports/<Nom_Personnage>/`.

---

## 7. Apercu des rendus obtenus

### Diversite des morphologies, carnations et tenues
![Showcase des personnages](../renders/showcase_3_personnages.png)

### Generation dynamique 3D/4D (adolescent et femme avec nattes)
![Garcon 15 ans](../renders/verify_4d_boy15.png)
![Femme avec nattes](../renders/verify_4d_woman.png)

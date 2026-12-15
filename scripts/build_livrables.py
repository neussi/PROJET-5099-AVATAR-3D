"""Produit les mesures, les images et la scene de demonstration des livrables.

Usage (MPFB 2 et son pack d'assets de base doivent etre installes) :
    blender --background --factory-startup --python scripts/build_livrables.py

Sorties :
    docs/livrables/mesures.json            mesures de chaque preset et test des exports
    docs/livrables/images/presets/*.png    un rendu de face par preset (fond transparent)
    docs/livrables/images/scene_demo.png   rendu de la scene de demonstration
    dist/livrables/exports/                exports FBX, GLB et OBJ des personnages de demo
    dist/livrables/scene_demonstration.blend  les personnages de demo cote a cote
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import addon_utils
import bpy
from mathutils import Vector

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from core.exporter import export_avatar, is_avatar_name
from core.generator import build_avatar
from core.presets_manager import list_presets, load_preset
from core.schema import ExportConfig

LIVRABLES = RACINE / "docs" / "livrables"
IMAGES = LIVRABLES / "images"
SORTIE = RACINE / "dist" / "livrables"
# Les trois cas de l'annexe 7.2 du cahier des charges, plus deux tenues camerounaises.
RAPIDE = "--rapide" in sys.argv
DEMO = ("personnage_a", "personnage_b", "personnage_c", "preset_14_toghu", "preset_17_pagne_mayafi")


def objets_avatar() -> list:
    return [o for o in bpy.context.scene.objects
            if o.type == "MESH" and is_avatar_name(o.name) and not o.hide_render]


def mesurer_maillage() -> dict:
    """Compte les faces telles qu'exportees (modificateurs appliques, helpers masques)."""
    graphe = bpy.context.evaluated_depsgraph_get()
    quads = tris = ngones = triangles = 0
    for objet in objets_avatar():
        evalue = objet.evaluated_get(graphe)
        maillage = evalue.to_mesh()
        for face in maillage.polygons:
            cotes = len(face.vertices)
            quads += cotes == 4
            tris += cotes == 3
            ngones += cotes > 4
            triangles += cotes - 2
        evalue.to_mesh_clear()
    faces = quads + tris + ngones
    return {"faces": faces, "quads": quads, "triangles_seuls": tris, "ngones": ngones,
            "part_quads": round(quads / faces, 4), "triangles_equivalents": triangles}


def configurer_rendu(largeur: int, hauteur: int) -> None:
    scene = bpy.context.scene
    for moteur in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = moteur
            break
        except TypeError:
            continue
    scene.render.resolution_x, scene.render.resolution_y = largeur, hauteur
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Monde")
    scene.world.use_nodes = True
    fond = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    fond.inputs["Color"].default_value = (1, 1, 1, 1)
    fond.inputs["Strength"].default_value = .35


def eclairage() -> None:
    for nom, energie, rotation in (("Cle", 2.2, (50, 0, -35)), ("Contre", 1.0, (60, 0, 150)),
                                   ("Remplissage", .6, (75, 0, 40))):
        lumiere = bpy.data.objects.new(nom, bpy.data.lights.new(nom, "SUN"))
        lumiere.data.energy = energie
        lumiere.rotation_euler = [math.radians(a) for a in rotation]
        bpy.context.scene.collection.objects.link(lumiere)


def camera_sur(centre: Vector, hauteur: float, largeur: float, angle: float = -18) -> None:
    scene = bpy.context.scene
    camera = scene.camera
    if camera is None:
        camera = bpy.data.objects.new("Camera_Livrable", bpy.data.cameras.new("Camera_Livrable"))
        scene.collection.objects.link(camera)
        scene.camera = camera
    camera.data.type = "ORTHO"
    rapport = scene.render.resolution_x / scene.render.resolution_y
    # Cadrage explicite : en portrait, ortho_scale est la hauteur visible ; en paysage, la largeur.
    if rapport < 1:
        camera.data.sensor_fit = "VERTICAL"
        camera.data.ortho_scale = max(hauteur, largeur / rapport) * 1.08
    else:
        camera.data.sensor_fit = "HORIZONTAL"
        camera.data.ortho_scale = max(largeur, hauteur * rapport) * 1.08
    a = math.radians(angle)
    camera.location = centre + Vector((-6 * math.sin(a), -6 * math.cos(a), 0))
    camera.rotation_euler = (centre - camera.location).to_track_quat("-Z", "Y").to_euler()


def hauteur_avatar() -> float:
    """Point le plus haut de l'avatar evalue (cles de forme, armature et cheveux compris)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    return max((o.matrix_world @ Vector(c)).z
               for objet in objets_avatar()
               for o in [objet.evaluated_get(depsgraph)]
               for c in o.bound_box)


def presets() -> list[dict]:
    configurer_rendu(300, 560)
    eclairage()
    for nom in ("Cube",):  # objet de la scene par defaut de Blender
        if nom in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[nom])
    (IMAGES / "presets").mkdir(parents=True, exist_ok=True)
    resultats = []
    for chemin in list_presets()[:2] if RAPIDE else list_presets():
        config = load_preset(chemin)
        debut = time.perf_counter()
        build_avatar(config)
        duree = time.perf_counter() - debut
        hauteur = hauteur_avatar()
        camera_sur(Vector((0, 0, hauteur / 2)), hauteur, .9)
        bpy.context.scene.render.filepath = str(IMAGES / "presets" / f"{chemin.stem}.png")
        bpy.ops.render.render(write_still=True)
        resultats.append({
            "fichier": chemin.stem, "nom": config.name, "genre": config.gender_presentation.value,
            "age": config.age, "melanine": config.skin.melanin, "sous_ton": config.skin.undertone,
            "coiffure": config.hair.style.value, "tenue": config.outfit.style.value,
            "corpulence": config.morphology.body_weight, "musculature": config.morphology.muscularity,
            "taille": config.morphology.height_scale, "hauteur_m": round(hauteur, 3),
            "generation_s": round(duree, 2), **mesurer_maillage(),
        })
        print(f"[LIVRABLES] {chemin.stem} : {duree:.2f} s", flush=True)
    return resultats


def verifier_glb(fichier: Path) -> dict:
    contenu = fichier.read_bytes()
    taille = int.from_bytes(contenu[12:16], "little")
    modele = json.loads(contenu[20:20 + taille])
    return {"mo": round(len(contenu) / 1e6, 1), "maillages": len(modele.get("meshes", [])),
            "animations": len(modele.get("animations", [])), "images": len(modele.get("images", []))}


def verifier_fbx(fichier: Path) -> dict:
    """Reimporte le FBX pour compter ce qu'il contient, puis retire ce qui a ete importe."""
    objets_avant, actions_avant = set(bpy.data.objects), set(bpy.data.actions)
    images_avant = set(bpy.data.images)
    bpy.ops.import_scene.fbx(filepath=str(fichier))
    nouveaux = set(bpy.data.objects) - objets_avant
    armatures = [o for o in nouveaux if o.type == "ARMATURE"]
    controle = {"mo": round(fichier.stat().st_size / 1e6, 1),
                "maillages": sum(o.type == "MESH" for o in nouveaux),
                "os": len(armatures[0].data.bones) if armatures else 0,
                "animations": len(set(bpy.data.actions) - actions_avant),
                "images": len(set(bpy.data.images) - images_avant)}
    for objet in nouveaux:
        bpy.data.objects.remove(objet, do_unlink=True)
    for action in set(bpy.data.actions) - actions_avant:
        bpy.data.actions.remove(action)
    return controle


def figer_avatar(nom: str, x: float) -> None:
    """Renomme l'avatar courant pour que la generation suivante ne l'efface pas, puis le place."""
    support = bpy.data.objects.new(f"Personnage_{nom}", None)
    bpy.context.scene.collection.objects.link(support)
    for objet in [o for o in bpy.data.objects if is_avatar_name(o.name)]:
        objet.name = f"{nom}__{objet.name}"
        if objet.parent is None:
            objet.parent = support
    for action in bpy.data.actions:
        if "__" not in action.name:
            action.name = f"{nom}__{action.name}"
    support.location.x = x


def scene_demo() -> dict[str, dict]:
    """Genere, exporte et controle chaque personnage, puis les aligne dans une meme scene."""
    for objet in list(bpy.context.scene.objects):
        if objet.type not in {"LIGHT", "CAMERA"}:
            bpy.data.objects.remove(objet, do_unlink=True)
    configurer_rendu(1800, 760)
    controles = {}
    # Premier passage : un personnage a la fois, pour que chaque export ne contienne que lui.
    for nom in DEMO:
        config = load_preset(nom)
        build_avatar(config)
        debut = time.perf_counter()
        fichiers = {f.suffix[1:]: f for f in export_avatar(
            config, ExportConfig(formats=["fbx", "gltf", "obj"], output_dir=str(SORTIE / "exports")))}
        duree = round(time.perf_counter() - debut, 2)
        controles[nom] = {
            "fbx": verifier_fbx(fichiers["fbx"]),
            "glb": verifier_glb(fichiers["glb"]),
            "obj": {"objets": sum(ligne.startswith("o ") for ligne in
                                  fichiers["obj"].read_text(errors="ignore").splitlines())},
            "duree_export_s": duree,
        }
        print(f"[LIVRABLES] demo {nom} : {controles[nom]}", flush=True)
    # Second passage : les personnages sont regeneres puis alignes dans la scene.
    for i, nom in enumerate(DEMO):
        build_avatar(load_preset(nom))
        figer_avatar(nom, (i - (len(DEMO) - 1) / 2) * .95)
    bpy.data.orphans_purge(do_recursive=True)
    camera_sur(Vector((0, 0, .9)), 1.9, len(DEMO) * .95, angle=-8)
    bpy.context.scene.render.filepath = str(IMAGES / "scene_demo.png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(SORTIE / "scene_demonstration.blend"), compress=True)
    return controles


def main() -> None:
    if addon_utils.enable("bl_ext.blender_org.mpfb", default_set=True) is None:
        raise RuntimeError("MPFB 2 est requis.")
    SORTIE.mkdir(parents=True, exist_ok=True)
    mesures = {"blender": bpy.app.version_string, "presets": presets()}
    if RAPIDE:
        global DEMO
        DEMO = DEMO[:2]
    mesures["exports"] = scene_demo()
    if RAPIDE:
        return
    (LIVRABLES / "mesures.json").write_text(json.dumps(mesures, indent=2, ensure_ascii=False),
                                            encoding="utf-8")
    print("[LIVRABLES] termine", flush=True)


main()

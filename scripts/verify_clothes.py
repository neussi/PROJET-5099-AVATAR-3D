"""Vérifie le chargement, le rig et les traversées des vêtements dans Blender."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, replace
from math import cos, pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DOSSIER_SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER_SCRIPTS.parent))

from core import generator
from core.presets_manager import load_preset
from core.schema import AvatarConfig
from core.skin import skin_rgba
from scripts.clothes_builder import ETAT, RACINE, SORTIE, activer_mpfb, service
from scripts.textures_builder import GLYPHES, encoder_png

SORTIE_PLANCHES = RACINE / "docs" / "references_tenues" / "apercu_vetements"
LARGEUR, HAUTEUR = 160, 248
ANIM_MARCHE = (1, 10, 19, 28, 37)
PRESETS = {
    "H": ("personnage_b", "preset_07_sprinter_sport", "preset_09_ingenieur_locks_courtes"),
    "F": ("personnage_a", "preset_06_grand_mere_sagesse", "preset_10_cheffe_entreprise"),
}


def morphologies(genre: str) -> list[tuple[str, AvatarConfig]]:
    configurations = [(nom, load_preset(nom)) for nom in PRESETS[genre]]
    choix = configurations[0][1]
    grand = replace(choix.morphology, height_scale=1.17, body_weight=.95,
                    shoulder_width=.75, hip_width=.68)
    configurations.append(("grande_corpulence", replace(choix, morphology=grand)))
    return configurations


def configurations(tenue: str, manifeste: dict) -> dict[str, list[str]]:
    resultat = {}
    for identifiant, entree in manifeste.items():
        if entree["tenue"] != tenue or entree.get("partage"):
            continue
        pieces = resultat.setdefault(entree["genre"], [])
        for piece in (identifiant, *entree["porte_avec"]):
            if piece not in pieces:
                pieces.append(piece)
    return resultat


def avatar(config: AvatarConfig, pieces: list[str]) -> tuple:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    choix = []
    for id_ in pieces:
        chemin = SORTIE / "clothes" / id_ / f"{id_}.mhclo"
        if not chemin.is_file():
            raise FileNotFoundError(chemin)
        choix.append((id_, str(chemin), "Clothes"))
    # Fournit seulement la liste de pièces de phase 3 au générateur existant.
    config = replace(config, outfit=replace(config.outfit, primary_color_hex="#2B4C7E"))
    with patch.object(generator, "_select_mpfb_assets", return_value=(None, choix)):
        corps = generator.build_avatar(config)
    rig = corps.parent
    if rig is None or rig.type != "ARMATURE":
        raise RuntimeError("Armature Mixamo absente.")
    noms_os = {os.name for os in rig.data.bones}
    if not {"LeftUpLeg", "mixamorig:LeftUpLeg"} & noms_os:
        raise RuntimeError("L'armature chargée n'est pas Mixamo.")
    vetements = [bpy.data.objects.get(id_) for id_ in pieces]
    for nom, objet in zip(pieces, vetements, strict=True):
        if objet is None or not any(m.type == "ARMATURE" and m.object == rig
                                    for m in objet.modifiers):
            raise RuntimeError(f"{nom} : modificateur Armature absent.")
        indices = {g.index for g in objet.vertex_groups if g.name in noms_os}
        if not all(any(p.group in indices and p.weight > 0 for p in v.groups)
                   for v in objet.data.vertices):
            raise RuntimeError(f"{nom} : au moins un sommet sans poids Mixamo.")
        materiau = objet.active_material
        noeud = materiau.node_tree.nodes.get("diffuseTexture") if materiau else None
        if noeud is None or noeud.image is None or len(noeud.image.pixels) == 0:
            raise RuntimeError(f"{nom} : texture diffuse MakeSkin absente.")
        materiau.node_tree.nodes.active = noeud
    for mat in corps.data.materials:
        if mat and mat.use_nodes:
            nt = mat.node_tree
            principale = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if principale:
                mat.diffuse_color = skin_rgba(config.skin.melanin, config.skin.undertone)
    return corps, rig, vetements


def action(rig: bpy.types.Object, nom: str, frame: int) -> None:
    donnees = rig.animation_data
    for piste in donnees.nla_tracks:
        piste.mute = True
    for os in rig.pose.bones:
        os.matrix_basis.identity()
    clip = next(clip.action for piste in donnees.nla_tracks if piste.name == nom
                for clip in piste.strips)
    donnees.action = clip
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()


@dataclass
class Surface:
    points: list[Vector]
    triangles: list[tuple[int, int, int]]
    centre: np.ndarray
    arbre: BVHTree

    @classmethod
    def evaluer(cls, objet: bpy.types.Object) -> Surface:
        deforme = objet.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = deforme.to_mesh()
        try:
            mesh.calc_loop_triangles()
            points = [deforme.matrix_world @ v.co for v in mesh.vertices]
            triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
            centres = np.array(points)[triangles].mean(axis=1)
            return cls(points, triangles, centres, BVHTree.FromPolygons(
                points, triangles, all_triangles=True
            ))
        finally:
            deforme.to_mesh_clear()


def traversage(interieur: Surface, exterieur: Surface) -> dict:
    """Mesure les triangles traversants dans la zone de superposition des deux surfaces."""
    bornes = np.array(exterieur.points)
    mini, maxi = bornes.min(axis=0) - .004, bornes.max(axis=0) + .004
    zone = np.all((interieur.centre >= mini) & (interieur.centre <= maxi), axis=1)
    touches = {i for i, _ in interieur.arbre.overlap(exterieur.arbre) if zone[i]}
    couvertes = int(zone.sum())
    return {"triangles": len(touches), "zone": couvertes,
            "pourcentage": round(100 * len(touches) / max(1, couvertes), 3)}


def autointersections(repos: Surface, pose: Surface) -> tuple[int, int]:
    """Distingue les intersections du pan inférieur et celles des emmanchures."""
    triangles = [set(t) for t in pose.triangles]
    z = repos.centre[:, 2]
    sous_taille = z < (min(z) + .56 * (max(z) - min(z)))
    paires = [(i, j) for i, j in pose.arbre.overlap(pose.arbre)
              if i < j and triangles[i].isdisjoint(triangles[j])]
    return len(paires), sum(1 for i, j in paires if sous_taille[i] and sous_taille[j])


def deformation(repos: Surface, marche: Surface) -> float:
    """Mesure le 99e percentile de l'étirement des arêtes sous la taille du vêtement."""
    origine = np.array(repos.points)
    deforme = np.array(marche.points)
    haut = origine[:, 2].max()
    limite = origine[:, 2].min() + (haut - origine[:, 2].min()) * .60
    ids = np.array(repos.triangles)
    a, b = ids.ravel(), ids[:, (1, 2, 0)].ravel()
    selection = (origine[a, 2] < limite) & (origine[b, 2] < limite)
    repos_aretes = np.linalg.norm(origine[a] - origine[b], axis=1)
    selection &= repos_aretes > .003
    if not np.any(selection):
        return 1.
    marche_aretes = np.linalg.norm(deforme[a[selection]] - deforme[b[selection]], axis=1)
    return round(float(np.percentile(marche_aretes / repos_aretes[selection], 99)), 3)


def configurer_rendu() -> bpy.types.Object:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = LARGEUR
    scene.render.resolution_y = HAUTEUR
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = False
    ombrage = scene.display.shading
    ombrage.light = "STUDIO"
    ombrage.studiolight_rotate_z = .24
    ombrage.color_type = "TEXTURE"
    ombrage.show_shadows = True
    ombrage.show_cavity = True
    ombrage.cavity_type = "WORLD"
    ombrage.background_type = "WORLD"
    scene.world.color = (.19, .21, .25)
    camera = bpy.data.objects.new("Contrôle des vêtements", bpy.data.cameras.new("Contrôle"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    return camera


def rendu(
    camera: bpy.types.Object, angle: float, taille: float, fichier: Path
) -> np.ndarray:
    centre = Vector((0, -.025, taille / 2))
    camera.location = centre + Vector((3 * sin(angle), -3 * cos(angle), .045))
    camera.rotation_euler = (centre - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = taille * 1.11
    bpy.context.scene.render.filepath = str(fichier)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(fichier), check_existing=False)
    try:
        pixels = np.empty(LARGEUR * HAUTEUR * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        return np.rint(pixels.reshape(HAUTEUR, LARGEUR, 4)[::-1, :, :3] * 255).astype(np.uint8)
    finally:
        bpy.data.images.remove(image)


def inscrire(image: np.ndarray, texte: str, x: int, y: int) -> None:
    for i, c in enumerate(texte):
        for j, bits in enumerate(GLYPHES.get(c, "00000")):
            for k in range(3):
                if int(bits) & (4 >> k):
                    image[y + j, x + 4 * i + k] = (238, 240, 246)


def planche(tenue: str, lignes: list[tuple[str, list[np.ndarray]]]) -> None:
    marge, pied = 7, 21
    largeur = 4 * (LARGEUR + marge) + marge
    hauteur = len(lignes) * (HAUTEUR + marge + pied) + marge + 20
    image = np.empty((hauteur, largeur, 3), dtype=np.uint8)
    image[:, :] = (25, 32, 44)
    inscrire(image, tenue, marge + 2, 8)
    for j, (nom, vues) in enumerate(lignes):
        y = 20 + marge + j * (HAUTEUR + marge + pied)
        for i, vue in enumerate(vues):
            x = marge + i * (LARGEUR + marge)
            image[y:y + HAUTEUR, x:x + LARGEUR] = vue
            texte = ("face", "profil", "dos", "marche_10")[i]
            inscrire(image, texte, x + 4, y + HAUTEUR + 4)
        inscrire(image, nom, marge + 4, y + HAUTEUR + 12)
    for niveaux in (255, 252, 248, 240, 224):
        contenu = encoder_png(largeur, hauteur, 3, (image & np.uint8(niveaux)).tobytes())
        if len(contenu) <= 500_000:
            break
    else:
        raise ValueError(f"La planche {tenue} dépasse 500 Ko.")
    SORTIE_PLANCHES.mkdir(parents=True, exist_ok=True)
    (SORTIE_PLANCHES / f"{tenue}.png").write_bytes(contenu)


def examiner(
    corps: bpy.types.Object, rig: bpy.types.Object, vetements: list[bpy.types.Object],
    longues: set[str],
) -> dict:
    action(rig, "Respiration_Studio", 1)
    corps_repos = Surface.evaluer(corps)
    surfaces = {v.name: Surface.evaluer(v) for v in vetements}
    peau = {nom: traversage(corps_repos, surface) for nom, surface in surfaces.items()}
    entre = {f"{a.name}/{b.name}": traversage(surfaces[b.name], surfaces[a.name])
             for i, a in enumerate(vetements) for b in vetements[i + 1:]}
    marche = {}
    for frame in ANIM_MARCHE:
        action(rig, "Marche_4D", frame)
        corps_marche = Surface.evaluer(corps)
        poses = {v.name: Surface.evaluer(v) for v in vetements}
        contacts_peau = {nom: traversage(corps_marche, pose) for nom, pose in poses.items()}
        contacts_vetements = {
            f"{a.name}/{b.name}": traversage(poses[b.name], poses[a.name])
            for i, a in enumerate(vetements) for b in vetements[i + 1:]
        }
        pans = {}
        for vetement in vetements:
            if vetement.name in longues:
                surface = poses[vetement.name]
                repos = surfaces[vetement.name]
                total, pan = autointersections(repos, surface)
                pans[vetement.name] = {
                    "autointersections": total,
                    "autointersections_pan": pan,
                    "etirement_p99": deformation(repos, surface),
                }
        marche[frame] = {"pans": pans, "peau": contacts_peau,
                         "entre_vetements": contacts_vetements}
    return {"peau": peau, "entre_vetements": entre, "marche": marche}


def verifier(tenue: str, manifeste: dict, etat: Path, sans_rendu: bool) -> dict:
    lignes, resultats = [], {}
    longues = {id_ for id_, entree in manifeste.items() if entree.get("pan_long")}
    for genre, pieces in configurations(tenue, manifeste).items():
        for nom, config in morphologies(genre):
            corps, rig, vetements = avatar(config, pieces)
            mesures = examiner(corps, rig, vetements, longues)
            cle = f"{genre}_{nom}"
            resultats[cle] = mesures
            contacts = mesures["peau"] | mesures["entre_vetements"]
            taux = {n: v["pourcentage"] for n, v in contacts.items()}
            replis = sum(
                coupe["autointersections_pan"] for image in mesures["marche"].values()
                for coupe in image["pans"].values()
            )
            print(f"{tenue}/{cle} : {taux}, replis du pan pendant la marche : {replis}", flush=True)
            if not sans_rendu:
                camera = configurer_rendu()
                action(rig, "Respiration_Studio", 1)
                taille = max(p.z for p in Surface.evaluer(corps).points)
                vues = [rendu(camera, angle, taille, etat / "vue.png") for angle in (0, pi / 2, pi)]
                action(rig, "Marche_4D", 10)
                vues.append(rendu(camera, 0, taille, etat / "vue.png"))
                lignes.append((cle.lower(), vues))
    if lignes:
        planche(tenue, lignes)
    return resultats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="identifiant de tenue")
    parser.add_argument("--sans-rendu", action="store_true", help="mesures seules")
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    manifeste = json.loads((SORTIE / "vetements.json").read_text(encoding="utf-8"))
    tenues = list(dict.fromkeys(entree["tenue"] for entree in manifeste.values()))
    if options.only:
        if options.only not in tenues:
            parser.error(f"Tenue absente du manifeste : {options.only}")
        tenues = [options.only]
    ETAT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=ETAT) as dossier:
        donnees_personnelles = activer_mpfb(dossier)
        emplacement = service("locationservice", "LocationService")
        donnees_privees = emplacement.get_user_data
        # Les accessoires de base restent disponibles en lecture seule.
        with patch.object(emplacement, "get_user_data", side_effect=lambda nom=None: (
            str(donnees_personnelles / nom) if nom else str(donnees_personnelles))
                if donnees_personnelles.is_dir() else donnees_privees(nom)):
            resultats = {
                t: verifier(t, manifeste, Path(dossier), options.sans_rendu) for t in tenues
            }
    fichier_mesures = f"mesures_{options.only}.json" if options.only else "mesures.json"
    (ETAT / fichier_mesures).write_text(
        json.dumps(resultats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    erreurs = []
    for tenue, morphos in resultats.items():
        for nom, mesures in morphos.items():
            poses = (*mesures["peau"].values(), *mesures["entre_vetements"].values())
            if any(pose["pourcentage"] >= 1 for pose in poses):
                erreurs.append(f"{tenue}/{nom} : traversées au repos ≥ 1 %")
            if any(coupe["autointersections_pan"] > 0
                   for image in mesures["marche"].values() for coupe in image["pans"].values()):
                erreurs.append(f"{tenue}/{nom} : repli du pan inférieur pendant la marche")
    if erreurs:
        raise RuntimeError("\n".join(erreurs))


if __name__ == "__main__":
    main()

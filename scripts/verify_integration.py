"""Contrôle les 18 variantes de tenues, leurs teintes et leurs exports dans Blender 4.2."""

from __future__ import annotations

import argparse
import io
import json
import os
import struct
import sys
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from core.exporter import export_avatar
from core.generator import build_avatar
from core.mpfb_background import activer_mpfb
from core.outfit_colors import DIFFUSE, MASQUE, appliquer_teintes, textures_exportables
from core.outfits import OUTFITS_DIR, TENUES_MBOA, couleurs_defaut
from core.presets_manager import load_preset
from core.schema import ExportConfig, GenderPresentation, HairStyleId, OutfitConfig
from core.skin import skin_rgba
from scripts import verify_clothes as vue
from scripts.textures_builder import encoder_png
from web_app import server

SORTIE = RACINE / "dist" / "integration"
APERCU = RACINE / "docs" / "references_tenues" / "apercu_integration.png"
LARGEUR, HAUTEUR = 136, 202
PRESETS = ("personnage_b", "personnage_a")
NOMS_COURTS = ("boubou", "kaba-pagne", "sandja", "toghu", "obom", "ndop", "mayafi", "wax", "bamoun")


def verifier_export(fichier: Path, attendus: set[str]) -> None:
    contenu = fichier.read_bytes()
    if fichier.suffix == ".glb":
        signature, version, longueur, taille, type_bloc = struct.unpack_from("<4sIIII", contenu)
        assert (signature, version, longueur, type_bloc) == (b"glTF", 2, len(contenu), 0x4E4F534A)
        modele = json.loads(contenu[20:20 + taille])
        noeuds = {noeud.get("name"): noeud for noeud in modele["nodes"]}
        assert attendus <= noeuds.keys(), (fichier, attendus - noeuds.keys())
        for nom in attendus:
            if not nom.startswith("Outfit_mboa_"):
                continue
            primitives = modele["meshes"][noeuds[nom]["mesh"]]["primitives"]
            for primitive in primitives:
                mat = modele["materials"][primitive["material"]]["pbrMetallicRoughness"]
                image = modele["textures"][mat["baseColorTexture"]["index"]]["source"]
                assert "bufferView" in modele["images"][image], (fichier, nom)
    elif fichier.suffix == ".obj":
        objets = {ligne[2:].decode() for ligne in contenu.splitlines() if ligne.startswith(b"o ")}
        assert attendus <= objets, (fichier, attendus - objets)
    else:
        assert contenu.startswith(b"Kaydara FBX Binary")
        assert all(nom.encode() in contenu for nom in attendus), (fichier, attendus)


def activer_diffuses(vetements: list, exporter: bool = False) -> None:
    for objet in vetements:
        arbre = objet.active_material.node_tree
        if exporter:
            bsdf = next(noeud for noeud in arbre.nodes if noeud.type == "BSDF_PRINCIPLED")
            arbre.nodes.active = bsdf.inputs["Base Color"].links[0].from_node
        else:
            arbre.nodes.active = arbre.nodes[DIFFUSE]


def variation_image(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.abs(a.astype(np.float32) - b).mean())


def verifier_cas(style, colonne: int, tenue, dossier: Path) -> tuple:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)

    preset = load_preset(PRESETS[colonne])
    genre = (GenderPresentation.MASCULINE, GenderPresentation.FEMININE)[colonne]
    defauts = couleurs_defaut(style, genre)
    config = replace(
        preset, name=f"{style.value}_{genre.value}", gender_presentation=genre,
        hair=replace(preset.hair, style=HairStyleId.AFRO_SHORT),
        outfit=OutfitConfig(style, *defauts),
    )
    journal = io.StringIO()
    with redirect_stdout(journal):
        corps = build_avatar(config)
    messages = journal.getvalue()
    attendus = {f"Outfit_{piece}" for piece in tenue.pieces}
    objets = {o.name for o in bpy.context.scene.objects if o.name.startswith("Outfit_")}
    assert objets == attendus, (config.name, objets)
    assert "[WARN] Tenue" not in messages, messages
    chaussures = bpy.data.objects.get("Mboa_Sneakers")
    assert chaussures is not None and not chaussures.hide_render, config.name
    voile = "mboa_voile_mayafi" in tenue.pieces
    assert (bpy.data.objects.get("Hair_Active") is None) == voile, config.name
    assert ("Coiffure masquée" in messages) == voile, messages
    vetements = [bpy.data.objects[f"Outfit_{piece}"] for piece in tenue.pieces]
    for objet in vetements:
        assert not objet.hide_render and MASQUE not in objet.active_material.node_tree.nodes
    for mat in corps.data.materials:
        mat.diffuse_color = skin_rgba(config.skin.melanin, config.skin.undertone)
    vue.action(corps.parent, "Respiration_Studio", 1)
    hauteur = max(p.z for p in vue.Surface.evaluer(corps).points)
    camera = vue.configurer_rendu()
    bpy.context.scene.display.render_aa = "FXAA"
    fichier = dossier / "rendu.png"
    activer_diffuses(vetements)
    original = vue.rendu(camera, 0, hauteur, fichier)
    with textures_exportables(vetements):
        activer_diffuses(vetements, exporter=True)
        defaut = vue.rendu(camera, 0, hauteur, fichier)
    assert variation_image(original, defaut) < .05, config.name

    # Le rendu de contrôle utilise les mêmes textures que les exporteurs.
    for piece, objet in zip(tenue.pieces, vetements, strict=True):
        chemin = OUTFITS_DIR / "clothes" / piece / f"{piece}_masque.png"
        appliquer_teintes(objet, chemin, ("#14F08D", defauts[1]), defauts)
    canaux_rouges = []
    for objet in vetements:
        masque = objet.active_material.node_tree.nodes[MASQUE].image
        pixels = np.empty(len(masque.pixels), dtype=np.float32)
        masque.pixels.foreach_get(pixels)
        canaux_rouges.append(pixels[::4].max())
    with textures_exportables(vetements):
        activer_diffuses(vetements, exporter=True)
        teinte = vue.rendu(camera, 0, hauteur, fichier)
    ecart = variation_image(defaut, teinte)
    assert (ecart > .04) == (max(canaux_rouges) > 0), (config.name, ecart, canaux_rouges)

    attendus.add("Mboa_Sneakers")
    # Le contrôle des maillages ne nécessite pas de rééchantillonner les animations.
    corps.parent.animation_data_clear()
    options = ExportConfig(formats=["fbx", "obj", "gltf"], output_dir=str(SORTIE / "formats"))
    for chemin in export_avatar(config, options):
        verifier_export(chemin, attendus)
    print(f"{config.name} | {', '.join(tenue.pieces)} + {tenue.chaussures} | Δ couleur {ecart:.3f}",
          flush=True)
    return defaut, ecart


def enregistrer_planche(cases: list[np.ndarray]) -> None:
    marge, pied = 6, 17
    largeur, hauteur = 6 * (LARGEUR + marge) + marge, 3 * (HAUTEUR + pied + marge) + marge
    planche = np.full((hauteur, largeur, 3), (25, 32, 44), dtype=np.uint8)
    for i, case in enumerate(cases):
        x = marge + i % 6 * (LARGEUR + marge)
        y = marge + i // 6 * (HAUTEUR + pied + marge)
        planche[y:y + HAUTEUR, x:x + LARGEUR] = case
        texte = f"{NOMS_COURTS[i // 2]}  {('H', 'F')[i % 2]}"
        vue.inscrire(planche, texte.lower(), x + 5, y + HAUTEUR + 5)
    for niveaux in (255, 252, 248, 240):
        contenu = encoder_png(largeur, hauteur, 3, (planche & np.uint8(niveaux)).tobytes())
        if len(contenu) <= 600_000:
            APERCU.write_bytes(contenu)
            return
    raise ValueError("La planche d'intégration dépasse 600 Ko.")


def verifier_web() -> None:
    os.environ["BLENDER_PATH"] = bpy.app.binary_path
    server.EXPORTS_DIR = SORTIE
    for nom in ("personnage_b", "preset_17_pagne_mayafi"):
        config = load_preset(nom)
        tenue = TENUES_MBOA[config.outfit.style][
            config.gender_presentation == GenderPresentation.FEMININE
        ]
        attendus = {f"Outfit_{piece}" for piece in tenue.pieces} | {"Mboa_Sneakers"}
        for fichier in server._run_blender_generate(config, "integration"):
            verifier_export(fichier, attendus)
            print(f"Export web vérifié : {fichier.name}", flush=True)


def main() -> None:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--sans-web", action="store_true")
    options = analyseur.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    SORTIE.mkdir(parents=True, exist_ok=True)
    vue.LARGEUR, vue.HAUTEUR = LARGEUR, HAUTEUR
    cases = []
    resultats = {}
    with TemporaryDirectory(dir=SORTIE) as temporaire:
        dossier = Path(temporaire)
        if not activer_mpfb(dossier / "blender"):
            raise RuntimeError("Le contrôle nécessite MPFB 2 et son pack de base.")
        for style, variantes in TENUES_MBOA.items():
            resultats[style.value] = []
            for colonne, tenue in enumerate(variantes):
                case, ecart = verifier_cas(style, colonne, tenue, dossier)
                cases.append(case)
                resultats[style.value].append({"pieces": tenue.pieces, "chaussures": tenue.chaussures,
                                              "ecart_couleur": round(ecart, 4)})
        (SORTIE / "resultats.json").write_text(json.dumps(resultats, indent=2), encoding="utf-8")
        enregistrer_planche(cases)
        if not options.sans_web:
            verifier_web()


if __name__ == "__main__":
    main()

"""Recoloration par masque et préparation de textures lisibles par les exporteurs."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from shutil import copyfile
from typing import Any

DIFFUSE = "diffuseTexture"
MASQUE = "Masque de teinte Mboa"
TEINTES = ("Teinte principale Mboa", "Teinte secondaire Mboa")
LUMINANCE = (0.2126, 0.7152, 0.0722)


def appliquer_teintes(
    objet: Any, chemin: Path, couleurs: tuple[str, str], defauts: tuple[str, str]
) -> None:
    import bpy

    arbre = objet.active_material.node_tree
    base = arbre.nodes.get(DIFFUSE)
    bsdf = next(n for n in arbre.nodes if n.type == "BSDF_PRINCIPLED")
    if base is None or base.image is None:
        raise RuntimeError(f"Texture diffuse MakeSkin absente pour {objet.name}.")
    choix = [hex_.upper() != defaut for hex_, defaut in zip(couleurs, defauts, strict=True)]
    if not any(choix):
        return

    image = arbre.nodes.new("ShaderNodeTexImage")
    image.name = MASQUE
    image.image = bpy.data.images.load(str(chemin), check_existing=True)
    image.image.colorspace_settings.name = "Non-Color"
    image.location = (-850, -450)
    image.interpolation = base.interpolation
    image.extension = base.extension
    if base.inputs["Vector"].is_linked:
        arbre.links.new(base.inputs["Vector"].links[0].from_socket, image.inputs["Vector"])
    separer = arbre.nodes.new("ShaderNodeSeparateColor")
    separer.location = (-625, -450)
    arbre.links.new(image.outputs["Color"], separer.inputs["Color"])

    entree = bsdf.inputs["Base Color"]
    source = entree.links[0].from_socket if entree.is_linked else base.outputs["Color"]
    gris = arbre.nodes.new("ShaderNodeRGBToBW")
    gris.location = (-625, -195)
    arbre.links.new(source, gris.inputs["Color"])
    sortie = source
    for i, (hex_, changer) in enumerate(zip(couleurs, choix, strict=True)):
        if not changer:
            continue
        rampe = arbre.nodes.new("ShaderNodeValToRGB")
        rampe.name = TEINTES[i]
        rampe.location = (-400, -250 - 235 * i)
        colorer_rampe(rampe, couleur_lineaire(hex_))
        arbre.links.new(gris.outputs[0], rampe.inputs[0])
        mix = arbre.nodes.new("ShaderNodeMixRGB")
        mix.location = (-105 + 160 * i, -195)
        facteur = separer.outputs[i]
        if i == 0 and choix[1]:
            # Compense le second mélange pour que les contributions soient R, G et B.
            complement = arbre.nodes.new("ShaderNodeMath")
            complement.operation = "SUBTRACT"
            complement.location = (-400, -715)
            complement.inputs[0].default_value = 1
            arbre.links.new(separer.outputs[1], complement.inputs[1])
            quotient = arbre.nodes.new("ShaderNodeMath")
            quotient.operation = "DIVIDE"
            quotient.use_clamp = True
            quotient.location = (-210, -715)
            arbre.links.new(facteur, quotient.inputs[0])
            arbre.links.new(complement.outputs[0], quotient.inputs[1])
            facteur = quotient.outputs[0]
        arbre.links.new(facteur, mix.inputs[0])
        arbre.links.new(sortie, mix.inputs[1])
        arbre.links.new(rampe.outputs["Color"], mix.inputs[2])
        sortie = mix.outputs[0]
    arbre.links.new(sortie, entree)


def couleur_lineaire(hexa: str) -> tuple[float, float, float]:
    valeurs = (int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return tuple(v / 12.92 if v <= 0.04045 else ((v + .055) / 1.055) ** 2.4 for v in valeurs)


def colorer_rampe(noeud: Any, couleur: tuple[float, float, float]) -> None:
    """Place la teinte entre le noir et le blanc à sa luminance physique."""
    elements = noeud.color_ramp.elements
    elements[0].color = (0, 0, 0, 1)
    elements[1].color = (1, 1, 1, 1)
    milieu = sum(c * poids for c, poids in zip(couleur, LUMINANCE, strict=True))
    if 0 < milieu < 1:
        elements.new(milieu).color = (*couleur, 1)


def _composer_image(bpy: Any, arbre: Any, diffuse: Any) -> Any:
    import numpy as np  # Fourni avec Blender.

    masque = arbre.nodes[MASQUE].image
    largeur, hauteur = diffuse.size
    if tuple(masque.size) != tuple(diffuse.size):
        raise ValueError(f"Le masque {masque.name} ne correspond pas à la texture diffuse.")
    original = np.empty((largeur * hauteur, 4), dtype=np.float32)
    poids = np.empty_like(original)
    diffuse.pixels.foreach_get(original.ravel())
    masque.pixels.foreach_get(poids.ravel())
    rgb = original[:, :3]
    if not diffuse.is_float and diffuse.colorspace_settings.name == "sRGB":
        rgb = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    lumiere = rgb @ np.array(LUMINANCE, dtype=np.float32)
    resultat = rgb.copy()
    for i, nom in enumerate(TEINTES):
        noeud = arbre.nodes.get(nom)
        if noeud is None:
            continue
        elements = list(noeud.color_ramp.elements)
        teinte = np.stack([np.interp(lumiere, [b.position for b in elements],
                                    [b.color[c] for b in elements]) for c in range(3)], axis=1)
        resultat += poids[:, i:i + 1] * (teinte - rgb)
    resultat = np.clip(resultat, 0, 1)
    original[:, :3] = np.where(resultat <= .0031308, resultat * 12.92,
                               1.055 * resultat ** (1 / 2.4) - .055)
    image = bpy.data.images.new(f"{diffuse.name.rsplit('.', 1)[0]}_teinte", largeur, hauteur)
    image.pixels.foreach_set(original.ravel())
    # Un nom de fichier propre a chaque image : l'exporteur FBX range les textures embarquees
    # par chemin, et deux images sans chemin se confondaient (le pantalon prenait la tunique).
    image.filepath_raw = f"//{image.name}.png"
    image.file_format = "PNG"
    image.pack()
    return image


@contextmanager
def textures_exportables(objets: list, dossier_obj: Path | None = None) -> Iterator[None]:
    """Présente la texture diffuse au format image pendant les exports FBX, OBJ et GLB."""
    objets = [objet for objet in objets if objet.name.startswith("Outfit_mboa_")]
    if not objets:
        # Aucun vêtement mboa_* : rien à préparer (et pas besoin de Blender, utile aux tests).
        yield
        return
    import bpy

    modifications = []
    traites = set()
    try:
        for objet in objets:
            mat = objet.active_material
            if mat is None or mat in traites:
                continue
            traites.add(mat)
            arbre = mat.node_tree
            diffuse = arbre.nodes.get(DIFFUSE)
            if diffuse is None or diffuse.image is None:
                continue
            bsdf = next(n for n in arbre.nodes if n.type == "BSDF_PRINCIPLED")
            entree = bsdf.inputs["Base Color"]
            source = entree.links[0].from_socket if entree.is_linked else None
            noeud = diffuse
            personnalisee = MASQUE in arbre.nodes
            nouvelle = _composer_image(bpy, arbre, diffuse.image) if personnalisee else None
            if dossier_obj is not None:
                image = nouvelle or diffuse.image
                suffixe = "_teinte" if personnalisee else ""
                chemin = dossier_obj / f"{objet.name}{suffixe}.png"
                chemin.parent.mkdir(parents=True, exist_ok=True)
                try:
                    if image.packed_file:
                        chemin.write_bytes(image.packed_file.data)
                    else:
                        copyfile(bpy.path.abspath(image.filepath), chemin)
                finally:
                    if nouvelle is not None:
                        bpy.data.images.remove(nouvelle)
                nouvelle = bpy.data.images.load(str(chemin), check_existing=False)
            if nouvelle is not None:
                noeud = arbre.nodes.new("ShaderNodeTexImage")
                noeud.image = nouvelle
                if diffuse.inputs["Vector"].is_linked:
                    arbre.links.new(diffuse.inputs["Vector"].links[0].from_socket,
                                    noeud.inputs["Vector"])
            modifications.append((arbre, entree, source, noeud, nouvelle))
            arbre.links.new(noeud.outputs["Color"], entree)
        yield
    finally:
        for arbre, entree, source, noeud, nouvelle in reversed(modifications):
            arbre.links.remove(entree.links[0])
            if source is not None:
                arbre.links.new(source, entree)
            if nouvelle is not None:
                arbre.nodes.remove(noeud)
                bpy.data.images.remove(nouvelle)

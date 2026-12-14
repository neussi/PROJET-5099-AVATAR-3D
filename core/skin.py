"""Shader de carnation continue : melanine + sous-ton."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None

LIGHT_SKIN = (0.76, 0.56, 0.42)
DARK_SKIN = (0.06, 0.03, 0.02)
# Variation relative par canal : une peau foncee reste brune, sans virer au bleu.
UNDERTONE_GAIN = (0.12, 0.0, -0.15)
MIN_CHANNEL = 0.01


def skin_rgba(melanin: float, undertone: float) -> tuple[float, float, float, float]:
    """Couleur de peau lineaire, identique a celle calculee par les noeuds."""
    t = max(0.0, min(1.0, melanin))
    r, g, b = (
        max(MIN_CHANNEL, min(1.0, (light + (dark - light) * t) * (1.0 + undertone * gain)))
        for light, dark, gain in zip(LIGHT_SKIN, DARK_SKIN, UNDERTONE_GAIN)
    )
    return (r, g, b, 1.0)


def _node(tree: Any, name: str, node_type: str) -> Any:
    node = tree.nodes.get(name)
    if node is None:
        node = tree.nodes.new(node_type)
        node.name = node.label = name
    return node


def ensure_skin_nodes(mat: Any) -> None:
    """Cree ou repare le graphe melanine + sous-ton -> Base Color (idempotent)."""
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return

    first_setup = tree.nodes.get("Mboa_Skin_Color") is None
    melanin = _node(tree, "Mboa_Melanin", "ShaderNodeValue")
    undertone = _node(tree, "Mboa_Undertone", "ShaderNodeValue")

    # Supprime l'ancien degrade et son mix, qui n'etaient relies a aucune couleur.
    for link in list(melanin.outputs["Value"].links):
        old = link.to_node
        if old.type == "VALTORGB" and old.name != "Mboa_Skin_Ramp":
            for out in list(old.outputs["Color"].links):
                if out.to_node.type == "MIX":
                    tree.nodes.remove(out.to_node)
            tree.nodes.remove(old)

    ramp = _node(tree, "Mboa_Skin_Ramp", "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*LIGHT_SKIN, 1.0)
    ramp.color_ramp.elements[1].color = (*DARK_SKIN, 1.0)

    tone = _node(tree, "Mboa_Skin_Tone", "ShaderNodeVectorMath")
    tone.operation = "SCALE"
    tone.inputs[0].default_value = UNDERTONE_GAIN

    add = _node(tree, "Mboa_Skin_Gain", "ShaderNodeVectorMath")
    add.operation = "ADD"
    add.inputs[0].default_value = (1.0, 1.0, 1.0)

    apply = _node(tree, "Mboa_Skin_Apply", "ShaderNodeVectorMath")
    apply.operation = "MULTIPLY"

    color = _node(tree, "Mboa_Skin_Color", "ShaderNodeVectorMath")
    color.operation = "MAXIMUM"
    color.inputs[1].default_value = (MIN_CHANNEL,) * 3

    tree.links.new(melanin.outputs["Value"], ramp.inputs["Fac"])
    tree.links.new(undertone.outputs["Value"], tone.inputs["Scale"])
    tree.links.new(tone.outputs["Vector"], add.inputs[1])
    tree.links.new(ramp.outputs["Color"], apply.inputs[0])
    tree.links.new(add.outputs["Vector"], apply.inputs[1])
    tree.links.new(apply.outputs["Vector"], color.inputs[0])
    tree.links.new(color.outputs["Vector"], bsdf.inputs["Base Color"])

    # Seulement a la creation, pour conserver les retouches manuelles.
    if first_setup and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.22
        bsdf.inputs["Subsurface Scale"].default_value = 0.05


@contextmanager
def flat_skin_materials() -> Iterator[None]:
    """Remplace temporairement les noeuds par une couleur fixe pendant un export.

    Les exporteurs glTF/FBX/OBJ ne savent pas lire un graphe de calcul.
    """
    restore = []
    try:
        for mat in bpy.data.materials if bpy else []:
            tree = mat.node_tree if mat.use_nodes else None
            color = tree.nodes.get("Mboa_Skin_Color") if tree else None
            if color is None:
                continue
            rgba = skin_rgba(
                tree.nodes["Mboa_Melanin"].outputs["Value"].default_value,
                tree.nodes["Mboa_Undertone"].outputs["Value"].default_value,
            )
            for link in list(color.outputs["Vector"].links):
                socket = link.to_socket
                tree.links.remove(link)
                socket.default_value = rgba
                restore.append((tree, color.outputs["Vector"], socket))
        yield
    finally:
        for tree, source, socket in restore:
            tree.links.new(source, socket)

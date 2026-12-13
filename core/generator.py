"""Moteur de generation 3D dans Blender a partir d'une configuration AvatarConfig."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.schema import AvatarConfig

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None


def _require_blender() -> Any:
    if bpy is None:
        raise RuntimeError(
            "Ce module doit etre execute depuis l'environnement Python interne de Blender 4.x."
        )
    return bpy


def apply_morphology(body_obj: Any, config: AvatarConfig) -> None:
    """Applique les shape keys morphologiques et faciaux au maillage de base."""
    if not body_obj or not getattr(body_obj, "data", None):
        return
    shape_keys = getattr(body_obj.data, "shape_keys", None)
    if not shape_keys:
        return

    mapping = {
        "body_weight": config.morphology.body_weight,
        "muscularity": config.morphology.muscularity,
        "shoulder_width": config.morphology.shoulder_width,
        "hip_width": config.morphology.hip_width,
        "face_roundness": config.facial_traits.face_roundness,
        "jaw_width": config.facial_traits.jaw_width,
        "cheekbone_height": config.facial_traits.cheekbone_height,
        "nose_width": config.facial_traits.nose_width,
        "nose_bridge": config.facial_traits.nose_bridge,
        "lip_fullness": config.facial_traits.lip_fullness,
        "eye_size": config.facial_traits.eye_size,
    }
    for key_name, value in mapping.items():
        if key_name in shape_keys.key_blocks:
            shape_keys.key_blocks[key_name].value = float(value)

    scale = config.morphology.height_scale
    body_obj.scale = (scale, scale, scale)


def apply_skin_shader(body_obj: Any, config: AvatarConfig) -> None:
    """Met a jour les parametres continus du shader de carnation."""
    if not body_obj or not getattr(body_obj, "active_material", None):
        return
    mat = body_obj.active_material
    if not mat.use_nodes or not mat.node_tree:
        return

    for node in mat.node_tree.nodes:
        if node.name == "Mboa_Melanin" and "Value" in node.outputs:
            node.outputs["Value"].default_value = config.skin.melanin
        elif node.name == "Mboa_Undertone" and "Value" in node.outputs:
            node.outputs["Value"].default_value = config.skin.undertone


def build_avatar(config: AvatarConfig, base_blend_path: str | Path | None = None) -> Any:
    """Construit ou met a jour l'avatar dans la scene Blender active."""
    blender = _require_blender()
    if base_blend_path is not None:
        blend_file = Path(base_blend_path)
        if blend_file.exists():
            blender.ops.wm.open_mainfile(filepath=str(blend_file))

    body_obj = blender.data.objects.get("Mboa_Base_Body")
    if body_obj is None:
        raise ValueError("Objet 'Mboa_Base_Body' introuvable dans la scene Blender.")

    apply_morphology(body_obj, config)
    apply_skin_shader(body_obj, config)
    return body_obj

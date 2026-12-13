"""Moteur de generation 3D dans Blender a partir d'une configuration AvatarConfig."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.rigging import transfer_weights_to_outfit
from core.schema import AvatarConfig, HairStyleId, OutfitStyleId

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None

HAIR_OBJECT_MAP = {
    HairStyleId.SHAVED: None,
    HairStyleId.AFRO_SHORT: "Hair_Afro_Short",
    HairStyleId.AFRO_LONG: "Hair_Afro_Long",
    HairStyleId.BRAIDS_SHORT: "Hair_Braids_Short",
    HairStyleId.BRAIDS_LONG: "Hair_Braids_Long",
    HairStyleId.LOCKS_SHORT: "Hair_Locks_Short",
    HairStyleId.LOCKS_LONG: "Hair_Locks_Long",
    HairStyleId.SHORT_FADE: "Hair_Short_Fade",
}

OUTFIT_OBJECT_MAP = {
    OutfitStyleId.CONTEMPORARY_CASUAL: "Outfit_Contemporary_Casual",
    OutfitStyleId.CONTEMPORARY_URBAN: "Outfit_Contemporary_Urban",
    OutfitStyleId.CONTEMPORARY_SPORT: "Outfit_Contemporary_Sport",
    OutfitStyleId.TRADITIONAL_BOUBOU: "Outfit_Traditional_Boubou",
    OutfitStyleId.TRADITIONAL_PAGNE: "Outfit_Traditional_Pagne",
}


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

    age_elder = max(0.0, min(1.0, (config.age - 45) / 35.0))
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
        "age_elder": age_elder,
    }
    for key_name, value in mapping.items():
        if key_name in shape_keys.key_blocks:
            shape_keys.key_blocks[key_name].value = float(value)

    scale = config.morphology.height_scale
    armature_obj = bpy.data.objects.get("Mboa_Armature_Mixamo") if bpy else None
    if armature_obj is not None:
        armature_obj.scale = (scale, scale, scale)
        body_obj.scale = (1.0, 1.0, 1.0)
    else:
        body_obj.scale = (scale, scale, scale)


def _melanin_to_rgba(melanin: float, undertone: float) -> tuple[float, float, float, float]:
    """Calcule une couleur de peau PBR lineaire compatible glTF et Eevee/Cycles."""
    t = max(0.0, min(1.0, melanin))
    light = (0.76, 0.56, 0.42)
    dark = (0.06, 0.03, 0.02)
    r = light[0] + (dark[0] - light[0]) * t + undertone * 0.05
    g = light[1] + (dark[1] - light[1]) * t + undertone * 0.02
    b = light[2] + (dark[2] - light[2]) * t - undertone * 0.03
    return (
        max(0.01, min(1.0, r)),
        max(0.01, min(1.0, g)),
        max(0.01, min(1.0, b)),
        1.0,
    )


def apply_skin_shader(body_obj: Any, config: AvatarConfig) -> None:
    """Met a jour les parametres continus du shader de carnation (Blender + glTF)."""
    if not body_obj or not getattr(body_obj, "active_material", None):
        return
    mat = body_obj.active_material
    if not mat.use_nodes or not mat.node_tree:
        return

    skin_rgba = _melanin_to_rgba(config.skin.melanin, config.skin.undertone)
    for node in mat.node_tree.nodes:
        if node.name == "Mboa_Melanin" and "Value" in node.outputs:
            node.outputs["Value"].default_value = config.skin.melanin
        elif node.name == "Mboa_Undertone" and "Value" in node.outputs:
            node.outputs["Value"].default_value = config.skin.undertone
        elif node.type == "BSDF_PRINCIPLED":
            if "Base Color" in node.inputs:
                node.inputs["Base Color"].default_value = skin_rgba
            if "Roughness" in node.inputs:
                node.inputs["Roughness"].default_value = config.skin.roughness


def _hex_to_rgba(hex_str: str) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    if len(h) != 6:
        return (0.15, 0.30, 0.50, 1.0)
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)


def _apply_outfit_color(outfit_obj: Any, config: AvatarConfig) -> None:
    if not outfit_obj or not getattr(outfit_obj, "active_material", None):
        return
    mat = outfit_obj.active_material
    if not mat.use_nodes or not mat.node_tree:
        return
    if config.outfit.primary_color_hex != "#2B4C7E":
        rgba = _hex_to_rgba(config.outfit.primary_color_hex)
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED" and "Base Color" in node.inputs:
                node.inputs["Base Color"].default_value = rgba
            elif node.type == "VALTORGB" and len(node.color_ramp.elements) > 0:
                node.color_ramp.elements[0].color = rgba


def _toggle_modular_assets(
    blender: Any,
    asset_map: dict,
    selected_key: object,
    body_obj: Any,
    armature_obj: Any,
    config: AvatarConfig | None = None,
) -> None:
    """Affiche uniquement l'asset modulaire choisi et transfere les poids si besoin."""
    target_name = asset_map.get(selected_key)
    for obj_name in asset_map.values():
        if obj_name is None:
            continue
        obj = blender.data.objects.get(obj_name)
        if obj is None:
            continue
        is_selected = obj_name == target_name
        obj.hide_viewport = not is_selected
        obj.hide_render = not is_selected
        mask_mod = body_obj.modifiers.get(f"Mask_{obj_name}") if body_obj else None
        if mask_mod is not None:
            mask_mod.show_viewport = is_selected
            mask_mod.show_render = is_selected
        if is_selected and armature_obj is not None and "Armature" not in obj.modifiers:
            transfer_weights_to_outfit(body_obj, obj, armature_obj)
        if is_selected and obj_name.startswith("Outfit_"):
            _apply_outfit_color(obj, config)


def build_avatar(config: AvatarConfig, base_blend_path: str | Path | None = None) -> Any:
    """Construit ou met a jour l'avatar complet dans la scene Blender active."""
    blender = _require_blender()
    if base_blend_path is not None:
        blend_file = Path(base_blend_path)
        if blend_file.exists():
            blender.ops.wm.open_mainfile(filepath=str(blend_file))

    body_obj = blender.data.objects.get("Mboa_Base_Body")
    if body_obj is None:
        raise ValueError("Objet 'Mboa_Base_Body' introuvable dans la scene Blender.")

    armature_obj = blender.data.objects.get("Mboa_Armature_Mixamo")

    apply_morphology(body_obj, config)
    apply_skin_shader(body_obj, config)
    _toggle_modular_assets(blender, HAIR_OBJECT_MAP, config.hair.style, body_obj, armature_obj, config)
    _toggle_modular_assets(blender, OUTFIT_OBJECT_MAP, config.outfit.style, body_obj, armature_obj, config)

    glasses = blender.data.objects.get("Acc_Glasses")
    if glasses is not None:
        show_glasses = "lunettes" in config.outfit.accessories
        glasses.hide_viewport = not show_glasses
        glasses.hide_render = not show_glasses

    # Reajuster les vetements, chaussures et yeux sur la morphologie courante si MPFB2 est actif
    try:
        from bl_ext.user_default.mpfb.services.humanservice import HumanService  # type: ignore
        for obj in blender.data.objects:
            if not obj.hide_render and obj != body_obj and obj.type == "MESH":
                if "mpfb_clothes" in obj or obj.name.startswith(("Outfit_", "Mboa_Eyes", "Mboa_Eyebrows", "Mboa_Sneakers")):
                    try:
                        HumanService.refit(obj)
                    except Exception:
                        pass
    except ImportError:
        pass

    return body_obj

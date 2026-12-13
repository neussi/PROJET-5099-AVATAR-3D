"""Script Blender headless pour generer assets/base/base_humanoid.blend avec de vrais assets CC0 MPFB2.

Usage :
    blender --background --python scripts/build_base_assets.py
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore
from mathutils import Vector  # type: ignore

from bl_ext.user_default.mpfb.services.humanservice import HumanService  # type: ignore
from bl_ext.user_default.mpfb.services.locationservice import LocationService  # type: ignore
from bl_ext.user_default.mpfb.services.targetservice import TargetService  # type: ignore
from scripts.assets_builder import (
    _create_boubou_material,
    _create_hair_material,
    _create_wax_pagne_material,
    _simple_material,
    create_skin_material,
)

MPFB_DATA = Path.home() / ".config/blender/4.2/extensions/.user/user_default/mpfb/data"

TARGET_MAP = {
    "body_weight": "macrodetails/universal-female-young-averagemuscle-maxweight.target.gz",
    "muscularity": "macrodetails/universal-male-young-maxmuscle-averageweight.target.gz",
    "shoulder_width": "torso/measure-shoulder-dist-incr.target.gz",
    "hip_width": "hip/hip-scale-horiz-incr.target.gz",
    "face_roundness": "head/head-round.target.gz",
    "jaw_width": "chin/chin-width-incr.target.gz",
    "nose_width": "nose/nose-flaring-incr.target.gz",
    "nose_bridge": "nose/nose-greek-incr.target.gz",
    "lip_fullness": "mouth/mouth-lowerlip-volume-incr.target.gz",
    "age_elder": "head/head-age-incr.target.gz",
}


def _load_morph_targets(basemesh: bpy.types.Object) -> None:
    targets_dir = Path(LocationService.get_mpfb_data("targets"))
    for sk_name, rel_path in TARGET_MAP.items():
        full_path = targets_dir / rel_path
        if full_path.exists():
            TargetService.load_target(basemesh, str(full_path), weight=0.0, name=sk_name)


def _load_mhclo(
    basemesh: bpy.types.Object,
    rel_path: str,
    name: str,
    asset_type: str = "Clothes",
    material_fn=None,
    hidden: bool = True,
) -> bpy.types.Object | None:
    full_path = MPFB_DATA / rel_path
    if not full_path.exists():
        print(f"[WARN] Asset introuvable : {full_path}")
        return None
    obj = HumanService.add_mhclo_asset(
        str(full_path),
        basemesh,
        asset_type=asset_type,
        subdiv_levels=1,
        material_type="MAKESKIN",
    )
    if obj is None:
        return None
    obj.name = name
    if material_fn is not None:
        mat = material_fn()
        obj.data.materials.clear()
        obj.data.materials.append(mat)

    # Renommer le dernier modificateur MASK ajoute sur basemesh pour cet asset
    for mod in reversed(list(basemesh.modifiers)):
        if mod.type == "MASK" and not mod.name.startswith("Mask_") and mod.name != "Hide helpers":
            mod.name = f"Mask_{name}"
            mod.show_viewport = not hidden
            mod.show_render = not hidden
            break

    obj.hide_viewport = hidden
    obj.hide_render = hidden
    return obj


def _bind_to_head_bone(obj: bpy.types.Object, armature: bpy.types.Object) -> None:
    vg = obj.vertex_groups.new(name="mixamorig:Head")
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = armature
    obj.parent = armature


def _create_extra_hairstyles(armature: bpy.types.Object) -> None:
    """Complete la bibliotheque de coiffures africaines."""
    head_bone = armature.data.bones.get("mixamorig:Head")
    hc = (head_bone.head_local + head_bone.tail_local) * 0.5 if head_bone else Vector((0.0, 0.0, 1.62))
    hair_mat = _create_hair_material()

    # Afro long
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.168, location=hc + Vector((0.0, 0.024, 0.088)))
    afro_long = bpy.context.active_object
    afro_long.name = "Hair_Afro_Long"
    afro_long.scale = (1.18, 1.18, 1.00)
    bpy.ops.object.transform_apply(scale=True)
    afro_long.data.materials.append(hair_mat)
    for p in afro_long.data.polygons:
        p.use_smooth = True
    _bind_to_head_bone(afro_long, armature)
    afro_long.hide_viewport = True
    afro_long.hide_render = True

    # Tresses et locks
    braid_specs = [
        ("Hair_Braids_Short", 0.14, 0.010, 26),
        ("Hair_Braids_Long", 0.34, 0.011, 28),
        ("Hair_Locks_Short", 0.15, 0.014, 20),
        ("Hair_Locks_Long", 0.36, 0.015, 22),
    ]
    for name, length, thickness, count in braid_specs:
        curve_data = bpy.data.curves.new(name=f"{name}_Curve", type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.bevel_depth = thickness
        curve_data.bevel_resolution = 2
        for i in range(count):
            angle = (2.0 * math.pi * i) / count
            if math.sin(angle) < -0.58:
                continue
            spline = curve_data.splines.new("BEZIER")
            spline.bezier_points.add(2)
            p0, p1, p2 = spline.bezier_points
            cx, cy = math.cos(angle), math.sin(angle)
            p0.co = (hc.x + 0.02 * cx, hc.y + 0.015 + 0.02 * cy, hc.z + 0.12)
            p1.co = (hc.x + 0.10 * cx, hc.y + 0.015 + 0.11 * cy, hc.z + 0.06)
            p2.co = (hc.x + 0.12 * cx, hc.y + 0.015 + 0.125 * cy, hc.z + 0.06 - length)
            for pt in (p0, p1, p2):
                pt.handle_left_type = "AUTO"
                pt.handle_right_type = "AUTO"
        obj = bpy.data.objects.new(name, curve_data)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        obj = bpy.context.active_object
        obj.data.materials.append(hair_mat)
        _bind_to_head_bone(obj, armature)
        obj.hide_viewport = True
        obj.hide_render = True


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    macro = TargetService.get_default_macro_info_dict()
    macro["race"] = {"african": 1.0, "caucasian": 0.0, "asian": 0.0}
    macro["gender"] = 0.5
    macro["age"] = 0.5

    basemesh = HumanService.create_human(
        mask_helpers=True,
        detailed_helpers=True,
        extra_vertex_groups=True,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=macro,
    )
    basemesh.name = "Mboa_Base_Body"
    basemesh.data.materials.clear()
    basemesh.data.materials.append(create_skin_material())
    for poly in basemesh.data.polygons:
        poly.use_smooth = True

    _load_morph_targets(basemesh)

    armature = HumanService.add_builtin_rig(basemesh, "mixamo", import_weights=True)
    armature.name = "Mboa_Armature_Mixamo"

    # Yeux, sourcils et chaussures officiels MakeHuman CC0
    _load_mhclo(basemesh, "eyes/high-poly/high-poly.mhclo", "Mboa_Eyes", asset_type="Eyes", hidden=False)
    _load_mhclo(basemesh, "eyebrows/eyebrow001/eyebrow001.mhclo", "Mboa_Eyebrows", asset_type="Eyebrows", hidden=False)
    _load_mhclo(basemesh, "clothes/shoes01/shoes01.mhclo", "Mboa_Sneakers", asset_type="Clothes", hidden=False)

    # Coiffures officielles + coiffures africaines
    _load_mhclo(basemesh, "hair/afro01/afro01.mhclo", "Hair_Afro_Short", asset_type="Hair", material_fn=_create_hair_material)
    _load_mhclo(basemesh, "hair/short01/short01.mhclo", "Hair_Short_Fade", asset_type="Hair", material_fn=_create_hair_material)
    _create_extra_hairstyles(armature)

    # Vrais vetements 3D CC0 (zero clipping, rigges automatiquement sur Mixamo)
    _load_mhclo(basemesh, "clothes/female_casualsuit01/female_casualsuit01.mhclo", "Outfit_Contemporary_Casual")
    _load_mhclo(basemesh, "clothes/male_casualsuit01/male_casualsuit01.mhclo", "Outfit_Contemporary_Urban")
    _load_mhclo(basemesh, "clothes/female_sportsuit01/female_sportsuit01.mhclo", "Outfit_Contemporary_Sport")
    _load_mhclo(
        basemesh,
        "clothes/mindfront_kimono/mindfront_kimono.mhclo",
        "Outfit_Traditional_Boubou",
        material_fn=_create_boubou_material,
    )
    _load_mhclo(
        basemesh,
        "clothes/toigo_shift_dress/toigo_shift_dress.mhclo",
        "Outfit_Traditional_Pagne",
        material_fn=_create_wax_pagne_material,
    )

    out_path = ROOT / "assets" / "base" / "base_humanoid.blend"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
    print(f"Base asset CC0 complet enregistre : {out_path}")


if __name__ == "__main__":
    main()

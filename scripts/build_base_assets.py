"""Script Blender headless pour generer assets/base/base_humanoid.blend a partir de MPFB2.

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
import bmesh  # type: ignore
from mathutils import Vector  # type: ignore

from bl_ext.user_default.mpfb.services.humanservice import HumanService  # type: ignore
from bl_ext.user_default.mpfb.services.targetservice import TargetService  # type: ignore
from bl_ext.user_default.mpfb.services.locationservice import LocationService  # type: ignore
from scripts.assets_builder import (
    _create_boubou_material,
    _create_hair_material,
    _create_wax_pagne_material,
    _simple_material,
    create_skin_material,
)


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


def _head_center(armature: bpy.types.Object) -> Vector:
    head_bone = armature.data.bones.get("mixamorig:Head")
    if head_bone is not None:
        return (head_bone.head_local + head_bone.tail_local) * 0.5
    return Vector((0.0, 0.0, 1.62))


def _add_realistic_eyes(basemesh: bpy.types.Object, armature: bpy.types.Object) -> None:
    """Place des yeux realistes (sclere + iris brun fonce) dans les orbites MakeHuman."""
    sclera_mat = _simple_material("Mboa_Eye_Sclera", (0.94, 0.92, 0.90, 1.0), roughness=0.12)
    iris_mat = _simple_material("Mboa_Eye_Iris", (0.04, 0.022, 0.015, 1.0), roughness=0.05)

    for side_tag, vg_name, fallback_x in (
        ("L", "joint-eye-l", 0.032),
        ("R", "joint-eye-r", -0.032),
    ):
        vg = basemesh.vertex_groups.get(vg_name)
        center = Vector((fallback_x, -0.092, 1.605))
        if vg is not None:
            pts = [
                v.co for v in basemesh.data.vertices
                if any(g.group == vg.index for g in v.groups)
            ]
            if pts:
                center = sum(pts, Vector((0.0, 0.0, 0.0))) / len(pts)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.013, location=center)
        sclera = bpy.context.active_object
        sclera.name = f"Mboa_Eye_{side_tag}"
        sclera.data.materials.append(sclera_mat)
        for p in sclera.data.polygons:
            p.use_smooth = True
        sclera.parent = armature
        sclera.parent_type = "BONE"
        sclera.parent_bone = "mixamorig:Head"

        iris_loc = center + Vector((0.0, -0.0085, 0.0))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.0075, location=iris_loc)
        iris = bpy.context.active_object
        iris.name = f"Mboa_Iris_{side_tag}"
        iris.data.materials.append(iris_mat)
        for p in iris.data.polygons:
            p.use_smooth = True
        iris.parent = armature
        iris.parent_type = "BONE"
        iris.parent_bone = "mixamorig:Head"


def _create_fitted_hairstyles(armature: bpy.types.Object) -> None:
    hc = _head_center(armature)
    hair_mat = _create_hair_material()

    # Coiffures en volume (Afro et Degrade)
    cap_specs = [
        ("Hair_Short_Fade", 0.095, Vector((0.0, 0.020, 0.055)), (1.00, 1.10, 0.75)),
        ("Hair_Afro_Short", 0.125, Vector((0.0, 0.022, 0.078)), (1.14, 1.16, 0.90)),
        ("Hair_Afro_Long", 0.172, Vector((0.0, 0.024, 0.088)), (1.20, 1.20, 1.02)),
    ]
    for name, radius, offset, scale in cap_specs:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius, location=hc + offset)
        obj = bpy.context.active_object
        obj.name = name
        obj.scale = scale
        bpy.ops.object.transform_apply(scale=True)
        obj.data.materials.append(hair_mat)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        obj.hide_viewport = True
        obj.hide_render = True

    # Coiffures en tresses / locks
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
        obj.hide_viewport = True
        obj.hide_render = True


def _create_shrinkwrapped_outfit(
    name: str,
    basemesh: bpy.types.Object,
    z_min: float,
    z_max: float,
    offset_m: float,
    mat: bpy.types.Material,
) -> bpy.types.Object:
    """Cree une tenue en dupliquant les faces du corps humain dans la plage Z souhaitee."""
    bpy.ops.object.select_all(action="DESELECT")
    basemesh.select_set(True)
    bpy.context.view_layer.objects.active = basemesh
    bpy.ops.object.duplicate()
    outfit = bpy.context.active_object
    outfit.name = name

    # Retirer les shape keys pour pouvoir editer librement la geometrie
    if outfit.data.shape_keys:
        outfit.shape_key_clear()

    # Supprimer les modificateurs herites sauf Armature
    for m in list(outfit.modifiers):
        if m.type != "ARMATURE":
            outfit.modifiers.remove(m)

    body_vg = outfit.vertex_groups.get("body")
    body_vg_idx = body_vg.index if body_vg is not None else -1

    bm = bmesh.new()
    bm.from_mesh(outfit.data)
    bm.verts.ensure_lookup_table()
    dvert_lay = bm.verts.layers.deform.active

    to_delete = []
    for v in bm.verts:
        in_body = True
        if body_vg_idx >= 0 and dvert_lay is not None:
            in_body = body_vg_idx in v[dvert_lay]
        if not in_body or not (z_min <= v.co.z <= z_max) or abs(v.co.x) > 0.24:
            to_delete.append(v)

    bmesh.ops.delete(bm, geom=to_delete, context="VERTS")
    bm.to_mesh(outfit.data)
    bm.free()

    outfit.data.materials.clear()
    outfit.data.materials.append(mat)

    shrink = outfit.modifiers.new(name="Outfit_Fit", type="SHRINKWRAP")
    shrink.target = basemesh
    shrink.wrap_method = "NEAREST_SURFACEPOINT"
    shrink.wrap_mode = "OUTSIDE_SURFACE"
    shrink.offset = offset_m

    solid = outfit.modifiers.new(name="Outfit_Thickness", type="SOLIDIFY")
    solid.thickness = 0.010
    solid.offset = 1.0

    for poly in outfit.data.polygons:
        poly.use_smooth = True

    outfit.hide_viewport = True
    outfit.hide_render = True
    return outfit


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

    _add_realistic_eyes(basemesh, armature)
    _create_fitted_hairstyles(armature)

    # Tenues ajustees sur la vraie geometrie du corps (avec Shrinkwrap anti-clipping)
    _create_shrinkwrapped_outfit(
        "Outfit_Contemporary_Casual",
        basemesh,
        0.12,
        1.38,
        0.014,
        _simple_material("Outfit_Casual_Mat", (0.14, 0.28, 0.48, 1.0)),
    )
    _create_shrinkwrapped_outfit(
        "Outfit_Contemporary_Urban",
        basemesh,
        0.12,
        1.39,
        0.016,
        _simple_material("Outfit_Urban_Mat", (0.12, 0.13, 0.17, 1.0)),
    )
    _create_shrinkwrapped_outfit(
        "Outfit_Contemporary_Sport",
        basemesh,
        0.48,
        1.37,
        0.012,
        _simple_material("Outfit_Sport_Mat", (0.10, 0.42, 0.30, 1.0)),
    )
    _create_shrinkwrapped_outfit(
        "Outfit_Traditional_Boubou",
        basemesh,
        0.24,
        1.40,
        0.028,
        _create_boubou_material(),
    )
    _create_shrinkwrapped_outfit(
        "Outfit_Traditional_Pagne",
        basemesh,
        0.26,
        1.38,
        0.018,
        _create_wax_pagne_material(),
    )

    out_path = ROOT / "assets" / "base" / "base_humanoid.blend"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
    print(f"Base asset MPFB2 enregistre : {out_path}")


if __name__ == "__main__":
    main()

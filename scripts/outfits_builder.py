"""Constructeur de vetements 3D calibres sur la geometrie reelle de Mboa_Base_Body."""

from __future__ import annotations

import bmesh  # type: ignore
import bpy  # type: ignore
from mathutils import Vector  # type: ignore

from core.rigging import transfer_weights_to_outfit
from scripts.assets_builder import (
    _create_boubou_material,
    _create_wax_pagne_material,
    _simple_material,
)
from scripts.mesh_builder import loft_rings


def _body_verts(basemesh: bpy.types.Object) -> list[Vector]:
    vg = basemesh.vertex_groups.get("body")
    if vg is None:
        return [v.co.copy() for v in basemesh.data.vertices]
    return [
        v.co.copy()
        for v in basemesh.data.vertices
        if any(g.group == vg.index for g in v.groups)
    ]


def _slice_bounds(
    verts: list[Vector],
    z_val: float,
    margin: float,
    x_filter=None,
) -> tuple[Vector, float, float]:
    pts = [
        v for v in verts
        if abs(v.z - z_val) <= 0.035 and (x_filter is None or x_filter(v.x))
    ]
    if not pts:
        return Vector((0.0, -0.02, z_val)), 0.16 + margin, 0.12 + margin
    min_x = min(p.x for p in pts)
    max_x = max(p.x for p in pts)
    min_y = min(p.y for p in pts)
    max_y = max(p.y for p in pts)
    center = Vector(((min_x + max_x) * 0.5, (min_y + max_y) * 0.5, z_val))
    rx = (max_x - min_x) * 0.5 + margin
    ry = (max_y - min_y) * 0.5 + margin
    return center, rx, ry


def _build_top_with_sleeves(
    bm: bmesh.types.BMesh,
    verts: list[Vector],
    z_bottom: float,
    z_top: float,
    margin: float,
    sleeve_len: float,
    sleeve_r: float,
) -> None:
    z_levels = [
        z_bottom,
        z_bottom + (z_top - z_bottom) * 0.35,
        z_bottom + (z_top - z_bottom) * 0.70,
        z_top - 0.05,
        z_top,
    ]
    torso_rings = []
    for idx, z in enumerate(z_levels):
        c, rx, ry = _slice_bounds(verts, z, margin, x_filter=lambda x: abs(x) <= 0.21)
        if idx == len(z_levels) - 1:
            rx = min(rx, 0.11)
            ry = min(ry, 0.10)
        torso_rings.append((c, rx, ry, None))
    loft_rings(bm, torso_rings, segments=24, cap_start=True, cap_end=False)

    if sleeve_len > 0.02:
        c_sh, rx_sh, _ = _slice_bounds(verts, z_top - 0.08, margin, x_filter=lambda x: abs(x) <= 0.21)
        for side in (1.0, -1.0):
            s0 = Vector((side * (rx_sh * 0.72), c_sh.y, z_top - 0.09))
            s1 = Vector((side * (rx_sh * 0.72 + sleeve_len), c_sh.y - 0.01, z_top - 0.09 - sleeve_len * 0.68))
            t = s1 - s0
            loft_rings(
                bm,
                [
                    (s0, sleeve_r * 1.15, sleeve_r * 1.10, t),
                    ((s0 + s1) * 0.5, sleeve_r * 1.05, sleeve_r * 1.05, t),
                    (s1, sleeve_r, sleeve_r, t),
                ],
                segments=16,
                cap_start=True,
                cap_end=False,
            )


def _build_trousers(
    bm: bmesh.types.BMesh,
    verts: list[Vector],
    z_ankle: float,
    z_waist: float,
    margin: float,
) -> None:
    pelvis_rings = [
        (*_slice_bounds(verts, 0.78, margin, x_filter=lambda x: abs(x) <= 0.23), None),
        (*_slice_bounds(verts, 0.90, margin, x_filter=lambda x: abs(x) <= 0.23), None),
        (*_slice_bounds(verts, z_waist, margin, x_filter=lambda x: abs(x) <= 0.22), None),
    ]
    loft_rings(bm, pelvis_rings, segments=24, cap_start=True, cap_end=True)

    for side in (1.0, -1.0):
        fn = (lambda x: 0.01 < x <= 0.23) if side > 0 else (lambda x: -0.23 <= x < -0.01)
        leg_rings = [
            (*_slice_bounds(verts, z_ankle, margin, x_filter=fn), None),
            (*_slice_bounds(verts, (z_ankle + 0.92) * 0.5, margin, x_filter=fn), None),
            (*_slice_bounds(verts, 0.92, margin, x_filter=fn), None),
        ]
        loft_rings(bm, leg_rings, segments=18, cap_start=False, cap_end=True)


def _finalize_outfit(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    basemesh: bpy.types.Object,
    armature: bpy.types.Object,
    shrinkwrap_offset: float = 0.014,
    upper_only_z: float | None = 1.15,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)

    transfer_weights_to_outfit(basemesh, obj, armature)

    subsurf = obj.modifiers.new(name="Outfit_Subsurf", type="SUBSURF")
    subsurf.levels = 1
    subsurf.render_levels = 1

    shrink = obj.modifiers.new(name="Outfit_Fit", type="SHRINKWRAP")
    shrink.target = basemesh
    shrink.wrap_method = "NEAREST_SURFACEPOINT"
    shrink.wrap_mode = "OUTSIDE_SURFACE"
    shrink.offset = shrinkwrap_offset

    if upper_only_z is not None:
        vg = obj.vertex_groups.new(name="Shrinkwrap_Mask")
        upper_indices = [v.index for v in obj.data.vertices if v.co.z >= upper_only_z]
        if upper_indices:
            vg.add(upper_indices, 1.0, "REPLACE")
        shrink.vertex_group = vg.name

    solid = obj.modifiers.new(name="Outfit_Solidify", type="SOLIDIFY")
    solid.thickness = 0.008
    solid.offset = 1.0

    obj.parent = armature
    obj.hide_viewport = True
    obj.hide_render = True
    return obj


def create_tailored_outfits(basemesh: bpy.types.Object, armature: bpy.types.Object) -> None:
    """Cree les 5 tenues 3D calibrees sur le corps reel et riggees sur Mixamo."""
    verts = _body_verts(basemesh)

    # 1. Boubou traditionnel brode (ample, manches larges + pantalon)
    bm_boubou = bmesh.new()
    c_hips, rx_hips, ry_hips = _slice_bounds(verts, 0.92, 0.065, x_filter=lambda x: abs(x) <= 0.24)
    c_chest, rx_chest, ry_chest = _slice_bounds(verts, 1.32, 0.055, x_filter=lambda x: abs(x) <= 0.24)
    c_neck, _, _ = _slice_bounds(verts, 1.43, 0.02, x_filter=lambda x: abs(x) <= 0.14)
    boubou_robe = [
        (Vector((c_hips.x, c_hips.y, 0.34)), rx_hips + 0.05, ry_hips + 0.04, None),
        (Vector((c_hips.x, c_hips.y, 0.68)), rx_hips + 0.02, ry_hips + 0.02, None),
        (c_hips, rx_hips, ry_hips, None),
        (c_chest, rx_chest, ry_chest, None),
        (c_neck, 0.105, 0.095, None),
    ]
    loft_rings(bm_boubou, boubou_robe, segments=24, cap_start=False, cap_end=False)
    for side in (1.0, -1.0):
        s0 = Vector((side * (rx_chest * 0.72), c_chest.y, 1.33))
        s1 = Vector((side * (rx_chest * 0.72 + 0.22), c_chest.y - 0.01, 1.16))
        t = s1 - s0
        loft_rings(
            bm_boubou,
            [(s0, 0.120, 0.120, t), (s1, 0.130, 0.130, t)],
            segments=16,
            cap_start=False,
            cap_end=False,
        )
    _build_trousers(bm_boubou, verts, z_ankle=0.11, z_waist=0.92, margin=0.032)
    _finalize_outfit(
        "Outfit_Traditional_Boubou",
        bm_boubou,
        _create_boubou_material(),
        basemesh,
        armature,
        shrinkwrap_offset=0.022,
        upper_only_z=1.24,
    )

    # 2. Pagne traditionnel (haut ajuste + jupe pagne wax)
    bm_pagne = bmesh.new()
    _build_top_with_sleeves(bm_pagne, verts, 1.02, 1.42, margin=0.035, sleeve_len=0.11, sleeve_r=0.068)
    c_h, rx_h, ry_h = _slice_bounds(verts, 0.94, 0.045, x_filter=lambda x: abs(x) <= 0.22)
    c_w, rx_w, ry_w = _slice_bounds(verts, 1.06, 0.035, x_filter=lambda x: abs(x) <= 0.20)
    pagne_skirt = [
        (Vector((c_h.x, c_h.y, 0.34)), rx_h + 0.025, ry_h + 0.02, None),
        (Vector((c_h.x, c_h.y, 0.68)), rx_h + 0.015, ry_h + 0.01, None),
        (c_h, rx_h, ry_h, None),
        (c_w, rx_w, ry_w, None),
    ]
    loft_rings(bm_pagne, pagne_skirt, segments=24, cap_start=False, cap_end=True)
    _finalize_outfit(
        "Outfit_Traditional_Pagne",
        bm_pagne,
        _create_wax_pagne_material(),
        basemesh,
        armature,
        shrinkwrap_offset=0.015,
        upper_only_z=1.02,
    )

    # 3. Tenue contemporaine casual (T-shirt bleu + pantalon)
    bm_casual = bmesh.new()
    _build_top_with_sleeves(bm_casual, verts, 0.98, 1.42, margin=0.035, sleeve_len=0.12, sleeve_r=0.068)
    _build_trousers(bm_casual, verts, z_ankle=0.10, z_waist=1.02, margin=0.030)
    _finalize_outfit(
        "Outfit_Contemporary_Casual",
        bm_casual,
        _simple_material("Outfit_Casual_Mat", (0.14, 0.30, 0.52, 1.0), roughness=0.72),
        basemesh,
        armature,
    )

    # 4. Tenue urbaine contemporaine (veste manches longues + pantalon)
    bm_urban = bmesh.new()
    _build_top_with_sleeves(bm_urban, verts, 0.96, 1.43, margin=0.042, sleeve_len=0.34, sleeve_r=0.070)
    _build_trousers(bm_urban, verts, z_ankle=0.10, z_waist=1.02, margin=0.032)
    _finalize_outfit(
        "Outfit_Contemporary_Urban",
        bm_urban,
        _simple_material("Outfit_Urban_Mat", (0.12, 0.13, 0.17, 1.0), roughness=0.68),
        basemesh,
        armature,
    )

    # 5. Tenue sport (maillot + short athletique)
    bm_sport = bmesh.new()
    _build_top_with_sleeves(bm_sport, verts, 0.99, 1.41, margin=0.032, sleeve_len=0.08, sleeve_r=0.066)
    _build_trousers(bm_sport, verts, z_ankle=0.56, z_waist=1.02, margin=0.032)
    _finalize_outfit(
        "Outfit_Contemporary_Sport",
        bm_sport,
        _simple_material("Outfit_Sport_Mat", (0.10, 0.44, 0.30, 1.0), roughness=0.60),
        basemesh,
        armature,
    )

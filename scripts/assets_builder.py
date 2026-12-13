"""Constructeur des materiaux, coiffures, tenues et accessoires modulaires."""

from __future__ import annotations

import math
import bpy  # type: ignore
import bmesh  # type: ignore
from mathutils import Vector  # type: ignore

from scripts.mesh_builder import loft_rings


def create_skin_material() -> bpy.types.Material:
    """Cree le shader PBR de carnation continue (melanine + sous-ton + micro-relief)."""
    mat = bpy.data.materials.new(name="Mboa_Skin_PBR")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    melanin = nodes.new("ShaderNodeValue")
    melanin.name = "Mboa_Melanin"
    melanin.outputs["Value"].default_value = 0.65

    undertone = nodes.new("ShaderNodeValue")
    undertone.name = "Mboa_Undertone"
    undertone.outputs["Value"].default_value = 0.15

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.76, 0.56, 0.42, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.06, 0.03, 0.02, 1.0)

    mix_tone = nodes.new("ShaderNodeMix")
    mix_tone.data_type = "RGBA"
    mix_tone.blend_type = "OVERLAY"
    mix_tone.inputs["Factor"].default_value = 0.16
    mix_tone.inputs["B"].default_value = (0.68, 0.42, 0.22, 1.0)

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 180.0
    noise.inputs["Detail"].default_value = 4.0
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06

    links.new(melanin.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], mix_tone.inputs["A"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Base Color"].default_value = (0.30, 0.17, 0.11, 1.0)
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.22
    bsdf.inputs["Roughness"].default_value = 0.45
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _simple_material(
    name: str,
    color: tuple[float, float, float, float],
    roughness: float = 0.75,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def _create_hair_material() -> bpy.types.Material:
    """Shader de cheveu crepu/tresse avec relief procedural."""
    mat = bpy.data.materials.new(name="Mboa_Hair_Mat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.028, 0.020, 0.016, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.86
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 95.0
        noise.inputs["Detail"].default_value = 8.0
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.42
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _create_wax_pagne_material() -> bpy.types.Material:
    """Shader procedural inspire des motifs geometriques pagne/wax africains."""
    mat = bpy.data.materials.new(name="Outfit_Traditional_Pagne_Mat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72

    tex_coord = nodes.new("ShaderNodeTexCoord")
    voronoi = nodes.new("ShaderNodeTexVoronoi")
    voronoi.inputs["Scale"].default_value = 14.0
    voronoi.feature = "F1"

    ramp = nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.15
    elts[0].color = (0.72, 0.18, 0.12, 1.0)
    elts[1].position = 0.65
    elts[1].color = (0.88, 0.65, 0.14, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.42)
    e_mid.color = (0.10, 0.24, 0.45, 1.0)

    links.new(tex_coord.outputs["Generated"], voronoi.inputs["Vector"])
    links.new(voronoi.outputs["Distance"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _create_boubou_material() -> bpy.types.Material:
    """Shader bleu indigo avec motif broderie doree procedurale."""
    mat = bpy.data.materials.new(name="Outfit_Traditional_Boubou_Mat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.58

    tex_coord = nodes.new("ShaderNodeTexCoord")
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.inputs["Scale"].default_value = 6.0
    wave.inputs["Distortion"].default_value = 2.0

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.72
    ramp.color_ramp.elements[0].color = (0.08, 0.18, 0.38, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.85, 0.66, 0.20, 1.0)

    links.new(tex_coord.outputs["Generated"], wave.inputs["Vector"])
    links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_hair_cap(
    name: str,
    radius: float,
    z_center: float,
    scale: tuple[float, float, float],
    mat: bpy.types.Material,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius, location=(0.0, 0.005, z_center))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _add_braids_crown(
    name: str,
    length: float,
    thickness: float,
    count: int,
    mat: bpy.types.Material,
) -> bpy.types.Object:
    curve_data = bpy.data.curves.new(name=f"{name}_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = thickness
    curve_data.bevel_resolution = 2

    for i in range(count):
        angle = (2.0 * math.pi * i) / count
        if math.sin(angle) < -0.60:
            continue
        spline = curve_data.splines.new("BEZIER")
        spline.bezier_points.add(2)
        p0, p1, p2 = spline.bezier_points
        cx = math.cos(angle)
        cy = math.sin(angle)
        p0.co = (0.02 * cx, 0.02 * cy, 1.775)
        p1.co = (0.105 * cx, 0.115 * cy, 1.72)
        p2.co = (0.125 * cx, 0.132 * cy, 1.68 - length)
        for pt in (p0, p1, p2):
            pt.handle_left_type = "AUTO"
            pt.handle_right_type = "AUTO"

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    return obj


def create_all_hairstyles() -> list[bpy.types.Object]:
    """Cree les 7 coiffures modulaires."""
    hair_mat = _create_hair_material()
    hairs = [
        _add_hair_cap("Hair_Short_Fade", 0.098, 1.695, (1.02, 1.14, 0.72), hair_mat),
        _add_hair_cap("Hair_Afro_Short", 0.125, 1.71, (1.12, 1.18, 0.92), hair_mat),
        _add_hair_cap("Hair_Afro_Long", 0.175, 1.72, (1.20, 1.22, 1.05), hair_mat),
        _add_braids_crown("Hair_Braids_Short", length=0.14, thickness=0.011, count=24, mat=hair_mat),
        _add_braids_crown("Hair_Braids_Long", length=0.34, thickness=0.012, count=26, mat=hair_mat),
        _add_braids_crown("Hair_Locks_Short", length=0.15, thickness=0.015, count=18, mat=hair_mat),
        _add_braids_crown("Hair_Locks_Long", length=0.36, thickness=0.016, count=20, mat=hair_mat),
    ]
    for h in hairs:
        h.hide_viewport = True
        h.hide_render = True
    return hairs


def _create_contoured_outfit(
    name: str,
    rings_spec: list[tuple[Vector, float, float, Vector | None]],
    mat: bpy.types.Material,
    has_pants: bool = True,
) -> bpy.types.Object:
    """Cree une tenue epousant la silhouette du corps sans clipping."""
    bm = bmesh.new()
    loft_rings(bm, rings_spec, segments=16, cap_start=True, cap_end=True)

    if has_pants:
        for side in (1.0, -1.0):
            pant_rings = [
                (Vector((side * 0.090, 0.00, 0.92)), 0.108, 0.108, None),
                (Vector((side * 0.105, 0.00, 0.60)), 0.086, 0.086, None),
                (Vector((side * 0.105, 0.01, 0.25)), 0.068, 0.070, None),
                (Vector((side * 0.105, 0.01, 0.12)), 0.056, 0.058, None),
            ]
            loft_rings(bm, pant_rings, segments=12, cap_start=True, cap_end=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def create_all_outfits() -> list[bpy.types.Object]:
    """Cree les 5 tenues modulaires ajustees a la silhouette."""
    base_torso = [
        (Vector((0.0, 0.00, 0.86)), 0.175, 0.135, None),
        (Vector((0.0, 0.00, 0.95)), 0.190, 0.145, None),
        (Vector((0.0, 0.00, 1.07)), 0.160, 0.125, None),
        (Vector((0.0, 0.00, 1.22)), 0.185, 0.142, None),
        (Vector((0.0, 0.00, 1.36)), 0.200, 0.142, None),
        (Vector((0.0, 0.00, 1.43)), 0.140, 0.110, None),
    ]
    boubou_torso = [
        (Vector((0.0, 0.00, 0.30)), 0.250, 0.180, None),
        (Vector((0.0, 0.00, 0.65)), 0.240, 0.170, None),
        (Vector((0.0, 0.00, 1.00)), 0.225, 0.160, None),
        (Vector((0.0, 0.00, 1.36)), 0.230, 0.155, None),
        (Vector((0.0, 0.00, 1.44)), 0.145, 0.115, None),
    ]
    pagne_torso = [
        (Vector((0.0, 0.00, 0.36)), 0.215, 0.155, None),
        (Vector((0.0, 0.00, 0.90)), 0.200, 0.150, None),
        (Vector((0.0, 0.00, 1.07)), 0.165, 0.130, None),
        (Vector((0.0, 0.00, 1.36)), 0.195, 0.140, None),
        (Vector((0.0, 0.00, 1.43)), 0.135, 0.105, None),
    ]

    specs = [
        ("Outfit_Contemporary_Casual", base_torso, _simple_material("Outfit_Casual_Mat", (0.14, 0.28, 0.48, 1.0)), True),
        ("Outfit_Contemporary_Urban", base_torso, _simple_material("Outfit_Urban_Mat", (0.12, 0.13, 0.17, 1.0)), True),
        ("Outfit_Contemporary_Sport", base_torso, _simple_material("Outfit_Sport_Mat", (0.10, 0.42, 0.30, 1.0)), True),
        ("Outfit_Traditional_Boubou", boubou_torso, _create_boubou_material(), False),
        ("Outfit_Traditional_Pagne", pagne_torso, _create_wax_pagne_material(), False),
    ]
    outfits: list[bpy.types.Object] = []
    for name, rings, mat, pants in specs:
        garment = _create_contoured_outfit(name, rings, mat, has_pants=pants)
        garment.hide_viewport = True
        garment.hide_render = True
        outfits.append(garment)
    return outfits


def create_accessories() -> list[bpy.types.Object]:
    """Cree les accessoires modulaires (lunettes)."""
    frame_mat = _simple_material("Acc_Glasses_Mat", (0.05, 0.05, 0.06, 1.0), roughness=0.25)
    bm = bmesh.new()
    # Pont et deux montures
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new("Acc_Glasses_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    glasses = bpy.data.objects.new("Acc_Glasses", mesh)
    bpy.context.collection.objects.link(glasses)
    glasses.location = (0.0, -0.122, 1.655)
    glasses.scale = (0.095, 0.012, 0.022)
    bpy.context.view_layer.objects.active = glasses
    glasses.select_set(True)
    bpy.ops.object.transform_apply(scale=True)
    glasses.data.materials.append(frame_mat)
    glasses.hide_viewport = True
    glasses.hide_render = True
    return [glasses]

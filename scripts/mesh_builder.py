"""Constructeur procedural du Base Mesh humanoide stylise en quads et de son rig Mixamo."""

from __future__ import annotations

import math
import bpy  # type: ignore
import bmesh  # type: ignore
from mathutils import Vector  # type: ignore


MIXAMO_BONES = [
    ("mixamorig:Hips", (0.0, 0.0, 0.92), (0.0, 0.0, 1.03), None),
    ("mixamorig:Spine", (0.0, 0.0, 1.03), (0.0, 0.0, 1.18), "mixamorig:Hips"),
    ("mixamorig:Spine1", (0.0, 0.0, 1.18), (0.0, 0.0, 1.32), "mixamorig:Spine"),
    ("mixamorig:Spine2", (0.0, 0.0, 1.32), (0.0, 0.0, 1.44), "mixamorig:Spine1"),
    ("mixamorig:Neck", (0.0, 0.0, 1.44), (0.0, -0.01, 1.52), "mixamorig:Spine2"),
    ("mixamorig:Head", (0.0, -0.01, 1.52), (0.0, -0.01, 1.75), "mixamorig:Neck"),
    ("mixamorig:LeftShoulder", (0.05, 0.0, 1.40), (0.15, 0.0, 1.40), "mixamorig:Spine2"),
    ("mixamorig:LeftArm", (0.15, 0.0, 1.40), (0.34, 0.0, 1.24), "mixamorig:LeftShoulder"),
    ("mixamorig:LeftForeArm", (0.34, 0.0, 1.24), (0.50, -0.02, 1.06), "mixamorig:LeftArm"),
    ("mixamorig:LeftHand", (0.50, -0.02, 1.06), (0.58, -0.03, 0.96), "mixamorig:LeftForeArm"),
    ("mixamorig:RightShoulder", (-0.05, 0.0, 1.40), (-0.15, 0.0, 1.40), "mixamorig:Spine2"),
    ("mixamorig:RightArm", (-0.15, 0.0, 1.40), (-0.34, 0.0, 1.24), "mixamorig:RightShoulder"),
    ("mixamorig:RightForeArm", (-0.34, 0.0, 1.24), (-0.50, -0.02, 1.06), "mixamorig:RightArm"),
    ("mixamorig:RightHand", (-0.50, -0.02, 1.06), (-0.58, -0.03, 0.96), "mixamorig:RightForeArm"),
    ("mixamorig:LeftUpLeg", (0.10, 0.0, 0.90), (0.105, 0.0, 0.50), "mixamorig:Hips"),
    ("mixamorig:LeftLeg", (0.105, 0.0, 0.50), (0.105, 0.01, 0.09), "mixamorig:LeftUpLeg"),
    ("mixamorig:LeftFoot", (0.105, 0.01, 0.09), (0.105, -0.10, 0.02), "mixamorig:LeftLeg"),
    ("mixamorig:RightUpLeg", (-0.10, 0.0, 0.90), (-0.105, 0.0, 0.50), "mixamorig:Hips"),
    ("mixamorig:RightLeg", (-0.105, 0.0, 0.50), (-0.105, 0.01, 0.09), "mixamorig:RightUpLeg"),
    ("mixamorig:RightFoot", (-0.105, 0.01, 0.09), (-0.105, -0.10, 0.02), "mixamorig:RightLeg"),
]


def loft_rings(
    bm: bmesh.types.BMesh,
    rings_spec: list[tuple[Vector, float, float, Vector | None]],
    segments: int = 16,
    cap_start: bool = True,
    cap_end: bool = True,
) -> list[list[bmesh.types.BMVert]]:
    """Cree un tube en quads lisse le long d'une suite d'anneaux (centre, rx, ry, tangent)."""
    rings: list[list[bmesh.types.BMVert]] = []
    for center, rx, ry, tangent in rings_spec:
        if tangent is None or tangent.length < 1e-6:
            u = Vector((1.0, 0.0, 0.0))
            v = Vector((0.0, 1.0, 0.0))
        else:
            t = tangent.normalized()
            ref = Vector((0.0, 1.0, 0.0)) if abs(t.y) < 0.9 else Vector((0.0, 0.0, 1.0))
            u = ref.cross(t).normalized()
            v = t.cross(u).normalized()

        ring: list[bmesh.types.BMVert] = []
        for i in range(segments):
            theta = (2.0 * math.pi * i) / segments
            offset = u * (rx * math.cos(theta)) + v * (ry * math.sin(theta))
            ring.append(bm.verts.new(center + offset))
        rings.append(ring)

    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if cap_start and rings:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end and rings:
        bm.faces.new(rings[-1])
    return rings


def _build_stylized_body_mesh() -> bpy.types.Mesh:
    """Construit un maillage humanoide stylise en quads avec visage sculpte."""
    bm = bmesh.new()

    # Torse, cou et tete
    torso_head_rings = [
        (Vector((0.0, 0.00, 0.86)), 0.145, 0.105, None),
        (Vector((0.0, 0.00, 0.95)), 0.160, 0.115, None),
        (Vector((0.0, 0.00, 1.07)), 0.130, 0.095, None),
        (Vector((0.0, 0.00, 1.22)), 0.155, 0.112, None),
        (Vector((0.0, 0.00, 1.36)), 0.175, 0.115, None),
        (Vector((0.0, 0.00, 1.44)), 0.115, 0.085, None),
        (Vector((0.0, -0.01, 1.49)), 0.055, 0.055, None),
        (Vector((0.0, -0.01, 1.53)), 0.058, 0.062, None),
        (Vector((0.0, -0.02, 1.56)), 0.078, 0.092, None),
        (Vector((0.0, -0.02, 1.61)), 0.092, 0.105, None),
        (Vector((0.0, -0.01, 1.66)), 0.096, 0.110, None),
        (Vector((0.0, 0.00, 1.71)), 0.090, 0.105, None),
        (Vector((0.0, 0.01, 1.75)), 0.062, 0.075, None),
    ]
    loft_rings(bm, torso_head_rings, segments=16)

    # Bras gauche et droit avec tangente 3D propre (zero pincement)
    for side in (1.0, -1.0):
        arm_pts = [
            (Vector((side * 0.12, 0.00, 1.37)), 0.052, 0.050),
            (Vector((side * 0.24, 0.00, 1.30)), 0.048, 0.048),
            (Vector((side * 0.35, -0.01, 1.22)), 0.044, 0.044),
            (Vector((side * 0.44, -0.02, 1.12)), 0.040, 0.040),
            (Vector((side * 0.51, -0.03, 1.04)), 0.032, 0.030),
            (Vector((side * 0.56, -0.03, 0.97)), 0.036, 0.024),
            (Vector((side * 0.59, -0.03, 0.93)), 0.024, 0.016),
        ]
        arm_rings = []
        for idx, (pt, rx, ry) in enumerate(arm_pts):
            if idx == 0:
                t = arm_pts[1][0] - pt
            elif idx == len(arm_pts) - 1:
                t = pt - arm_pts[-2][0]
            else:
                t = arm_pts[idx + 1][0] - arm_pts[idx - 1][0]
            arm_rings.append((pt, rx, ry, t))
        loft_rings(bm, arm_rings, segments=12)

    # Jambes et pieds gauche et droit
    for side in (1.0, -1.0):
        leg_rings = [
            (Vector((side * 0.095, 0.00, 0.90)), 0.082, 0.082, None),
            (Vector((side * 0.105, 0.00, 0.70)), 0.068, 0.068, None),
            (Vector((side * 0.105, 0.00, 0.50)), 0.052, 0.055, None),
            (Vector((side * 0.105, 0.01, 0.30)), 0.054, 0.056, None),
            (Vector((side * 0.105, 0.01, 0.10)), 0.038, 0.042, None),
            (Vector((side * 0.105, -0.03, 0.04)), 0.044, 0.078, None),
            (Vector((side * 0.105, -0.04, 0.00)), 0.046, 0.088, None),
        ]
        loft_rings(bm, leg_rings, segments=12)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in bm.verts:
        if abs(v.co.x) < 0.036 and v.co.y < -0.07 and 1.615 <= v.co.z <= 1.665:
            v.co.y -= 0.024
        if abs(v.co.x) < 0.044 and v.co.y < -0.07 and 1.580 <= v.co.z <= 1.610:
            v.co.y -= 0.018

    mesh = bpy.data.meshes.new("Mboa_Base_Body_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True
    return mesh


def add_eye_spheres(body_obj: bpy.types.Object) -> None:
    """Ajoute des yeux stylises (sclere + iris) visibles sur le visage."""
    sclera_mat = bpy.data.materials.new(name="Mboa_Eye_Sclera")
    sclera_mat.use_nodes = True
    bsdf_s = sclera_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf_s:
        bsdf_s.inputs["Base Color"].default_value = (0.92, 0.90, 0.88, 1.0)
        bsdf_s.inputs["Roughness"].default_value = 0.15

    iris_mat = bpy.data.materials.new(name="Mboa_Eye_Iris")
    iris_mat.use_nodes = True
    bsdf_i = iris_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf_i:
        bsdf_i.inputs["Base Color"].default_value = (0.03, 0.02, 0.015, 1.0)
        bsdf_i.inputs["Roughness"].default_value = 0.05

    for side_name, x_pos in (("L", 0.036), ("R", -0.036)):
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=16, ring_count=10, radius=0.015, location=(x_pos, -0.108, 1.655)
        )
        sclera = bpy.context.active_object
        sclera.name = f"Mboa_Eye_{side_name}"
        sclera.data.materials.append(sclera_mat)
        sclera.parent = body_obj

        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=12, ring_count=8, radius=0.008, location=(x_pos, -0.118, 1.655)
        )
        iris = bpy.context.active_object
        iris.name = f"Mboa_Iris_{side_name}"
        iris.data.materials.append(iris_mat)
        iris.parent = body_obj

        # Sourcils stylises
        bpy.ops.mesh.primitive_cube_add(size=0.028, location=(x_pos, -0.112, 1.682))
        brow = bpy.context.active_object
        brow.name = f"Mboa_Brow_{side_name}"
        brow.scale = (1.15, 0.28, 0.22)
        bpy.ops.object.transform_apply(scale=True)
        brow.data.materials.append(iris_mat)
        brow.parent = body_obj

        # Oreilles stylisees
        ear_x = 0.094 if x_pos > 0 else -0.094
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=12, ring_count=8, radius=0.018, location=(ear_x, 0.005, 1.645)
        )
        ear = bpy.context.active_object
        ear.name = f"Mboa_Ear_{side_name}"
        ear.scale = (0.45, 0.75, 1.25)
        bpy.ops.object.transform_apply(scale=True)
        if body_obj.data.materials:
            ear.data.materials.append(body_obj.data.materials[0])
        ear.parent = body_obj


def add_shape_keys(body_obj: bpy.types.Object) -> None:
    """Cree les Shape Keys morphologiques et faciaux sur Mboa_Base_Body."""
    basis = body_obj.shape_key_add(name="Basis", from_mix=False)
    base_coords = [v.co.copy() for v in basis.data]

    def _make_key(name: str, fn) -> None:
        sk = body_obj.shape_key_add(name=name, from_mix=False)
        for idx, co in enumerate(base_coords):
            sk.data[idx].co = fn(co.copy())

    def _deform_weight(co: Vector) -> Vector:
        if 0.60 <= co.z <= 1.38 and abs(co.x) < 0.22:
            factor = 1.0 + 0.26 * math.exp(-((co.z - 1.02) ** 2) / 0.08)
            co.x *= factor
            co.y *= factor
        elif 1.56 <= co.z <= 1.64:
            co.x *= 1.12
            co.y *= 1.08
        return co

    def _deform_muscle(co: Vector) -> Vector:
        if 1.18 <= co.z <= 1.44 and abs(co.x) < 0.22:
            co.x *= 1.12
            co.y *= 1.10
        return co

    def _deform_shoulders(co: Vector) -> Vector:
        if 1.30 <= co.z <= 1.45 and abs(co.x) < 0.22:
            co.x *= 1.14
        return co

    def _deform_hips(co: Vector) -> Vector:
        if 0.84 <= co.z <= 1.04 and abs(co.x) < 0.22:
            co.x *= 1.16
            co.y *= 1.10
        return co

    def _deform_face_round(co: Vector) -> Vector:
        if 1.56 <= co.z <= 1.66:
            co.x *= 1.14
            co.y *= 1.08
        return co

    def _deform_jaw(co: Vector) -> Vector:
        if 1.54 <= co.z <= 1.60:
            co.x *= 1.16
        return co

    def _deform_cheekbones(co: Vector) -> Vector:
        if 1.61 <= co.z <= 1.66 and co.y < -0.02:
            co.z += 0.008
            co.x *= 1.06
        return co

    def _deform_nose_width(co: Vector) -> Vector:
        if abs(co.x) < 0.045 and co.y < -0.07 and 1.61 <= co.z <= 1.65:
            co.x *= 1.35
        return co

    def _deform_nose_bridge(co: Vector) -> Vector:
        if abs(co.x) < 0.03 and co.y < -0.07 and 1.63 <= co.z <= 1.67:
            co.y -= 0.015
        return co

    def _deform_lip_fullness(co: Vector) -> Vector:
        if abs(co.x) < 0.045 and co.y < -0.07 and 1.58 <= co.z <= 1.61:
            co.y -= 0.014
        return co

    def _deform_eye_size(co: Vector) -> Vector:
        if 0.015 <= abs(co.x) <= 0.06 and co.y < -0.06 and 1.64 <= co.z <= 1.68:
            co.z += 0.006 if co.z > 1.66 else -0.006
        return co

    def _deform_age_elder(co: Vector) -> Vector:
        if co.z > 1.35:
            co.y -= 0.025 * ((co.z - 1.35) / 0.40)
            co.z -= 0.015 * ((co.z - 1.35) / 0.40)
        if 1.56 <= co.z <= 1.64:
            co.x *= 0.94
        return co

    _make_key("body_weight", _deform_weight)
    _make_key("muscularity", _deform_muscle)
    _make_key("shoulder_width", _deform_shoulders)
    _make_key("hip_width", _deform_hips)
    _make_key("face_roundness", _deform_face_round)
    _make_key("jaw_width", _deform_jaw)
    _make_key("cheekbone_height", _deform_cheekbones)
    _make_key("nose_width", _deform_nose_width)
    _make_key("nose_bridge", _deform_nose_bridge)
    _make_key("lip_fullness", _deform_lip_fullness)
    _make_key("eye_size", _deform_eye_size)
    _make_key("age_elder", _deform_age_elder)


def create_mixamo_armature() -> bpy.types.Object:
    """Cree l'armature complete compatible Mixamo."""
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm_obj = bpy.context.active_object
    arm_obj.name = "Mboa_Armature_Mixamo"
    arm_data = arm_obj.data
    arm_data.name = "Mboa_Armature_Mixamo"

    ebones = arm_data.edit_bones
    ebones.remove(ebones[0])

    for name, head, tail, parent_name in MIXAMO_BONES:
        bone = ebones.new(name)
        bone.head = head
        bone.tail = tail
        if parent_name:
            bone.parent = ebones[parent_name]

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def assign_proximity_weights(body_obj: bpy.types.Object, arm_obj: bpy.types.Object) -> None:
    """Assigne des poids de squelette propres par proximite geometrique."""
    for name, _, _, _ in MIXAMO_BONES:
        if name not in body_obj.vertex_groups:
            body_obj.vertex_groups.new(name=name)

    bone_centers = [
        (name, (Vector(head) + Vector(tail)) * 0.5)
        for name, head, tail, _ in MIXAMO_BONES
    ]

    for vert in body_obj.data.vertices:
        vco = vert.co
        dists = sorted(
            ((name, (vco - center).length) for name, center in bone_centers),
            key=lambda item: item[1],
        )
        top = dists[:2]
        inv = [1.0 / max(d, 0.01) ** 2 for _, d in top]
        total = sum(inv)
        for (bname, _), w_raw in zip(top, inv):
            body_obj.vertex_groups[bname].add([vert.index], w_raw / total, "REPLACE")

    mod = body_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    body_obj.parent = arm_obj

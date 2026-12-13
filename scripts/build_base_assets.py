"""Script Blender headless pour initialiser assets/base/base_humanoid.blend.

Usage :
    blender --background --python scripts/build_base_assets.py
"""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore

SHAPE_KEYS = (
    "body_weight",
    "muscularity",
    "shoulder_width",
    "hip_width",
    "face_roundness",
    "jaw_width",
    "cheekbone_height",
    "nose_width",
    "nose_bridge",
    "lip_fullness",
    "eye_size",
    "age_elder",
)


def create_skin_material() -> bpy.types.Material:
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
    ramp.color_ramp.elements[1].color = (0.07, 0.035, 0.025, 1.0)

    links.new(melanin.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.45
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_mixamo_armature() -> bpy.types.Object:
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm_obj = bpy.context.active_object
    arm_obj.name = "Mboa_Armature_Mixamo"
    arm_data = arm_obj.data
    arm_data.name = "Mboa_Armature_Mixamo"

    bones_spec = [
        ("mixamorig:Hips", (0, 0, 0.95), (0, 0, 1.08), None),
        ("mixamorig:Spine", (0, 0, 1.08), (0, 0, 1.24), "mixamorig:Hips"),
        ("mixamorig:Spine1", (0, 0, 1.24), (0, 0, 1.38), "mixamorig:Spine"),
        ("mixamorig:Spine2", (0, 0, 1.38), (0, 0, 1.52), "mixamorig:Spine1"),
        ("mixamorig:Neck", (0, 0, 1.52), (0, 0, 1.62), "mixamorig:Spine2"),
        ("mixamorig:Head", (0, 0, 1.62), (0, 0, 1.80), "mixamorig:Neck"),
    ]
    ebones = arm_data.edit_bones
    ebones.remove(ebones[0])

    for name, head, tail, parent_name in bones_spec:
        bone = ebones.new(name)
        bone.head = head
        bone.tail = tail
        if parent_name:
            bone.parent = ebones[parent_name]

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.25, location=(0, 0, 1.0))
    body = bpy.context.active_object
    body.name = "Mboa_Base_Body"
    body.data.materials.append(create_skin_material())

    body.shape_key_add(name="Basis", from_mix=False)
    for sk_name in SHAPE_KEYS:
        body.shape_key_add(name=sk_name, from_mix=False)

    armature = create_mixamo_armature()
    mod = body.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = armature

    out_path = ROOT / "assets" / "base" / "base_humanoid.blend"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
    print(f"Base asset enregistre : {out_path}")


if __name__ == "__main__":
    main()

"""Script Blender headless pour generer la scene de demonstration studio animee.

Usage :
    blender --background --python scripts/build_demo_scene.py
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore

from core.generator import build_avatar
from core.presets_manager import load_preset


def _mat(name: str, color: tuple[float, float, float, float], roughness: float = 0.6, metallic: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def setup_studio_environment() -> None:
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("Studio_World")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.16, 0.21, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # Podium studio
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.72, depth=0.06, location=(0.0, 0.0, -0.03))
    podium = bpy.context.active_object
    podium.name = "Studio_Podium"
    podium.data.materials.append(_mat("Studio_Podium_Mat", (0.09, 0.10, 0.13, 1.0), roughness=0.35, metallic=0.2))

    bpy.ops.mesh.primitive_torus_add(major_radius=0.73, minor_radius=0.012, location=(0.0, 0.0, 0.0))
    ring = bpy.context.active_object
    ring.name = "Studio_Podium_Ring"
    ring.data.materials.append(_mat("Studio_Gold_Mat", (0.85, 0.62, 0.18, 1.0), roughness=0.22, metallic=0.88))

    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, -0.06))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    floor.data.materials.append(_mat("Studio_Floor_Mat", (0.12, 0.13, 0.17, 1.0), roughness=0.80))

    if bpy.data.objects.get("Studio_Cam") is None:
        bpy.ops.object.camera_add(location=(0.0, -2.75, 1.08), rotation=(1.48, 0.0, 0.0))
        cam = bpy.context.active_object
        cam.name = "Studio_Cam"
        bpy.context.scene.camera = cam

    bpy.ops.object.light_add(type="AREA", location=(2.0, -2.2, 2.3))
    key = bpy.context.active_object
    key.name = "Studio_Key_Light"
    key.data.energy = 280.0
    key.data.size = 1.6
    key.data.color = (1.0, 0.96, 0.90)

    bpy.ops.object.light_add(type="AREA", location=(-2.0, -1.6, 1.6))
    fill = bpy.context.active_object
    fill.name = "Studio_Fill_Light"
    fill.data.energy = 120.0
    fill.data.size = 2.0
    fill.data.color = (0.82, 0.90, 1.0)

    bpy.ops.object.light_add(type="AREA", location=(0.0, 2.0, 2.1))
    rim = bpy.context.active_object
    rim.name = "Studio_Rim_Light"
    rim.data.energy = 200.0
    rim.data.size = 1.4
    rim.data.color = (1.0, 0.85, 0.60)


def add_idle_wave_animation(armature: bpy.types.Object) -> None:
    """Ajoute une animation fluide de respiration, regard et salut sur le rig Mixamo."""
    if armature is None or armature.type != "ARMATURE":
        return

    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="POSE")

    pose = armature.pose.bones
    spine = pose.get("mixamorig:Spine1")
    head = pose.get("mixamorig:Head")
    r_arm = pose.get("mixamorig:RightArm")
    r_forearm = pose.get("mixamorig:RightForeArm")

    def _key_rot(bone, frame: int, euler_xyz: tuple[float, float, float]) -> None:
        if bone is None:
            return
        bone.rotation_mode = "XYZ"
        bone.rotation_euler = euler_xyz
        bone.keyframe_insert(data_path="rotation_euler", frame=frame)

    # Respiration legere + tour de tete (frames 1..120)
    for frame, s_x, h_z in (
        (1, 0.0, 0.0),
        (30, math.radians(2.5), math.radians(-8.0)),
        (60, 0.0, math.radians(6.0)),
        (90, math.radians(2.5), math.radians(-5.0)),
        (120, 0.0, 0.0),
    ):
        _key_rot(spine, frame, (s_x, 0.0, 0.0))
        _key_rot(head, frame, (0.0, 0.0, h_z))

    # Geste de salut amical avec le bras droit
    for frame, arm_z, fore_z in (
        (1, 0.0, 0.0),
        (20, math.radians(-55.0), math.radians(-45.0)),
        (40, math.radians(-62.0), math.radians(-70.0)),
        (55, math.radians(-58.0), math.radians(-40.0)),
        (70, math.radians(-62.0), math.radians(-70.0)),
        (90, math.radians(-55.0), math.radians(-45.0)),
        (120, 0.0, 0.0),
    ):
        _key_rot(r_arm, frame, (0.0, 0.0, arm_z))
        _key_rot(r_forearm, frame, (0.0, 0.0, fore_z))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 120
    bpy.context.scene.frame_set(35)


def configure_viewport() -> None:
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        space.shading.type = "MATERIAL"
                        space.show_region_ui = True


def main() -> None:
    base_blend = ROOT / "assets" / "base" / "base_humanoid.blend"
    if not base_blend.exists():
        raise FileNotFoundError(
            "Executez d'abord scripts/build_base_assets.py pour creer base_humanoid.blend."
        )

    cfg = load_preset("personnage_a")
    build_avatar(cfg, base_blend_path=base_blend)
    armature = bpy.data.objects.get("Mboa_Armature_Mixamo")

    setup_studio_environment()
    add_idle_wave_animation(armature)
    configure_viewport()

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"

    out_scene = ROOT / "scenes" / "demo_mboa.blend"
    out_scene.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_scene))
    print(f"Scene de demonstration animee enregistree : {out_scene}")


if __name__ == "__main__":
    main()

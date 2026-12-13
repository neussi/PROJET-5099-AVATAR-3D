"""Script Blender headless pour generer la scene de demonstration studio.

Usage :
    blender --background --python scripts/build_demo_scene.py
"""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore

from core.generator import build_avatar
from core.presets_manager import load_preset


def setup_studio_lighting() -> None:
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("Studio_World")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.16, 0.18, 0.22, 1.0)
        bg.inputs["Strength"].default_value = 0.8

    if bpy.data.objects.get("Studio_Cam") is None:
        bpy.ops.object.camera_add(location=(0.0, -2.6, 1.05), rotation=(1.50, 0.0, 0.0))
        cam = bpy.context.active_object
        cam.name = "Studio_Cam"
        bpy.context.scene.camera = cam

    bpy.ops.object.light_add(type="AREA", location=(1.8, -2.0, 2.2))
    key_light = bpy.context.active_object
    key_light.name = "Studio_Key_Light"
    key_light.data.energy = 260.0
    key_light.data.size = 1.5

    bpy.ops.object.light_add(type="AREA", location=(-1.8, -1.5, 1.5))
    fill_light = bpy.context.active_object
    fill_light.name = "Studio_Fill_Light"
    fill_light.data.energy = 110.0
    fill_light.data.size = 2.0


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
    setup_studio_lighting()
    configure_viewport()

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"

    out_scene = ROOT / "scenes" / "demo_mboa.blend"
    out_scene.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_scene))
    print(f"Scene de demonstration enregistree : {out_scene}")


if __name__ == "__main__":
    main()

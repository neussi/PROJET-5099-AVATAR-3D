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
    bpy.ops.object.light_add(type="AREA", location=(2.5, -2.5, 2.5))
    key_light = bpy.context.active_object
    key_light.name = "Studio_Key_Light"
    key_light.data.energy = 250.0

    bpy.ops.object.light_add(type="AREA", location=(-2.5, -1.5, 1.8))
    fill_light = bpy.context.active_object
    fill_light.name = "Studio_Fill_Light"
    fill_light.data.energy = 100.0


def main() -> None:
    base_blend = ROOT / "assets" / "base" / "base_humanoid.blend"
    if not base_blend.exists():
        raise FileNotFoundError(
            "Executez d'abord scripts/build_base_assets.py pour creer base_humanoid.blend."
        )

    cfg = load_preset("personnage_a")
    build_avatar(cfg, base_blend_path=base_blend)
    setup_studio_lighting()

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"

    out_scene = ROOT / "scenes" / "demo_mboa.blend"
    out_scene.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_scene))
    print(f"Scene de demonstration enregistree : {out_scene}")


if __name__ == "__main__":
    main()

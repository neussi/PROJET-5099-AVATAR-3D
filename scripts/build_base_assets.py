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

from scripts.assets_builder import (
    create_accessories,
    create_all_hairstyles,
    create_all_outfits,
    create_skin_material,
)
from scripts.mesh_builder import (
    _build_stylized_body_mesh,
    add_eye_spheres,
    add_shape_keys,
    assign_proximity_weights,
    create_mixamo_armature,
)


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mesh = _build_stylized_body_mesh()
    body = bpy.data.objects.new("Mboa_Base_Body", mesh)
    bpy.context.collection.objects.link(body)
    bpy.context.view_layer.objects.active = body
    body.data.materials.append(create_skin_material())

    add_eye_spheres(body)
    add_shape_keys(body)

    armature = create_mixamo_armature()
    assign_proximity_weights(body, armature)

    create_all_hairstyles()
    create_all_outfits()
    create_accessories()

    out_path = ROOT / "assets" / "base" / "base_humanoid.blend"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
    print(f"Base asset enregistre : {out_path}")


if __name__ == "__main__":
    main()

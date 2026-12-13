"""Genere la scene multi-personnages du court metrage pilote (3 avatars cote a cote).

Usage :
    blender --background --python scripts/build_pilot_scene.py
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
from scripts.build_demo_scene import add_idle_wave_animation, configure_viewport, setup_studio_environment


def main() -> None:
    base_blend = ROOT / "assets" / "base" / "base_humanoid.blend"
    if not base_blend.exists():
        raise FileNotFoundError("base_humanoid.blend introuvable.")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_studio_environment()

    # Agrandir le podium pour accueillir les 3 personnages
    podium = bpy.data.objects.get("Studio_Podium")
    ring = bpy.data.objects.get("Studio_Podium_Ring")
    if podium:
        podium.scale = (2.4, 1.4, 1.0)
    if ring:
        ring.scale = (2.4, 1.4, 1.0)

    placements = [
        ("personnage_a", -0.95, 0.0),
        ("personnage_b", 0.0, 0.15),
        ("personnage_c", 0.95, 0.0),
    ]

    for preset_name, x_offset, y_offset in placements:
        cfg = load_preset(preset_name)
        with bpy.data.libraries.load(str(base_blend), link=False) as (data_from, data_to):
            data_to.objects = list(data_from.objects)

        temp_col = bpy.data.collections.new(f"Col_{cfg.name}")
        bpy.context.scene.collection.children.link(temp_col)
        for obj in data_to.objects:
            if obj is not None:
                temp_col.objects.link(obj)

        # Appliquer les parametres sur l'instance courante
        body = next((o for o in temp_col.objects if o.name.startswith("Mboa_Base_Body")), None)
        arm = next((o for o in temp_col.objects if o.name.startswith("Mboa_Armature_Mixamo")), None)
        if body is not None:
            from core.generator import apply_morphology, apply_skin_shader
            apply_morphology(body, cfg)
            apply_skin_shader(body, cfg)

        # Activer la coiffure et la tenue correspondantes dans cette collection
        from core.generator import HAIR_OBJECT_MAP, OUTFIT_OBJECT_MAP
        target_hair = HAIR_OBJECT_MAP.get(cfg.hair.style)
        target_outfit = OUTFIT_OBJECT_MAP.get(cfg.outfit.style)
        for obj in temp_col.objects:
            if obj.name.startswith("Hair_"):
                show = target_hair is not None and obj.name.startswith(target_hair)
                obj.hide_viewport = not show
                obj.hide_render = not show
            elif obj.name.startswith("Outfit_"):
                show = target_outfit is not None and obj.name.startswith(target_outfit)
                obj.hide_viewport = not show
                obj.hide_render = not show
                if body is not None:
                    base_outfit_name = obj.name.split(".")[0]
                    mask_mod = body.modifiers.get(f"Mask_{base_outfit_name}")
                    if mask_mod is not None:
                        mask_mod.show_viewport = show
                        mask_mod.show_render = show

        if arm is not None:
            arm.location = (x_offset, y_offset, 0.0)
            add_idle_wave_animation(arm)

    cam = bpy.data.objects.get("Studio_Cam")
    if cam is not None:
        cam.location = (0.0, -6.2, 1.08)
        cam.rotation_euler = (1.5708, 0.0, 0.0)

    configure_viewport()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = str(ROOT / "renders" / "showcase_3_personnages.png")
    bpy.ops.render.render(write_still=True)

    scene.render.engine = "BLENDER_EEVEE_NEXT" if bpy.app.version < (5, 0, 0) else "BLENDER_EEVEE"
    out_scene = ROOT / "scenes" / "court_metrage_pilote.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out_scene))
    print(f"Scene multi-personnages enregistree : {out_scene}")


if __name__ == "__main__":
    main()

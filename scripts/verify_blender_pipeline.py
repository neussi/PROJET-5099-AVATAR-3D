"""Test d'integration complet dans Blender 4.x : add-on, topologie, rig, exports et rendus.

Usage :
    blender --background --python scripts/verify_blender_pipeline.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore

from core.cli import package_blender_addon
from core.exporter import export_avatar
from core.generator import build_avatar
from core.nlp_parser import parse_description
from core.presets_manager import load_preset
from core.rigging import validate_mixamo_armature
from core.schema import ExportConfig


def check_topology(body_obj: bpy.types.Object) -> None:
    polys = body_obj.data.polygons
    total = len(polys)
    quads = sum(1 for p in polys if len(p.vertices) == 4)
    ngons = sum(1 for p in polys if len(p.vertices) > 4)
    print(f"Topologie Mboa_Base_Body : {total} faces, {quads} quads, {ngons} n-gones")
    assert total > 0
    assert quads / total >= 0.85


def setup_camera_and_lights() -> None:
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("Studio_World")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.16, 0.18, 0.22, 1.0)
        bg.inputs["Strength"].default_value = 0.8

    if bpy.data.objects.get("Demo_Cam") is None:
        bpy.ops.object.camera_add(location=(0.0, -2.6, 1.05), rotation=(1.50, 0.0, 0.0))
        cam = bpy.context.active_object
        cam.name = "Demo_Cam"
        bpy.context.scene.camera = cam

    if bpy.data.objects.get("Demo_Key_Light") is None:
        bpy.ops.object.light_add(type="AREA", location=(1.8, -2.0, 2.2))
        key = bpy.context.active_object
        key.name = "Demo_Key_Light"
        key.data.energy = 260.0
        key.data.size = 1.5

    if bpy.data.objects.get("Demo_Fill_Light") is None:
        bpy.ops.object.light_add(type="AREA", location=(-1.8, -1.5, 1.5))
        fill = bpy.context.active_object
        fill.name = "Demo_Fill_Light"
        fill.data.energy = 110.0
        fill.data.size = 2.0

    if bpy.data.objects.get("Demo_Rim_Light") is None:
        bpy.ops.object.light_add(type="AREA", location=(0.0, 1.8, 2.0))
        rim = bpy.context.active_object
        rim.name = "Demo_Rim_Light"
        rim.data.energy = 180.0
        rim.data.size = 1.5


def render_preview(filename: str) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
    out_path = ROOT / "renders" / filename
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    t0 = time.perf_counter()

    # 1. Tester l'installation de l'add-on package
    zip_path = package_blender_addon()
    bpy.ops.preferences.addon_install(filepath=str(zip_path), overwrite=True)
    bpy.ops.preferences.addon_enable(module="mboa_avatar_3d")

    # 2. Ouvrir le base mesh
    base_blend = ROOT / "assets" / "base" / "base_humanoid.blend"
    bpy.ops.wm.open_mainfile(filepath=str(base_blend))

    body = bpy.data.objects["Mboa_Base_Body"]
    armature = bpy.data.objects["Mboa_Armature_Mixamo"]

    check_topology(body)
    missing_bones = validate_mixamo_armature(armature)
    assert not missing_bones, f"Os Mixamo manquants : {missing_bones}"

    # 3. Tester l'operateur add-on GenerateFromText + Export FBX/OBJ/glTF
    props = bpy.context.scene.mboa_avatar
    props.avatar_name = "Recette_Live"
    props.description_text = (
        "Femme de 28 ans, carnation ambree, cheveux courts en afro naturel, morphologie athletique"
    )
    bpy.ops.mboa.generate_from_text()
    bpy.ops.mboa.create_variant()

    # Selectionner corps + armature pour export
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    armature.select_set(True)
    bpy.context.view_layer.objects.active = armature

    cfg = parse_description(props.description_text, name="Recette_Live")
    exported = export_avatar(cfg, ExportConfig(formats=["gltf", "fbx", "obj"], output_dir="exports"))
    for f in exported:
        assert f.exists() and f.stat().st_size > 0, f"Export vide : {f}"
        print(f"Export verifie : {f} ({f.stat().st_size} octets)")

    # 4. Rendre les 3 personnages de l'Annexe 7.2 + vue de dos de personnage_a
    setup_camera_and_lights()
    for preset_name in ("personnage_a", "personnage_b", "personnage_c"):
        p_cfg = load_preset(preset_name)
        build_avatar(p_cfg)
        render_preview(f"preview_{preset_name}.png")

    cam = bpy.data.objects.get("Demo_Cam")
    if cam is not None:
        build_avatar(load_preset("personnage_a"))
        cam.location = (0.0, 2.5, 1.15)
        cam.rotation_euler = (1.50, 0.0, 3.14159)
        render_preview("preview_personnage_a_back.png")

    elapsed = time.perf_counter() - t0
    print(f"Pipeline Blender complet verifie avec succes en {elapsed:.2f}s")


if __name__ == "__main__":
    main()

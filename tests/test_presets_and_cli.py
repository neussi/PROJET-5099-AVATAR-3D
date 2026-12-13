"""Tests de couverture des presets de diversite, variantes, exports et packaging."""

from pathlib import Path
import zipfile

from core.cli import package_blender_addon
from core.exporter import build_export_path
from core.presets_manager import create_variant, list_presets, load_preset, save_preset
from core.schema import ExportConfig, HairStyleId, OutfitStyleId


def test_minimum_ten_presets_and_diversity_coverage():
    preset_paths = list_presets()
    assert len(preset_paths) >= 10

    configs = [load_preset(p) for p in preset_paths]
    melanins = [c.skin.melanin for c in configs]
    hairs = {c.hair.style for c in configs}
    outfits = {c.outfit.style for c in configs}
    ages = [c.age for c in configs]

    assert min(melanins) <= 0.40
    assert max(melanins) >= 0.85
    assert hairs == set(HairStyleId)
    assert outfits == set(OutfitStyleId)
    assert min(ages) <= 20
    assert max(ages) >= 55


def test_create_variant_and_save_preset(tmp_path: Path):
    base = load_preset("personnage_a")
    var = create_variant(
        base,
        variant_suffix="senior",
        age_delta=25,
        hair_style=HairStyleId.LOCKS_SHORT,
        outfit_style=OutfitStyleId.TRADITIONAL_PAGNE,
    )
    assert var.name == "Personnage_A_Boissons_senior"
    assert var.age == base.age + 25
    assert var.hair.style == HairStyleId.LOCKS_SHORT
    assert var.outfit.style == OutfitStyleId.TRADITIONAL_PAGNE

    saved = save_preset(var, presets_dir=tmp_path)
    assert saved.exists()
    reloaded = load_preset(saved)
    assert reloaded.name == var.name


def test_export_path_organization():
    cfg = load_preset("personnage_b")
    exp_cfg = ExportConfig(formats=["fbx", "gltf"], output_dir="exports")
    fbx_path = build_export_path(cfg, exp_cfg, "fbx")
    glb_path = build_export_path(cfg, exp_cfg, "gltf")

    assert fbx_path.parts[0] == "exports"
    assert fbx_path.parts[1] == "Personnage_B_Patriarche"
    assert fbx_path.suffix == ".fbx"
    assert glb_path.suffix == ".glb"


def test_package_blender_addon(tmp_path: Path):
    zip_file = package_blender_addon(tmp_path / "mboa_addon.zip")
    assert zip_file.exists()
    with zipfile.ZipFile(zip_file, "r") as zf:
        names = zf.namelist()
        assert "mboa_avatar_3d/__init__.py" in names
        assert "mboa_avatar_3d/blender_addon/__init__.py" in names
        assert "mboa_avatar_3d/core/schema.py" in names
        assert "mboa_avatar_3d/core/nlp_parser.py" in names


def test_package_blender_addon_inclut_les_presets(tmp_path: Path):
    """Une fois installe, l'add-on cherche ses presets dans mboa_avatar_3d/presets/."""
    zip_file = package_blender_addon(tmp_path / "mboa_addon.zip")
    with zipfile.ZipFile(zip_file, "r") as zf:
        names = set(zf.namelist())
    presets = list_presets()
    assert presets
    for preset in presets:
        assert f"mboa_avatar_3d/presets/{preset.name}" in names

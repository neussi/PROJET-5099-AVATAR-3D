"""Tests de couverture des presets de diversite, variantes, exports et packaging."""

import ast
import json
import zipfile
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

from core.cli import package_blender_addon
from core.exporter import build_export_path
from core.presets_manager import (
    UI_FIELDS,
    apply_ui_overrides,
    config_from_ui,
    create_variant,
    find_preset,
    list_all_presets,
    list_presets,
    load_preset,
    save_preset,
)
from core.schema import AGE_MAX, AGE_MIN, AvatarConfig, ExportConfig, HairStyleId, OutfitStyleId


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


def test_package_blender_addon_n_occupe_pas_les_noms_globaux(tmp_path: Path):
    """L'add-on installe ne doit pas prendre les noms `core` ou `blender_addon` dans sys.modules.

    Sinon, dans Blender, sa copie de `core` masque celle du depot pour le serveur web et les
    scripts : tous leurs `from core... import` chargeraient l'ancienne version de l'add-on.
    """
    zip_file = package_blender_addon(tmp_path / "mboa_addon.zip")
    imports_absolus = []
    with zipfile.ZipFile(zip_file, "r") as zf:
        root_init = zf.read("mboa_avatar_3d/__init__.py").decode("utf-8")
        for name in zf.namelist():
            if not name.endswith(".py"):
                continue
            tree = ast.parse(zf.read(name).decode("utf-8"), filename=name)
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.level == 0:
                    modules = [node.module or ""]
                elif isinstance(node, ast.Import):
                    modules = [alias.name for alias in node.names]
                else:
                    continue
                for module in modules:
                    if module.split(".")[0] in {"core", "blender_addon"}:
                        imports_absolus.append(f"{name}:{node.lineno} {module}")
    assert imports_absolus == []
    assert "sys.path" not in root_init


def test_apply_ui_overrides_conserve_les_champs_absents_de_l_interface():
    base = load_preset("preset_04_mama_marche")
    cfg = apply_ui_overrides(base.to_dict(), {"skin.melanin": 0.5, "hair.style": "afro_long"})
    assert cfg.skin.melanin == 0.5
    assert cfg.hair.style == HairStyleId.AFRO_LONG
    assert cfg.gender_presentation == base.gender_presentation
    assert cfg.morphology.hip_width == base.morphology.hip_width
    assert cfg.facial_traits.jaw_width == base.facial_traits.jaw_width
    assert cfg.outfit.primary_color_hex == base.outfit.primary_color_hex


def test_apply_ui_overrides_arrondit_les_flottants_32_bits_de_blender():
    base = load_preset("preset_04_mama_marche")
    cfg = apply_ui_overrides(base.to_dict(), {"skin.melanin": 0.800000011920929})
    assert cfg.skin.melanin == 0.8


def test_apply_ui_overrides_ne_modifie_pas_la_base():
    base_dict = load_preset("personnage_a").to_dict()
    copie = deepcopy(base_dict)
    apply_ui_overrides(base_dict, {"age": 60, "skin.melanin": 0.9})
    assert base_dict == copie


def _panneau(cfg, config_json: str, **changements) -> SimpleNamespace:
    """Imite le panneau Blender : un attribut par curseur + la config JSON memorisee."""
    data = cfg.to_dict()
    valeurs = {}
    for prop, path in UI_FIELDS.items():
        valeur = data
        for part in path.split("."):
            valeur = valeur[part]
        valeurs[prop] = valeur
    valeurs.update(changements)
    return SimpleNamespace(config_json=config_json, **valeurs)


def test_config_from_ui_applique_les_curseurs_sur_la_config_chargee():
    preset = load_preset("personnage_b")
    panneau = _panneau(preset, json.dumps(preset.to_dict()), melanin=0.1, body_weight=0.95)

    cfg = config_from_ui(panneau)

    assert cfg.skin.melanin == 0.1
    assert cfg.morphology.body_weight == 0.95
    # Champ absent du panneau : conserve depuis le preset charge.
    assert cfg.morphology.shoulder_width == preset.morphology.shoulder_width


def test_config_from_ui_sans_config_chargee_part_des_valeurs_par_defaut():
    panneau = _panneau(AvatarConfig(), "", melanin=0.2)

    cfg = config_from_ui(panneau)

    assert cfg.skin.melanin == 0.2
    assert cfg.morphology.shoulder_width == AvatarConfig().morphology.shoulder_width


@pytest.mark.parametrize(
    ("age", "delta", "attendu"),
    [
        (2, 0, 2),  # un bebe reste un bebe
        (3, 5, 8),
        (92, 0, 92),  # un senior de 92 ans garde son age
        (88, 5, 93),
        (93, 5, AGE_MAX),  # on ne depasse pas la limite du schema
        (4, -10, AGE_MIN),
    ],
)
def test_create_variant_respecte_les_limites_d_age_du_schema(age, delta, attendu):
    variante = create_variant(AvatarConfig(age=age), age_delta=delta)
    assert variante.age == attendu


def _ecrire_presets(dossier: Path, *noms: str) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in noms:
        save_preset(AvatarConfig(name=nom), presets_dir=dossier)


def test_list_all_presets_ajoute_les_presets_perso(tmp_path: Path):
    officiels, perso = tmp_path / "officiels", tmp_path / "perso"
    _ecrire_presets(officiels, "alpha", "beta")
    _ecrire_presets(perso, "gamma", "beta")

    presets = list_all_presets(perso, presets_dir=officiels)

    assert [p.stem for p in presets] == ["alpha", "beta", "gamma"]
    # Meme nom : la version perso remplace l'officielle.
    assert presets[1].parent == perso


def test_list_all_presets_sans_dossier_perso(tmp_path: Path):
    officiels = tmp_path / "officiels"
    _ecrire_presets(officiels, "alpha")
    assert [p.stem for p in list_all_presets(tmp_path / "absent", presets_dir=officiels)] == ["alpha"]


def test_find_preset_cherche_d_abord_les_presets_perso(tmp_path: Path):
    officiels, perso = tmp_path / "officiels", tmp_path / "perso"
    _ecrire_presets(officiels, "alpha", "beta")
    _ecrire_presets(perso, "beta")

    assert find_preset("beta", perso, presets_dir=officiels).parent == perso
    assert find_preset("alpha", perso, presets_dir=officiels).parent == officiels
    with pytest.raises(FileNotFoundError):
        find_preset("inconnu", perso, presets_dir=officiels)

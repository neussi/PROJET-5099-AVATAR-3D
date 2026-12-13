"""Tests de validation du schema AvatarConfig et des presets JSON."""

from pathlib import Path

from core.schema import AvatarConfig


def test_default_avatar_config():
    cfg = AvatarConfig()
    assert cfg.age == 28
    assert 0.0 <= cfg.skin.melanin <= 1.0


def test_presets_are_valid():
    presets_dir = Path("presets")
    preset_files = list(presets_dir.glob("*.json"))
    assert len(preset_files) >= 3
    for preset_file in preset_files:
        cfg = AvatarConfig.from_json_file(preset_file)
        assert cfg.name
        assert cfg.description

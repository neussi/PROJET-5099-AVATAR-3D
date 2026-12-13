"""Moteur Python de generation d'avatars 3D pour Studio Mboa Motion."""

from core.nlp_parser import parse_description
from core.presets_manager import create_variant, list_presets, load_preset, save_preset
from core.schema import AvatarConfig

__all__ = [
    "AvatarConfig",
    "create_variant",
    "list_presets",
    "load_preset",
    "parse_description",
    "save_preset",
]

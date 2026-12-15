"""Gestionnaire de presets et de variantes d'avatars en un clic."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from core.schema import AGE_MAX, AGE_MIN, AvatarConfig, HairStyleId, OutfitStyleId

DEFAULT_PRESETS_DIR = Path(__file__).resolve().parent.parent / "presets"


def apply_ui_overrides(base: dict[str, Any], overrides: dict[str, Any]) -> AvatarConfig:
    """Applique les valeurs de l'interface sur une configuration complete.

    `overrides` associe un chemin pointe ("skin.melanin") a sa nouvelle valeur. Les champs
    absents de `overrides` gardent leur valeur de `base` : rien n'est perdu a la sauvegarde.
    Les flottants sont arrondis a 4 decimales, car Blender les stocke sur 32 bits
    (0.8 y devient 0.800000011920929).
    """
    data = deepcopy(base)
    for path, value in overrides.items():
        *parents, key = path.split(".")
        target = data
        for parent in parents:
            target = target[parent]
        target[key] = round(value, 4) if isinstance(value, float) else value
    return AvatarConfig.from_dict(data)


# Propriete du panneau de l'add-on -> chemin du champ dans AvatarConfig.
UI_FIELDS = {
    "avatar_name": "name",
    "description_text": "description",
    "age": "age",
    "melanin": "skin.melanin",
    "undertone": "skin.undertone",
    "height_scale": "morphology.height_scale",
    "body_weight": "morphology.body_weight",
    "muscularity": "morphology.muscularity",
    "face_roundness": "facial_traits.face_roundness",
    "nose_width": "facial_traits.nose_width",
    "lip_fullness": "facial_traits.lip_fullness",
    "hair_style": "hair.style",
    "outfit_style": "outfit.style",
    "outfit_primary_color": "outfit.primary_color_hex",
    "outfit_secondary_color": "outfit.secondary_color_hex",
}


def config_from_ui(props: Any) -> AvatarConfig:
    """Construit la configuration a partir des curseurs du panneau.

    Repart de la derniere configuration chargee (`props.config_json`), ou des valeurs
    par defaut si rien n'a ete charge, puis y applique les valeurs des curseurs.
    """
    base = json.loads(props.config_json) if props.config_json else AvatarConfig().to_dict()
    overrides = {path: getattr(props, prop) for prop, path in UI_FIELDS.items()}
    return apply_ui_overrides(base, overrides)


def list_presets(presets_dir: str | Path = DEFAULT_PRESETS_DIR) -> list[Path]:
    """Retourne la liste triee des fichiers presets JSON disponibles."""
    directory = Path(presets_dir)
    if not directory.exists():
        return []
    return sorted(directory.glob("*.json"))


def list_all_presets(user_dir: str | Path, presets_dir: str | Path = DEFAULT_PRESETS_DIR) -> list[Path]:
    """Presets officiels + presets perso de l'artiste, tries par nom.

    Les presets perso vivent hors du dossier de l'add-on (sinon une mise a jour ou une
    desinstallation les ecrase). A nom egal, le preset perso remplace l'officiel.
    """
    by_stem = {path.stem: path for path in list_presets(presets_dir)}
    by_stem.update({path.stem: path for path in list_presets(user_dir)})
    return [by_stem[stem] for stem in sorted(by_stem)]


def find_preset(name: str, user_dir: str | Path, presets_dir: str | Path = DEFAULT_PRESETS_DIR) -> Path:
    """Chemin du preset `name`, cherche d'abord dans les presets perso puis les officiels."""
    for directory in (user_dir, presets_dir):
        candidate = Path(directory) / f"{name}.json"
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"Preset introuvable : {name}")


def load_preset(name_or_path: str | Path, presets_dir: str | Path = DEFAULT_PRESETS_DIR) -> AvatarConfig:
    """Charge un preset par son nom (sans extension) ou son chemin complet."""
    candidate = Path(name_or_path)
    if candidate.exists():
        return AvatarConfig.from_json_file(candidate)

    stem = candidate.stem
    target = Path(presets_dir) / f"{stem}.json"
    if not target.exists():
        raise FileNotFoundError(f"Preset introuvable : {target}")
    return AvatarConfig.from_json_file(target)


def save_preset(config: AvatarConfig, presets_dir: str | Path = DEFAULT_PRESETS_DIR) -> Path:
    """Sauvegarde une configuration comme preset reutilisable."""
    safe_stem = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in config.name.lower())
    target = Path(presets_dir) / f"{safe_stem}.json"
    return config.to_json_file(target)


def create_variant(
    base: AvatarConfig,
    variant_suffix: str = "var",
    age_delta: int = 0,
    hair_style: HairStyleId | None = None,
    outfit_style: OutfitStyleId | None = None,
    melanin_delta: float = 0.0,
) -> AvatarConfig:
    """Cree une variante d'un personnage existant sans alterer l'original."""
    data = deepcopy(base.to_dict())
    data["name"] = f"{base.name}_{variant_suffix}"[:64]
    data["age"] = max(AGE_MIN, min(AGE_MAX, base.age + age_delta))
    data["skin"]["melanin"] = max(0.0, min(1.0, round(base.skin.melanin + melanin_delta, 3)))
    if hair_style is not None:
        data["hair"]["style"] = hair_style.value
    if outfit_style is not None:
        data["outfit"]["style"] = outfit_style.value
    return AvatarConfig.from_dict(data)

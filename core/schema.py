"""Schema de donnees unifie pour la configuration d'un avatar 3D."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

# Limites d'age apparent (bebes a seniors), partagees par la validation et les variantes.
AGE_MIN = 0
AGE_MAX = 95


class GenderPresentation(str, Enum):
    FEMININE = "feminine"
    MASCULINE = "masculine"
    NEUTRAL = "neutral"


class HairStyleId(str, Enum):
    SHAVED = "shaved"
    AFRO_SHORT = "afro_short"
    AFRO_LONG = "afro_long"
    BRAIDS_SHORT = "braids_short"
    BRAIDS_LONG = "braids_long"
    LOCKS_SHORT = "locks_short"
    LOCKS_LONG = "locks_long"
    SHORT_FADE = "short_fade"


class OutfitStyleId(str, Enum):
    CONTEMPORARY_CASUAL = "contemporary_casual"
    CONTEMPORARY_URBAN = "contemporary_urban"
    CONTEMPORARY_SPORT = "contemporary_sport"
    TRADITIONAL_BOUBOU = "traditional_boubou"
    TRADITIONAL_PAGNE = "traditional_pagne"
    TRADITIONAL_SANDJA = "traditional_sandja"
    TRADITIONAL_TOGHU = "traditional_toghu"
    TRADITIONAL_OBOM_CEREMONIE = "traditional_obom_ceremonie"
    TRADITIONAL_NDOP_MODERNE = "traditional_ndop_moderne"
    TRADITIONAL_PAGNE_MAYAFI = "traditional_pagne_mayafi"
    CONTEMPORARY_WAX = "contemporary_wax"
    TRADITIONAL_BAMOUN = "traditional_bamoun"


def _check_range(name: str, value: float, low: float, high: float) -> None:
    if not (low <= value <= high):
        raise ValueError(f"{name} doit etre compris entre {low} et {high} (recu: {value}).")


def _check_hex(name: str, value: str) -> None:
    if not re.match(r"^#[0-9A-Fa-f]{6}$", value):
        raise ValueError(f"{name} doit etre une couleur hexadecimale valide (recu: {value}).")


@dataclass
class SkinConfig:
    """Parametres continus pour le shader procedural de carnation."""

    melanin: float = 0.65
    undertone: float = 0.15
    roughness: float = 0.45

    def __post_init__(self) -> None:
        _check_range("melanin", self.melanin, 0.0, 1.0)
        _check_range("undertone", self.undertone, -1.0, 1.0)
        _check_range("roughness", self.roughness, 0.1, 0.9)


@dataclass
class MorphologyConfig:
    """Curseurs de morphologie corporelle."""

    height_scale: float = 1.0
    body_weight: float = 0.35
    muscularity: float = 0.35
    shoulder_width: float = 0.5
    hip_width: float = 0.5

    def __post_init__(self) -> None:
        _check_range("height_scale", self.height_scale, 0.80, 1.20)
        _check_range("body_weight", self.body_weight, 0.0, 1.0)
        _check_range("muscularity", self.muscularity, 0.0, 1.0)
        _check_range("shoulder_width", self.shoulder_width, 0.0, 1.0)
        _check_range("hip_width", self.hip_width, 0.0, 1.0)


@dataclass
class FacialTraitsConfig:
    """Curseurs des traits du visage."""

    face_roundness: float = 0.5
    jaw_width: float = 0.5
    cheekbone_height: float = 0.5
    nose_width: float = 0.55
    nose_bridge: float = 0.5
    lip_fullness: float = 0.6
    eye_size: float = 0.5

    def __post_init__(self) -> None:
        for fname in (
            "face_roundness",
            "jaw_width",
            "cheekbone_height",
            "nose_width",
            "nose_bridge",
            "lip_fullness",
            "eye_size",
        ):
            _check_range(fname, getattr(self, fname), 0.0, 1.0)


@dataclass
class HairConfig:
    """Configuration de la chevelure."""

    style: HairStyleId = HairStyleId.AFRO_SHORT
    color_hex: str = "#1A1412"

    def __post_init__(self) -> None:
        self.style = HairStyleId(self.style)
        _check_hex("color_hex", self.color_hex)


@dataclass
class OutfitConfig:
    """Configuration vestimentaire modulaire."""

    style: OutfitStyleId = OutfitStyleId.CONTEMPORARY_CASUAL
    primary_color_hex: str = "#2B4C7E"
    secondary_color_hex: str = "#D9A441"
    accessories: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.style = OutfitStyleId(self.style)
        _check_hex("primary_color_hex", self.primary_color_hex)
        _check_hex("secondary_color_hex", self.secondary_color_hex)


@dataclass
class ExportConfig:
    """Parametres d'export multi-format."""

    formats: list[str] = field(default_factory=lambda: ["gltf", "fbx"])
    include_mixamo_rig: bool = True
    output_dir: str = "exports"

    def __post_init__(self) -> None:
        allowed = {"fbx", "obj", "gltf"}
        for fmt in self.formats:
            if fmt not in allowed:
                raise ValueError(f"Format non supporte: {fmt}")


@dataclass
class AvatarConfig:
    """Configuration complete d'un avatar 3D parametrique."""

    name: str = "Avatar_Mboa_01"
    description: str = ""
    gender_presentation: GenderPresentation = GenderPresentation.NEUTRAL
    age: int = 28
    skin: SkinConfig = field(default_factory=SkinConfig)
    morphology: MorphologyConfig = field(default_factory=MorphologyConfig)
    facial_traits: FacialTraitsConfig = field(default_factory=FacialTraitsConfig)
    hair: HairConfig = field(default_factory=HairConfig)
    outfit: OutfitConfig = field(default_factory=OutfitConfig)

    def __post_init__(self) -> None:
        if not (1 <= len(self.name) <= 64):
            raise ValueError("name doit contenir entre 1 et 64 caracteres.")
        self.gender_presentation = GenderPresentation(self.gender_presentation)
        _check_range("age", float(self.age), AGE_MIN, AGE_MAX)

    def to_dict(self) -> dict[str, Any]:
        """Convertit la configuration en dictionnaire serialisable."""
        raw = asdict(self)
        raw["gender_presentation"] = self.gender_presentation.value
        raw["hair"]["style"] = self.hair.style.value
        raw["outfit"]["style"] = self.outfit.style.value
        return raw

    def to_json_file(self, path: str | Path) -> Path:
        """Enregistre la configuration au format JSON."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return target

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> AvatarConfig:
        """Construit une configuration validee depuis un dictionnaire."""
        from core.outfits import couleurs_defaut

        genre = GenderPresentation(raw.get("gender_presentation", GenderPresentation.NEUTRAL))
        tenue = dict(raw.get("outfit", {}))
        style = OutfitStyleId(tenue.get("style", OutfitStyleId.CONTEMPORARY_CASUAL))
        principale, secondaire = couleurs_defaut(style, genre)
        tenue.setdefault("primary_color_hex", principale)
        tenue.setdefault("secondary_color_hex", secondaire)
        return cls(
            name=raw.get("name", "Avatar_Mboa_01"),
            description=raw.get("description", ""),
            gender_presentation=genre,
            age=int(raw.get("age", 28)),
            skin=SkinConfig(**raw.get("skin", {})),
            morphology=MorphologyConfig(**raw.get("morphology", {})),
            facial_traits=FacialTraitsConfig(**raw.get("facial_traits", {})),
            hair=HairConfig(**raw.get("hair", {})),
            outfit=OutfitConfig(**tenue),
        )

    @classmethod
    def from_json_file(cls, path: str | Path) -> AvatarConfig:
        """Charge une configuration depuis un fichier JSON."""
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(raw)

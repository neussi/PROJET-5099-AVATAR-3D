"""Analyseur local de descriptions physiques en francais vers AvatarConfig."""

from __future__ import annotations

import re
import unicodedata

from core.schema import (
    AvatarConfig,
    FacialTraitsConfig,
    GenderPresentation,
    HairConfig,
    HairStyleId,
    MorphologyConfig,
    OutfitConfig,
    OutfitStyleId,
    SkinConfig,
)


def _normalize(text: str) -> str:
    """Normalise le texte (minuscules, suppression des accents)."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _extract_age(norm_text: str) -> int:
    match = re.search(r"\b(\d{1,2})\s*ans?\b", norm_text)
    if match:
        age = int(match.group(1))
        return max(10, min(90, age))
    if any(k in norm_text for k in ("age", "agee", "patriarche", "sage", "ancien", "senior")):
        return 60
    if any(k in norm_text for k in ("jeune", "adolescent", "etudiant")):
        return 20
    return 28


def _extract_gender(norm_text: str) -> GenderPresentation:
    if re.search(r"\b(femme|fille|dame|elle|feminine)\b", norm_text):
        return GenderPresentation.FEMININE
    if re.search(r"\b(homme|garcon|monsieur|patriarche|il|masculin)\b", norm_text):
        return GenderPresentation.MASCULINE
    return GenderPresentation.NEUTRAL


def _extract_skin(norm_text: str) -> SkinConfig:
    if any(k in norm_text for k in ("tres foncee", "ebene", "noir profond")):
        return SkinConfig(melanin=0.90, undertone=0.05)
    if any(k in norm_text for k in ("foncee", "sombre", "chocolat")):
        return SkinConfig(melanin=0.78, undertone=0.10)
    if any(k in norm_text for k in ("ambree", "caramel", "marron", "cuivree")):
        return SkinConfig(melanin=0.55, undertone=0.25)
    if any(k in norm_text for k in ("claire", "metissee", "doree")):
        return SkinConfig(melanin=0.35, undertone=0.20)
    return SkinConfig()


def _extract_hair(norm_text: str) -> HairConfig:
    is_long = any(k in norm_text for k in ("long", "longs", "longue", "longues"))
    if any(k in norm_text for k in ("rase", "chauve", "crane rase")):
        return HairConfig(style=HairStyleId.SHAVED)
    if "afro" in norm_text:
        return HairConfig(style=HairStyleId.AFRO_LONG if is_long else HairStyleId.AFRO_SHORT)
    if any(k in norm_text for k in ("tresse", "nattes", "braids")):
        return HairConfig(style=HairStyleId.BRAIDS_LONG if is_long else HairStyleId.BRAIDS_SHORT)
    if any(k in norm_text for k in ("locks", "dreadlocks", "dreads")):
        return HairConfig(style=HairStyleId.LOCKS_LONG if is_long else HairStyleId.LOCKS_SHORT)
    if any(k in norm_text for k in ("court", "courts", "degrade")):
        return HairConfig(style=HairStyleId.SHORT_FADE)
    return HairConfig()


def _extract_morphology(norm_text: str, gender: GenderPresentation) -> MorphologyConfig:
    weight = 0.35
    muscularity = 0.35
    height = 1.0
    shoulders = 0.60 if gender == GenderPresentation.MASCULINE else 0.42
    hips = 0.42 if gender == GenderPresentation.MASCULINE else 0.62

    if any(k in norm_text for k in ("athletique", "sportif", "sportive", "muscle", "musclee")):
        weight = 0.30
        muscularity = 0.78
    elif any(k in norm_text for k in ("forte", "fort", "corpulence forte", "robuste", "enveloppe")):
        weight = 0.80
        muscularity = 0.45
    elif any(k in norm_text for k in ("fine", "fin", "mince", "elance", "elancee")):
        weight = 0.18
        muscularity = 0.25

    if any(k in norm_text for k in ("grand", "grande")):
        height = 1.08
    elif any(k in norm_text for k in ("petit", "petite")):
        height = 0.92

    return MorphologyConfig(
        height_scale=height,
        body_weight=weight,
        muscularity=muscularity,
        shoulder_width=shoulders,
        hip_width=hips,
    )


def _extract_outfit(norm_text: str) -> OutfitConfig:
    accessories: list[str] = []
    if "sneakers" in norm_text or "baskets" in norm_text:
        accessories.append("sneakers")
    if "veste" in norm_text:
        accessories.append("veste_legere")
    if "lunettes" in norm_text:
        accessories.append("lunettes")

    if "boubou" in norm_text or ("traditionnelle" in norm_text and "brode" in norm_text):
        return OutfitConfig(style=OutfitStyleId.TRADITIONAL_BOUBOU, accessories=accessories)
    if "pagne" in norm_text or "traditionnelle" in norm_text:
        return OutfitConfig(style=OutfitStyleId.TRADITIONAL_PAGNE, accessories=accessories)
    if "urbaine" in norm_text:
        return OutfitConfig(style=OutfitStyleId.CONTEMPORARY_URBAN, accessories=accessories)
    if "sport" in norm_text:
        return OutfitConfig(style=OutfitStyleId.CONTEMPORARY_SPORT, accessories=accessories)
    return OutfitConfig(style=OutfitStyleId.CONTEMPORARY_CASUAL, accessories=accessories)


def parse_description(description: str, name: str = "Avatar_Mboa") -> AvatarConfig:
    """Convertit une description physique en francais en configuration AvatarConfig."""
    norm_text = _normalize(description)
    gender = _extract_gender(norm_text)
    age = _extract_age(norm_text)
    skin = _extract_skin(norm_text)
    hair = _extract_hair(norm_text)
    morphology = _extract_morphology(norm_text, gender)
    outfit = _extract_outfit(norm_text)

    facial_traits = FacialTraitsConfig()
    if morphology.body_weight >= 0.7:
        facial_traits.face_roundness = 0.72
    elif morphology.body_weight <= 0.25:
        facial_traits.face_roundness = 0.35

    return AvatarConfig(
        name=name,
        description=description.strip(),
        gender_presentation=gender,
        age=age,
        skin=skin,
        morphology=morphology,
        facial_traits=facial_traits,
        hair=hair,
        outfit=outfit,
    )

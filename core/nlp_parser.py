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

COLOR_KEYWORDS = {
    "rouge": "#B83227",
    "bleu": "#1E4E8C",
    "bleue": "#1E4E8C",
    "vert": "#1D6F42",
    "verte": "#1D6F42",
    "jaune": "#D9A426",
    "or": "#D4A024",
    "dore": "#D4A024",
    "doree": "#D4A024",
    "noir": "#1C1E24",
    "noire": "#1C1E24",
    "blanc": "#EAECEF",
    "blanche": "#EAECEF",
    "violet": "#5E2B7A",
    "violette": "#5E2B7A",
    "orange": "#D46524",
    "rose": "#C44D78",
    "gris": "#5A6270",
    "grise": "#5A6270",
    "marron": "#6E4228",
    "indigo": "#1F3A68",
}


def _normalize(text: str) -> str:
    """Normalise le texte (minuscules, suppression des accents)."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _extract_age(norm_text: str) -> int:
    match = re.search(r"\b(\d{1,2})\s*ans?\b", norm_text)
    if match:
        return max(10, min(90, int(match.group(1))))
    if re.search(r"\b(age|agee|vieux|vieille|patriarche|sage|ancien|senior|grand-mere|grand-pere)\b", norm_text):
        return 62
    if re.search(r"\b(adolescent|ado|lyceen|lyceenne)\b", norm_text):
        return 17
    if re.search(r"\b(jeune|etudiant|etudiante)\b", norm_text):
        return 21
    return 28


def _extract_gender(norm_text: str) -> GenderPresentation:
    if re.search(r"\b(femme|fille|dame|elle|feminine|mama|grand-mere|etudiante|danseuse|cheffe)\b", norm_text):
        return GenderPresentation.FEMININE
    if re.search(r"\b(homme|garcon|monsieur|patriarche|il|masculin|etudiant|lyceen|grand-pere)\b", norm_text):
        return GenderPresentation.MASCULINE
    return GenderPresentation.NEUTRAL


def _extract_skin(norm_text: str) -> SkinConfig:
    if re.search(r"\b(tres foncee?|ebene|noir profond|peau noire)\b", norm_text):
        return SkinConfig(melanin=0.90, undertone=0.05)
    if re.search(r"\b(foncee?|sombre|chocolat|cafe|noir|noire)\b", norm_text):
        return SkinConfig(melanin=0.78, undertone=0.10)
    if re.search(r"\b(ambree?|caramel|marron|cuivree?|bronze|bronzee)\b", norm_text):
        return SkinConfig(melanin=0.55, undertone=0.25)
    if re.search(r"\b(claire?|metisse|metissee|doree?)\b", norm_text):
        return SkinConfig(melanin=0.35, undertone=0.20)
    return SkinConfig()


def _extract_hair(norm_text: str) -> HairConfig:
    is_long = bool(re.search(r"\b(long|longs|longue|longues|grand|grande)\b", norm_text))
    if re.search(r"\b(rase|rasee|chauve|crane rase|boule a zero)\b", norm_text):
        return HairConfig(style=HairStyleId.SHAVED)
    if "afro" in norm_text or "crepu" in norm_text:
        return HairConfig(style=HairStyleId.AFRO_LONG if is_long else HairStyleId.AFRO_SHORT)
    if re.search(r"\b(tresse|tresses|natte|nattes|braids|rasta)\b", norm_text):
        return HairConfig(style=HairStyleId.BRAIDS_LONG if is_long else HairStyleId.BRAIDS_SHORT)
    if re.search(r"\b(locks|dreadlocks|dreads|locs)\b", norm_text):
        return HairConfig(style=HairStyleId.LOCKS_LONG if is_long else HairStyleId.LOCKS_SHORT)
    if re.search(r"\b(degrade|coupe courte|cheveux courts)\b", norm_text):
        return HairConfig(style=HairStyleId.SHORT_FADE)
    return HairConfig()


def _extract_morphology(norm_text: str, gender: GenderPresentation) -> MorphologyConfig:
    weight = 0.35
    muscularity = 0.35
    height = 1.0
    shoulders = 0.60 if gender == GenderPresentation.MASCULINE else 0.42
    hips = 0.42 if gender == GenderPresentation.MASCULINE else 0.62

    if re.search(r"\b(athletique|sportif|sportive|muscle|musclee|costaud)\b", norm_text):
        weight = 0.30
        muscularity = 0.80
    elif re.search(r"\b(forte|fort|corpulence forte|robuste|enveloppe|enveloppee|gros|grosse)\b", norm_text):
        weight = 0.80
        muscularity = 0.45
    elif re.search(r"\b(fine|fin|mince|elance|elancee|maigre|svelte)\b", norm_text):
        weight = 0.18
        muscularity = 0.25

    if re.search(r"\b(grand|grande|elance|elancee)\b", norm_text):
        height = 1.07
    elif re.search(r"\b(petit|petite|courte taille)\b", norm_text):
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
    if re.search(r"\b(sneakers|baskets|chaussures)\b", norm_text):
        accessories.append("sneakers")
    if "veste" in norm_text:
        accessories.append("veste_legere")
    if "lunettes" in norm_text:
        accessories.append("lunettes")

    primary_color = "#2B4C7E"
    for word, hex_val in COLOR_KEYWORDS.items():
        if re.search(rf"\b{word}\b", norm_text):
            # Eviter de confondre "peau noire" avec la couleur du vetement
            if word in ("noir", "noire") and re.search(r"\b(peau noire?|carnation noire?)\b", norm_text):
                continue
            primary_color = hex_val
            break

    if re.search(r"\b(boubou|brode|grand boubou)\b", norm_text):
        return OutfitConfig(
            style=OutfitStyleId.TRADITIONAL_BOUBOU,
            primary_color_hex=primary_color,
            accessories=accessories,
        )
    if re.search(r"\b(pagne|wax|robe|kaba|traditionnel|traditionnelle|africain|africaine)\b", norm_text):
        return OutfitConfig(
            style=OutfitStyleId.TRADITIONAL_PAGNE,
            primary_color_hex=primary_color,
            accessories=accessories,
        )
    if re.search(r"\b(urbain|urbaine|chemise|costume|veste|streetwear|ville)\b", norm_text):
        return OutfitConfig(
            style=OutfitStyleId.CONTEMPORARY_URBAN,
            primary_color_hex=primary_color,
            accessories=accessories,
        )
    if re.search(r"\b(sport|sportif|sportive|maillot|jogging|gym)\b", norm_text):
        return OutfitConfig(
            style=OutfitStyleId.CONTEMPORARY_SPORT,
            primary_color_hex=primary_color,
            accessories=accessories,
        )
    return OutfitConfig(
        style=OutfitStyleId.CONTEMPORARY_CASUAL,
        primary_color_hex=primary_color,
        accessories=accessories,
    )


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

    if re.search(r"\b(nez large|nez epate)\b", norm_text):
        facial_traits.nose_width = 0.80
    if re.search(r"\b(levres pulpeuses|levres epaisses)\b", norm_text):
        facial_traits.lip_fullness = 0.85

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

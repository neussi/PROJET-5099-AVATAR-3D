"""Analyseur local de descriptions physiques en francais vers AvatarConfig."""

from __future__ import annotations

import re
import unicodedata

from core.outfits import couleurs_defaut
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
    "bordeaux": "#6D1A26",
    "carmin": "#9E1B32",
    "bleu": "#1E4E8C",
    "bleue": "#1E4E8C",
    "marine": "#162A4C",
    "turquoise": "#1A8C96",
    "cyan": "#0EA5E9",
    "vert": "#1D6F42",
    "verte": "#1D6F42",
    "kaki": "#5E6B3C",
    "olive": "#556B2F",
    "jaune": "#D9A426",
    "or": "#D4A024",
    "dore": "#D4A024",
    "doree": "#D4A024",
    "noir": "#1C1E24",
    "noire": "#1C1E24",
    "blanc": "#EAECEF",
    "blanche": "#EAECEF",
    "ivoire": "#F3EFE2",
    "beige": "#D5C4A1",
    "creme": "#EFE5CC",
    "violet": "#5E2B7A",
    "violette": "#5E2B7A",
    "pourpre": "#6A1E55",
    "orange": "#D46524",
    "terracotta": "#B8532E",
    "rose": "#C44D78",
    "gris": "#5A6270",
    "grise": "#5A6270",
    "argente": "#A1A8B3",
    "marron": "#6E4228",
    "indigo": "#1F3A68",
}

# Une partie du visage suivie de son adjectif ("visage rond", "levres fines") decrit
# le visage : ces mots ne doivent pas etre lus comme une corpulence.
FACE_PART_PHRASE = re.compile(
    r"\b(?:visage|tete|figure|joues?|yeux|nez|levres?|bouche|traits|machoire|menton)\s+\w+"
)

# Expressions ou "grand" ne decrit pas la taille du personnage.
NON_HEIGHT_GRAND = re.compile(r"\bgrands?[- ](?:mere|pere|parents?|boubou)\b")

# Un vetement ou la barbe suivi de sa longueur ("robe longue", "manches longues",
# "barbe longue", "pantalon court") : ces mots ne decrivent pas les cheveux.
NON_HAIR_LENGTH = re.compile(
    r"\b(?:robes?|jupes?|pagnes?|boubous?|kabas?|tuniques?|manteaux?|manteau|vestes?|chemises?"
    r"|pantalons?|shorts?|manches?|barbes?)\s+(?:tres\s+)?(?:longs?|longues?|courts?|courtes?)\b"
)


def _normalize(text: str) -> str:
    """Normalise le texte (minuscules, suppression des accents)."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _extract_age(norm_text: str) -> int:
    if re.search(r"\b(\d{1,2})\s*mois\b", norm_text):
        return 1
    match = re.search(r"\b(\d{1,2})\s*ans?\b", norm_text)
    if match:
        return max(0, min(95, int(match.group(1))))
    if re.search(r"\b(bebe|nourrisson|nouveau-ne)\b", norm_text):
        return 1
    if re.search(r"\b(bambin|tout-petit|tout petite|maternelle)\b", norm_text):
        return 3
    if re.search(r"\b(octogenaire|tres vieux|tres vieille|arriere grand-mere|arriere grand-pere)\b", norm_text):
        return 82
    if re.search(
        r"\b(grand-mere|mamie|meme|grand-pere|papi|pepe|patriarche|matriarche|doyen|doyenne|lamido|fon|mbombog)\b",
        norm_text,
    ):
        return 74
    if re.search(
        r"\b(age|agee|vieux|vieille|ancien|ancienne|senior|sage|notable|septuagenaire)\b",
        norm_text,
    ):
        return 66
    if re.search(r"\b(cinquantenaire|soixantenaire)\b", norm_text):
        return 56
    if re.search(r"\b(quarantenaire|mere|maman|pere|papa|tante|tata|oncle|tonton)\b", norm_text):
        return 42
    if re.search(r"\b(trentenaire|adulte|professeur|docteur|medecin|ingenieur|entrepreneur|commercant|commercante)\b", norm_text):
        return 34
    if re.search(r"\b(enfant|gamin|gamine|ecolier|ecoliere|fillette|garconnet|bambin|petit garcon|petite fille|petit frere|petite soeur|benjamin|benjamine)\b", norm_text):
        return 12
    if re.search(r"\b(adolescent|adolescente|ado|lyceen|lyceenne|collegien|collegienne|cadet|cadette)\b", norm_text):
        return 16
    if re.search(r"\b(jeune|etudiant|etudiante|universitaire|fiance|fiancee)\b", norm_text):
        return 22
    return 28


def _extract_gender(norm_text: str) -> GenderPresentation:
    if re.search(
        r"\b(femme|fille|fillette|dame|madame|mademoiselle|elle|feminine|mere|maman|mama|tata|tante|grand-mere|mamie|meme|soeur|cousine|epouse|mariee|etudiante|danseuse|cheffe|ecoliere|lyceenne|collegienne|reine|princesse|actrice|chanteuse|infirmiere|matriarche|doyenne|vendeuse|commercante|enseignante|musicienne|sportive|benjamine|cadette|bebe fille)\b",
        norm_text,
    ):
        return GenderPresentation.FEMININE
    if re.search(
        r"\b(homme|garcon|garconnet|monsieur|patriarche|il|masculin|pere|papa|tonton|oncle|grand-pere|papi|pepe|frere|cousin|epoux|marie|etudiant|lyceen|ecolier|collegien|roi|prince|acteur|chanteur|danseur|musicien|footballeur|boxeur|ouvrier|vendeur|commercant|enseignant|doyen|notable|lamido|fon|mbombog|sportif|benjamin|cadet)\b",
        norm_text,
    ):
        return GenderPresentation.MASCULINE
    return GenderPresentation.NEUTRAL


def _extract_skin(norm_text: str) -> SkinConfig:
    if re.search(r"\b(tres foncee?|ebene|noir profond|peau noire|teint noir|charbon)\b", norm_text):
        return SkinConfig(melanin=0.90, undertone=0.05)
    if re.search(r"\b(foncee?|sombre|chocolat|cafe|cacao|peau foncee|africain|africaine|camerounais|camerounaise|bantou)\b", norm_text):
        return SkinConfig(melanin=0.78, undertone=0.10)
    if re.search(r"\b(ambree?|caramel|marron|cuivree?|bronze|bronzee|cannelle|miel|halee?)\b", norm_text):
        return SkinConfig(melanin=0.55, undertone=0.25)
    if re.search(r"\b(europeen|europeenne|caucasien|caucasienne|peau blanche|teint pale|pale)\b", norm_text):
        return SkinConfig(melanin=0.20, undertone=0.12)
    if re.search(r"\b(claire?|metisse|metissee|doree?|beige)\b", norm_text):
        return SkinConfig(melanin=0.35, undertone=0.20)
    if re.search(r"\b(noir|noire)\b", norm_text) and not re.search(
        r"\b(veste|chemise|pantalon|robe|costume|tenue|boubou|pagne|cheveux)\s+noire?s?\b",
        norm_text,
    ):
        return SkinConfig(melanin=0.78, undertone=0.10)
    return SkinConfig()


def _extract_hair(norm_text: str, gender: GenderPresentation) -> HairConfig:
    # Ne garder que ce qui peut decrire les cheveux (voir NON_HAIR_LENGTH).
    hair_text = NON_HAIR_LENGTH.sub(" ", norm_text)
    is_long = bool(re.search(r"\b(long|longs|longue|longues|volumineux|volumineuse)\b", hair_text))
    if re.search(r"\b(rase|rasee|chauve|crane rase|boule a zero|sans cheveux|ras|tondu|tondue|degarni)\b", hair_text):
        return HairConfig(style=HairStyleId.SHAVED)
    if re.search(r"\b(locks|dreadlocks|dreads|locs|rasta|rastafari)\b", hair_text):
        return HairConfig(style=HairStyleId.LOCKS_LONG if is_long else HairStyleId.LOCKS_SHORT)
    if re.search(r"\b(tresse|tresses|natte|nattes|braids|vanilles|meches|tissage)\b", hair_text):
        return HairConfig(style=HairStyleId.BRAIDS_LONG if is_long else HairStyleId.BRAIDS_SHORT)
    if re.search(r"\b(afro|crepu|crepue|boucle|bouclee|boucles|touffe)\b", hair_text):
        return HairConfig(style=HairStyleId.AFRO_LONG if is_long else HairStyleId.AFRO_SHORT)
    if re.search(r"\b(degrade|coupe courte|cheveux courts|brosse|court|courts|taille basse)\b", hair_text):
        return HairConfig(style=HairStyleId.SHORT_FADE)
    if gender == GenderPresentation.FEMININE:
        return HairConfig(style=HairStyleId.BRAIDS_LONG if is_long else HairStyleId.BRAIDS_SHORT)
    if is_long:
        return HairConfig(style=HairStyleId.AFRO_LONG)
    return HairConfig(style=HairStyleId.SHAVED)


def _extract_morphology(norm_text: str, gender: GenderPresentation, age: int) -> MorphologyConfig:
    weight = 0.35
    muscularity = 0.35
    height = 1.0
    shoulders = 0.60 if gender == GenderPresentation.MASCULINE else 0.42
    hips = 0.42 if gender == GenderPresentation.MASCULINE else 0.62

    if age <= 2:
        height = 0.80
        weight = 0.55
        muscularity = 0.10
    elif age <= 5:
        height = 0.83
        weight = 0.42
        muscularity = 0.15
    elif age <= 13:
        height = 0.88
        weight = 0.25
        muscularity = 0.20
    elif age <= 17:
        height = 0.94
        weight = 0.28
        muscularity = 0.28
    elif age >= 65:
        muscularity = 0.22

    # Ne garder que ce qui decrit le corps (voir FACE_PART_PHRASE et NON_HEIGHT_GRAND).
    body_text = FACE_PART_PHRASE.sub(" ", NON_HEIGHT_GRAND.sub(" ", norm_text))

    if re.search(r"\b(athletique|sportif|sportive|muscle|musclee|costaud|boxeur|footballeur)\b", body_text):
        weight = 0.30
        muscularity = 0.82
    elif re.search(r"\b(forte|fort|corpulence forte|robuste|enveloppe|enveloppee|gros|grosse|rond|ronde)\b", body_text):
        weight = 0.80
        muscularity = 0.45
    elif re.search(r"\b(fine|fin|mince|elance|elancee|maigre|svelte)\b", body_text):
        weight = 0.18
        muscularity = 0.25

    if re.search(r"\b(grand|grande|elance|elancee|geant|geante)\b", body_text):
        height = max(height, 1.07)
    elif re.search(r"\b(petit|petite|courte taille)\b", body_text) and age > 17:
        height = 0.92

    return MorphologyConfig(
        height_scale=height,
        body_weight=weight,
        muscularity=muscularity,
        shoulder_width=shoulders,
        hip_width=hips,
    )


def _extract_outfit(norm_text: str, gender: GenderPresentation = GenderPresentation.NEUTRAL) -> OutfitConfig:
    accessories: list[str] = []
    if re.search(r"\b(sneakers|baskets|chaussures)\b", norm_text):
        accessories.append("sneakers")
    if re.search(r"\b(veste|blazer|blouson)\b", norm_text):
        accessories.append("veste_legere")
    if re.search(r"\b(lunettes)\b", norm_text):
        accessories.append("lunettes")
    if re.search(r"\b(chapeau|fedora|casquette)\b", norm_text):
        accessories.append("chapeau")

    # Masquer les mentions de couleur liees a la peau ou aux cheveux
    cleaned_for_color = re.sub(
        r"\b(peau|carnation|teint|cheveux)\s+(noir|noire|blanc|blanche|marron|dore|doree)s?\b",
        "",
        norm_text,
    )
    primary_color = None
    for word, hex_val in COLOR_KEYWORDS.items():
        if re.search(rf"\b{word}\b", cleaned_for_color):
            primary_color = hex_val
            break

    def tenue(style: OutfitStyleId) -> OutfitConfig:
        principale, secondaire = couleurs_defaut(style, gender)
        return OutfitConfig(style, primary_color or principale, secondaire, accessories)

    for termes, style in (
        (r"toghu|atoghu", OutfitStyleId.TRADITIONAL_TOGHU),
        (r"obom", OutfitStyleId.TRADITIONAL_OBOM_CEREMONIE),
        (r"ndop", OutfitStyleId.TRADITIONAL_NDOP_MODERNE),
        (r"sandja|sanja", OutfitStyleId.TRADITIONAL_SANDJA),
        (r"mayafi|lafaya|voile", OutfitStyleId.TRADITIONAL_PAGNE_MAYAFI),
        (r"bamoun|tie[-‑– ]?yaa|nguon", OutfitStyleId.TRADITIONAL_BAMOUN),
        (r"kaba|ngondo", OutfitStyleId.TRADITIONAL_PAGNE),
    ):
        if re.search(rf"\b(?:{termes})\b", norm_text):
            return tenue(style)
    if re.search(r"\b(boubou|agbada|gandoura|bazin|dashiki|danshiki)\b", norm_text):
        return tenue(OutfitStyleId.TRADITIONAL_BOUBOU)
    if re.search(r"\bpagne\b", norm_text):
        return tenue(OutfitStyleId.TRADITIONAL_SANDJA if gender == GenderPresentation.MASCULINE
                     else OutfitStyleId.TRADITIONAL_PAGNE)
    if re.search(r"\b(robe|jupe)\b", norm_text):
        return tenue(OutfitStyleId.TRADITIONAL_PAGNE)
    if re.search(r"\bwax\b", norm_text):
        return tenue(OutfitStyleId.CONTEMPORARY_WAX)
    if re.search(r"\b(brode|brodee|tunique|chefferie)\b", norm_text):
        return tenue(OutfitStyleId.TRADITIONAL_BOUBOU)
    if re.search(r"\b(traditionnel|traditionnelle|tradition)\b", norm_text):
        trad_style = (
            OutfitStyleId.TRADITIONAL_BOUBOU
            if gender == GenderPresentation.MASCULINE
            else OutfitStyleId.TRADITIONAL_PAGNE
        )
        return tenue(trad_style)
    if re.search(r"\b(urbain|urbaine|chemise|costume|cravate|blazer|tailleur|smoking|elegant|elegante|chic|bureau|streetwear|ville)\b", norm_text):
        return tenue(OutfitStyleId.CONTEMPORARY_URBAN)
    if re.search(r"\b(sport|sportif|sportive|maillot|jogging|gym|entrainement|survetement|fitness)\b", norm_text):
        return tenue(OutfitStyleId.CONTEMPORARY_SPORT)
    return tenue(OutfitStyleId.CONTEMPORARY_CASUAL)


def parse_description(description: str, name: str = "Avatar_Mboa") -> AvatarConfig:
    """Convertit une description physique en francais en configuration AvatarConfig."""
    norm_text = _normalize(description)
    gender = _extract_gender(norm_text)
    age = _extract_age(norm_text)
    skin = _extract_skin(norm_text)
    hair = _extract_hair(norm_text, gender)
    if age >= 65 and hair.style != HairStyleId.SHAVED and not re.search(r"\bcheveux\s+noirs?\b", norm_text):
        hair.color_hex = "#C8CDD6"
    elif age <= 2 and not re.search(r"\b(afro|tresse|tresses|natte|nattes|locks|cheveux)\b", norm_text):
        hair.style = HairStyleId.SHAVED
    morphology = _extract_morphology(norm_text, gender, age)
    outfit = _extract_outfit(norm_text, gender)

    facial_traits = FacialTraitsConfig()
    if morphology.body_weight >= 0.7:
        facial_traits.face_roundness = 0.72
    elif morphology.body_weight <= 0.25:
        facial_traits.face_roundness = 0.35

    # Une forme de visage citee explicitement l'emporte sur celle deduite de la corpulence.
    if re.search(r"\b(visage|figure|tete)\s+(rond|ronde|joufflu|joufflue)\b", norm_text):
        facial_traits.face_roundness = 0.78
    elif re.search(r"\b(visage|figure)\s+(fin|allonge|ovale)\b", norm_text):
        facial_traits.face_roundness = 0.30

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

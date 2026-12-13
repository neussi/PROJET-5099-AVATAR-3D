"""Tests du parseur de descriptions physiques (Annexe 7.2 du cahier des charges)."""

from core.nlp_parser import parse_description
from core.schema import GenderPresentation, HairStyleId, OutfitStyleId


def test_parse_personnage_a():
    desc = (
        "Femme de 28 ans, carnation ambree, cheveux courts en afro naturel, "
        "morphologie athletique, tenue contemporaine (veste legere, sneakers)."
    )
    cfg = parse_description(desc, name="Personnage_A")
    assert cfg.gender_presentation == GenderPresentation.FEMININE
    assert cfg.age == 28
    assert cfg.hair.style == HairStyleId.AFRO_SHORT
    assert cfg.morphology.muscularity >= 0.7
    assert "sneakers" in cfg.outfit.accessories
    assert "veste_legere" in cfg.outfit.accessories


def test_parse_personnage_b():
    desc = (
        "Homme de 55 ans, carnation foncee, crane rase, corpulence forte, "
        "tenue traditionnelle (boubou brode)."
    )
    cfg = parse_description(desc, name="Personnage_B")
    assert cfg.gender_presentation == GenderPresentation.MASCULINE
    assert cfg.age == 55
    assert cfg.skin.melanin >= 0.7
    assert cfg.hair.style == HairStyleId.SHAVED
    assert cfg.morphology.body_weight >= 0.7
    assert cfg.outfit.style == OutfitStyleId.TRADITIONAL_BOUBOU


def test_parse_personnage_c():
    desc = (
        "Jeune homme de 19 ans, carnation claire, tresses courtes, "
        "morphologie fine, tenue urbaine contemporaine."
    )
    cfg = parse_description(desc, name="Personnage_C")
    assert cfg.gender_presentation == GenderPresentation.MASCULINE
    assert cfg.age == 19
    assert cfg.skin.melanin <= 0.4
    assert cfg.hair.style == HairStyleId.BRAIDS_SHORT
    assert cfg.morphology.body_weight <= 0.25
    assert cfg.outfit.style == OutfitStyleId.CONTEMPORARY_URBAN


def test_parse_color_and_pagne():
    desc = "Femme de 42 ans, peau noire, tresses longues, tenue pagne rouge"
    cfg = parse_description(desc, name="Test_Pagne")
    assert cfg.gender_presentation == GenderPresentation.FEMININE
    assert cfg.age == 42
    assert cfg.skin.melanin >= 0.85
    assert cfg.hair.style == HairStyleId.BRAIDS_LONG
    assert cfg.outfit.style == OutfitStyleId.TRADITIONAL_PAGNE
    assert cfg.outfit.primary_color_hex == "#B83227"

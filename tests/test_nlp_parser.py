"""Tests du parseur de descriptions physiques (Annexe 7.2 du cahier des charges)."""

import pytest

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


# --- Pieges : un mot qui decrit le visage ou une tenue ne doit pas changer le corps ---


def _corpulence_par_defaut() -> float:
    return parse_description("Femme de 30 ans").morphology.body_weight


def test_visage_rond_ne_rend_pas_le_corps_fort():
    cfg = parse_description("Femme de 30 ans au visage rond")
    assert cfg.morphology.body_weight == _corpulence_par_defaut()
    assert cfg.facial_traits.face_roundness >= 0.7


def test_visage_rond_et_corps_mince():
    cfg = parse_description("Homme de 30 ans au visage rond, mince")
    assert cfg.morphology.body_weight <= 0.25


def test_levres_fines_ne_rendent_pas_le_corps_mince():
    cfg = parse_description("Femme de 40 ans aux lèvres fines")
    assert cfg.morphology.body_weight == _corpulence_par_defaut()


def test_grand_mere_petite_reste_petite():
    cfg = parse_description("Grand-mère de 70 ans, petite")
    assert cfg.morphology.height_scale < 1.0


def test_grand_pere_et_grand_boubou_ne_grandissent_pas():
    for desc in ("Grand-père de 75 ans", "Homme de 50 ans en grand boubou brodé"):
        assert parse_description(desc).morphology.height_scale == 1.0, desc


def test_homme_aux_cheveux_longs_n_est_pas_rase():
    cfg = parse_description("Homme de 30 ans aux cheveux longs")
    assert cfg.hair.style == HairStyleId.AFRO_LONG


@pytest.mark.parametrize(
    ("description", "attendu"),
    [
        ("Femme de 30 ans, robe longue", HairStyleId.BRAIDS_SHORT),
        ("Homme de 40 ans, chemise a manches longues", HairStyleId.SHAVED),
        ("Homme de 60 ans a la barbe longue", HairStyleId.SHAVED),
        ("Homme en pantalon court", HairStyleId.SHAVED),
    ],
)
def test_la_longueur_d_un_vetement_ou_de_la_barbe_ne_concerne_pas_les_cheveux(description, attendu):
    assert parse_description(description).hair.style == attendu


@pytest.mark.parametrize(
    ("description", "attendu"),
    [
        ("Femme aux cheveux longs en robe courte", HairStyleId.BRAIDS_LONG),
        ("Homme aux locks longues et a la barbe courte", HairStyleId.LOCKS_LONG),
        ("Femme aux tresses longues, jupe longue", HairStyleId.BRAIDS_LONG),
    ],
)
def test_la_longueur_des_cheveux_reste_detectee(description, attendu):
    assert parse_description(description).hair.style == attendu


@pytest.mark.parametrize(
    ("description", "attendu"),
    [
        ("Homme de 40 ans en boubou toghu", "traditional_toghu"),
        ("Femme en robe atoghu pour la fête", "traditional_toghu"),
        ("Homme en tunique d'obom brodée", "traditional_obom_ceremonie"),
        ("Homme en demi-boubou imprimé ndop", "traditional_ndop_moderne"),
        ("Homme portant un sandja et une chemise", "traditional_sandja"),
        ("Homme de 33 ans en sanja", "traditional_sandja"),
        ("Femme aux tresses longues en pagne et mayafi", "traditional_pagne_mayafi"),
        ("Femme en robe à motifs et lafaya", "traditional_pagne_mayafi"),
        ("Femme de 50 ans avec un voile", "traditional_pagne_mayafi"),
        ("Homme en boubou bamoun", "traditional_bamoun"),
        ("Homme en grand boubou de tiè-yàa", "traditional_bamoun"),
        ("Femme en boubou pour le Nguon", "traditional_bamoun"),
        ("Femme en kaba de wax", "traditional_pagne"),
        ("Femme en ngondo bleu", "traditional_pagne"),
        ("Homme de 50 ans en gandoura", "traditional_boubou"),
        ("Homme de 60 ans en grand boubou brodé", "traditional_boubou"),
        ("Femme en bazin teint pour la cérémonie", "traditional_boubou"),
        ("Homme en agbada au marché", "traditional_boubou"),
        ("Homme en pagne de wax", "traditional_sandja"),
        ("Femme en pagne imprimé", "traditional_pagne"),
        ("Homme en chemise de wax", "contemporary_wax"),
        ("Femme de 25 ans en robe de wax", "traditional_pagne"),
        ("Homme de 43 ans en tenue traditionnelle", "traditional_boubou"),
        ("Femme de 37 ans en tenue traditionnelle", "traditional_pagne"),
    ],
)
def test_les_mots_de_tenue_precis_priment(description, attendu):
    assert parse_description(description).outfit.style.value == attendu

"""Tests du generateur : nettoyage de scene, detection de MPFB, traits du visage."""

import json
from dataclasses import asdict
from types import SimpleNamespace

import pytest

from core.generator import (
    FACE_TARGETS,
    MPFB_BASE_ASSETS,
    MPFB_NEUTRAL_HEIGHT,
    _apply_height_scale,
    _build_macro_details,
    _select_mpfb_assets,
    apply_morphology,
    base_pack_outfit,
    facial_target_weights,
    find_mpfb_module,
    mpfb_prerequisites_problem,
    remove_avatar_objects,
    resolve_outfit,
    sum_shape_offsets,
)
from core.outfits import ASSETS_DIR, OUTFITS_DIR, TENUES_MBOA, palettes_mboa
from core.schema import (
    AvatarConfig,
    FacialTraitsConfig,
    GenderPresentation,
    MorphologyConfig,
    OutfitConfig,
    OutfitStyleId,
)


class FakeObjects(list):
    """Imite bpy.data.objects : une liste d'objets avec une methode remove."""

    def remove(self, obj, do_unlink=True):  # meme signature que Blender
        super().remove(obj)


def _fake_blender(*names: str, actions: tuple[str, ...] = ()) -> SimpleNamespace:
    objects = FakeObjects(SimpleNamespace(name=name) for name in names)
    anims = FakeObjects(SimpleNamespace(name=name) for name in actions)
    return SimpleNamespace(data=SimpleNamespace(objects=objects, actions=anims))


def test_remove_avatar_objects_supprime_seulement_l_avatar():
    blender = _fake_blender(
        "Mboa_Base_Body",
        "Mboa_Armature_Mixamo",
        "Hair_Active",
        "Outfit_Traditional_Boubou",
        "Acc_Hat",
        "Travail_Artiste",
        "Demo_Cam",
    )

    supprimes = remove_avatar_objects(blender)

    assert supprimes == 5
    assert [o.name for o in blender.data.objects] == ["Travail_Artiste", "Demo_Cam"]


def test_remove_avatar_objects_supprime_aussi_les_objets_caches():
    # Une coiffure masquee au rendu appartient quand meme a l'ancien avatar.
    blender = _fake_blender("Hair_Afro_Long")
    blender.data.objects[0].hide_render = True

    remove_avatar_objects(blender)

    assert list(blender.data.objects) == []


def test_remove_avatar_objects_supprime_les_animations_de_l_ancien_avatar():
    # Sans cela, chaque generation ajoutait "Respiration_Studio.001", ".002"... au fichier,
    # et l'export GLB les emportait toutes.
    blender = _fake_blender(
        "Mboa_Armature_Mixamo",
        actions=("Respiration_Studio", "Marche_4D.001", "Marche_Artiste", "Respiration_Studio_v2"),
    )

    remove_avatar_objects(blender)

    assert [a.name for a in blender.data.actions] == ["Marche_Artiste", "Respiration_Studio_v2"]


def test_find_mpfb_module_quel_que_soit_le_depot():
    # Installation depuis le site officiel ("Get Extensions") : depot blender_org.
    org = "bl_ext.blender_org.mpfb"
    assert find_mpfb_module(["cycles", org], loaded_modules={org}) == org
    # Installation depuis un fichier zip : depot user_default.
    user = "bl_ext.user_default.mpfb"
    assert find_mpfb_module([user, "mboa_avatar_3d"], loaded_modules={user}) == user


def test_find_mpfb_module_ignore_une_entree_perimee():
    # Les preferences gardent "user_default" (MPFB desinstalle), le vrai MPFB est dans blender_org.
    noms = ["bl_ext.user_default.mpfb", "bl_ext.blender_org.mpfb"]
    assert find_mpfb_module(noms, loaded_modules={"bl_ext.blender_org.mpfb"}) == "bl_ext.blender_org.mpfb"


def test_find_mpfb_module_renvoie_none_sans_mpfb_active():
    noms = ["cycles", "mboa_avatar_3d", "bl_ext.blender_org.mpfb_tools"]
    assert find_mpfb_module(noms, loaded_modules=set(noms)) is None


def test_prerequis_mpfb_ok_quand_mpfb_et_pack_presents():
    assert mpfb_prerequisites_problem(mpfb_active=True, asset_exists=lambda rel: True) is None


def test_prerequis_mpfb_explique_comment_installer_mpfb():
    message = mpfb_prerequisites_problem(mpfb_active=False, asset_exists=lambda rel: True)
    assert message is not None
    assert "MPFB" in message and "Get Extensions" in message


def test_prerequis_mpfb_signale_le_pack_d_assets_manquant():
    message = mpfb_prerequisites_problem(mpfb_active=True, asset_exists=lambda rel: False)
    assert message is not None
    assert "makehuman_system_assets" in message


def test_prerequis_mpfb_cherche_les_assets_de_base():
    demandes: list[str] = []
    mpfb_prerequisites_problem(mpfb_active=True, asset_exists=lambda rel: demandes.append(rel) or True)
    assert set(demandes) == set(MPFB_BASE_ASSETS)
    assert "eyes/high-poly/high-poly.mhclo" in demandes


def _visage_neutre(**curseurs) -> FacialTraitsConfig:
    valeurs = {nom: 0.5 for nom in FACE_TARGETS}
    valeurs.update(curseurs)
    return FacialTraitsConfig(**valeurs)


def test_facial_target_weights_visage_neutre_ne_charge_rien():
    assert facial_target_weights(_visage_neutre()) == {}


def test_facial_target_weights_au_dessus_de_0_5_utilise_incr():
    # 0.8 est a 0.3 du centre : poids = 0.3 * 2 = 0.6
    assert facial_target_weights(_visage_neutre(nose_width=0.8)) == {"nose/nose-scale-horiz-incr": 0.6}


def test_facial_target_weights_en_dessous_de_0_5_utilise_decr():
    # Visage fin (0.3) : visage amaigri, poids 0.4
    assert facial_target_weights(_visage_neutre(face_roundness=0.3)) == {"head/head-fat-decr": 0.4}


def test_facial_target_weights_applique_les_deux_cotes_du_visage():
    poids = facial_target_weights(_visage_neutre(eye_size=1.0))
    assert poids == {"eyes/l-eye-scale-incr": 1.0, "eyes/r-eye-scale-incr": 1.0}


def test_face_targets_couvre_tous_les_curseurs_du_visage():
    assert set(FACE_TARGETS) == set(asdict(FacialTraitsConfig()))


def _corps_mpfb(**valeurs) -> SimpleNamespace:
    """Faux corps MPFB : des shape keys nommees comme les fichiers de targets."""
    blocs = {nom: SimpleNamespace(value=valeur) for nom, valeur in valeurs.items()}
    return SimpleNamespace(data=SimpleNamespace(shape_keys=SimpleNamespace(key_blocks=blocs)))


def test_apply_morphology_regle_les_targets_mpfb_du_visage():
    corps = _corps_mpfb(**{"nose-scale-horiz-incr": 0.1, "nose-scale-horiz-decr": 0.0})
    cfg = AvatarConfig(facial_traits=_visage_neutre(nose_width=0.2))

    apply_morphology(corps, cfg)

    blocs = corps.data.shape_keys.key_blocks
    assert blocs["nose-scale-horiz-decr"].value == 0.6
    # L'ancien cote "incr" est remis a zero quand le curseur passe sous 0.5.
    assert blocs["nose-scale-horiz-incr"].value == 0.0


@pytest.mark.parametrize("taille", [0.8, 1.0, 1.2])
def test_macro_mpfb_adulte_garde_une_hauteur_neutre(taille):
    # La taille est appliquee par l'echelle de l'armature, pas par le macro MPFB.
    cfg = AvatarConfig(age=30, morphology=MorphologyConfig(height_scale=taille))
    assert _build_macro_details(cfg)["height"] == MPFB_NEUTRAL_HEIGHT


def test_macro_mpfb_bebe_garde_sa_hauteur_d_enfant():
    assert _build_macro_details(AvatarConfig(age=2))["height"] == 0.10


def test_apply_height_scale_met_l_armature_a_l_echelle():
    corps, armature = SimpleNamespace(scale=None), SimpleNamespace(scale=None)
    _apply_height_scale(corps, armature, 1.2)
    assert armature.scale == (1.2, 1.2, 1.2)
    assert corps.scale == (1.0, 1.0, 1.0)  # le corps suit l'armature, son parent


def test_apply_height_scale_sans_armature_met_le_corps_a_l_echelle():
    corps = SimpleNamespace(scale=None)
    _apply_height_scale(corps, None, 0.9)
    assert corps.scale == (0.9, 0.9, 0.9)


def test_sum_shape_offsets_additionne_les_deformations():
    # Deux sommets (x, y, z). Gauche deplace le 1er sommet, droite le 2e.
    base = [0.0, 0.0, 0.0, 1.0, 1.0, 1.0]
    gauche = [0.1, 0.0, 0.0, 1.0, 1.0, 1.0]
    droite = [0.0, 0.0, 0.0, 1.0, 1.0, 1.3]
    assert sum_shape_offsets(base, [gauche, droite]) == pytest.approx([0.1, 0.0, 0.0, 1.0, 1.0, 1.3])


# --- Tenue de repli quand un asset MakeHuman manque (mode MPFB) ---

KIMONO = ("Outfit_Traditional_Boubou", "clothes/mindfront_kimono/mindfront_kimono.mhclo", "Clothes")
CHAUSSURES_TOILE = ("Mboa_Sneakers", "clothes/toigo_mj_cloth_shoes/toigo_mj_cloth_shoes.mhclo", "Clothes")
CHAPEAU = ("Acc_Hat", "clothes/fedora01/fedora01.mhclo", "Clothes")
REPLI = [("Outfit_Contemporary_Casual", "clothes/male_casualsuit02/male_casualsuit02.mhclo", "Clothes")]


def test_resolve_outfit_garde_la_tenue_complete():
    choisis, manquants = resolve_outfit([KIMONO, CHAUSSURES_TOILE], REPLI, exists=lambda rel: True)
    assert choisis == [KIMONO, CHAUSSURES_TOILE]
    assert manquants == []


def test_resolve_outfit_remplace_toute_la_tenue_si_une_piece_manque():
    """Une tenue a moitie chargee (chaussures sans robe) serait pire : on prend toute la tenue de repli."""
    present = {CHAUSSURES_TOILE[1]}
    choisis, manquants = resolve_outfit([KIMONO, CHAUSSURES_TOILE], REPLI, exists=present.__contains__)
    assert choisis == REPLI
    assert manquants == [KIMONO[1]]


def test_resolve_outfit_un_accessoire_manquant_ne_remplace_pas_la_tenue():
    present = {KIMONO[1], CHAUSSURES_TOILE[1]}
    choisis, manquants = resolve_outfit([KIMONO, CHAUSSURES_TOILE, CHAPEAU], REPLI, exists=present.__contains__)
    assert choisis == [KIMONO, CHAUSSURES_TOILE, CHAPEAU]  # le chapeau absent sera juste ignore au chargement
    assert manquants == []


def test_resolve_outfit_garde_les_accessoires_avec_la_tenue_de_repli():
    present = {CHAPEAU[1]}
    choisis, _ = resolve_outfit([KIMONO, CHAPEAU], REPLI, exists=present.__contains__)
    assert choisis == REPLI + [CHAPEAU]


@pytest.mark.parametrize(
    ("genre", "survetement"),
    [("feminine", "female_casualsuit02"), ("masculine", "male_casualsuit02"), ("neutral", "male_casualsuit02")],
)
def test_base_pack_outfit_habille_selon_le_genre(genre, survetement):
    tenue = base_pack_outfit(AvatarConfig(gender_presentation=GenderPresentation(genre)))
    chemins = [rel for _, rel, _ in tenue]
    assert chemins == [f"clothes/{survetement}/{survetement}.mhclo", "clothes/shoes02/shoes02.mhclo"]


@pytest.mark.parametrize("style", list(OutfitStyleId))
@pytest.mark.parametrize("genre", list(GenderPresentation))
def test_la_tenue_de_repli_est_toujours_complete(style, genre):
    """Meme si TOUS les assets hors pack de base manquent, l'avatar n'est jamais nu."""
    cfg = AvatarConfig(gender_presentation=genre, outfit=OutfitConfig(style=style))
    _, preferee = _select_mpfb_assets(cfg)
    pack_de_base = {rel for _, rel, _ in base_pack_outfit(cfg)}
    choisis, _ = resolve_outfit(preferee, base_pack_outfit(cfg), exists=pack_de_base.__contains__)
    assert any(nom.startswith("Outfit_") for nom, _, _ in choisis)
    if style in TENUES_MBOA:
        def disponible(rel):
            return (OUTFITS_DIR / rel).is_file() or rel.split("/")[1] in {
                f"shoes{i:02}" for i in range(1, 7)
            }

        choisis, manquants = resolve_outfit(preferee, base_pack_outfit(cfg), exists=disponible)
        variante = TENUES_MBOA[style][genre == GenderPresentation.FEMININE]
        assert not manquants
        assert choisis == [
            (f"Outfit_{nom}", f"clothes/{nom}/{nom}.mhclo", "Clothes")
            for nom in variante.pieces
        ] + [("Mboa_Sneakers", f"clothes/{variante.chaussures}/{variante.chaussures}.mhclo", "Clothes")]


def test_catalogue_des_tenues_correspond_au_manifeste():
    assert OUTFITS_DIR == ASSETS_DIR / "outfits"
    assert len(TENUES_MBOA) == 9
    assert all(len(variantes) == 2 for variantes in TENUES_MBOA.values())
    manifeste = json.loads((OUTFITS_DIR / "vetements.json").read_text(encoding="utf-8"))
    assert {piece for variantes in TENUES_MBOA.values() for tenue in variantes
            for piece in tenue.pieces} == manifeste.keys() == palettes_mboa().keys()
    equivalents = {
        ("traditional_pagne", "H"): ("traditional_sandja", "H"),
        ("traditional_sandja", "F"): ("traditional_pagne", "F"),
        ("traditional_pagne_mayafi", "H"): ("traditional_boubou", "H"),
        ("traditional_boubou", "F"): ("traditional_boubou", "H"),
        ("traditional_bamoun", "F"): ("traditional_bamoun", "H"),
    }
    for style, variantes in TENUES_MBOA.items():
        for genre, tenue in zip(("H", "F"), variantes, strict=True):
            assert tenue.chaussures in {f"shoes{i:02}" for i in range(1, 7)}
            membres = set(tenue.pieces)
            for piece in membres:
                entree = manifeste[piece]
                assert (OUTFITS_DIR / "clothes" / piece / f"{piece}.mhclo").is_file()
                if entree["partage"]:
                    assert any(piece in manifeste[nom]["porte_avec"] for nom in membres)
                    assert entree["genre"] == genre
                    continue
                cle = (style.value, genre)
                assert (entree["tenue"], entree["genre"]) == equivalents.get(cle, cle)
                if (entree["genre"], genre) != ("H", "F"):
                    assert set(entree["porte_avec"]) <= membres


@pytest.mark.parametrize("style", [
    "contemporary_casual", "contemporary_urban", "contemporary_sport",
    "traditional_boubou", "traditional_pagne",
])
def test_anciennes_valeurs_de_tenue_chargent(style):
    config = AvatarConfig.from_dict({"outfit": {"style": style, "primary_color_hex": "#123456"}})
    assert config.outfit.style.value == style
    assert config.outfit.primary_color_hex == "#123456"

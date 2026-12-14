"""Tests du generateur : nettoyage de scene, detection de MPFB, traits du visage."""

from dataclasses import asdict
from types import SimpleNamespace

import pytest

from core.generator import (
    FACE_TARGETS,
    MPFB_NEUTRAL_HEIGHT,
    _apply_height_scale,
    _build_macro_details,
    apply_morphology,
    facial_target_weights,
    find_mpfb_module,
    remove_avatar_objects,
    sum_shape_offsets,
)
from core.schema import AvatarConfig, FacialTraitsConfig, MorphologyConfig


class FakeObjects(list):
    """Imite bpy.data.objects : une liste d'objets avec une methode remove."""

    def remove(self, obj, do_unlink=True):  # meme signature que Blender
        super().remove(obj)


def _fake_blender(*names: str) -> SimpleNamespace:
    objects = FakeObjects(SimpleNamespace(name=name) for name in names)
    return SimpleNamespace(data=SimpleNamespace(objects=objects))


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

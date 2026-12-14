"""Tests du nettoyage de scene avant une nouvelle generation MPFB."""

from types import SimpleNamespace

from core.generator import find_mpfb_module, remove_avatar_objects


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

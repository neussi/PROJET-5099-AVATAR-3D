"""Tests du nettoyage de scene avant une nouvelle generation MPFB."""

from types import SimpleNamespace

from core.generator import remove_avatar_objects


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

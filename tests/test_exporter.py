from types import SimpleNamespace

import pytest

from core import exporter
from core.presets_manager import load_preset
from core.schema import ExportConfig


class FakeObject:
    """Objet Blender minimal : un nom, une visibilite au rendu, une selection."""

    def __init__(self, name: str, hide_render: bool = False):
        self.name = name
        self.hide_render = hide_render
        self.selected = True  # selectionne au depart, pour verifier la deselection

    def select_set(self, state: bool) -> None:
        self.selected = state


def _fake_bpy(objects: list[FakeObject]) -> SimpleNamespace:
    view_layer = SimpleNamespace(objects=objects)
    return SimpleNamespace(context=SimpleNamespace(view_layer=view_layer))


@pytest.mark.parametrize(
    ("name", "hide_render", "attendu"),
    [
        ("Mboa_Base_Body", False, True),
        ("Mboa_Armature_Mixamo", False, True),
        ("Hair_Afro_Short", False, True),
        ("Outfit_Traditional_Boubou", False, True),
        ("Acc_Glasses", False, True),
        ("Hair_Afro_Long", True, False),  # coiffure masquee au rendu
        ("Camera", False, False),  # objet hors avatar
        ("Light", False, False),
    ],
)
def test_is_avatar_object(name, hide_render, attendu):
    assert exporter.is_avatar_object(name, hide_render) is attendu


def test_select_avatar_objects_ne_garde_que_l_avatar_visible(monkeypatch):
    objets = [
        FakeObject("Mboa_Base_Body"),
        FakeObject("Hair_Afro_Short"),
        FakeObject("Hair_Afro_Long", hide_render=True),
        FakeObject("Camera"),
    ]
    monkeypatch.setattr(exporter, "bpy", _fake_bpy(objets))

    selection = exporter.select_avatar_objects()

    assert [o.name for o in selection] == ["Mboa_Base_Body", "Hair_Afro_Short"]
    assert [o.selected for o in objets] == [True, True, False, False]


def test_export_avatar_refuse_une_scene_sans_avatar(monkeypatch, tmp_path):
    monkeypatch.setattr(exporter, "bpy", _fake_bpy([FakeObject("Camera")]))
    cfg = load_preset("personnage_b")

    with pytest.raises(RuntimeError, match="Aucun objet d'avatar"):
        exporter.export_avatar(cfg, ExportConfig(formats=["gltf"], output_dir=str(tmp_path)))

    assert list(tmp_path.iterdir()) == []  # aucun fichier vide n'est cree


def test_export_fbx_embarque_textures_et_animations(monkeypatch, tmp_path):
    options: dict = {}
    fake = _fake_bpy([FakeObject("Mboa_Base_Body"), FakeObject("Mboa_Armature_Mixamo")])
    fake.ops = SimpleNamespace(export_scene=SimpleNamespace(fbx=lambda **kw: options.update(kw)))
    monkeypatch.setattr(exporter, "bpy", fake)

    exporter.export_avatar(load_preset("personnage_b"), ExportConfig(formats=["fbx"], output_dir=str(tmp_path)))

    # Animations : une prise par piste NLA (Respiration_Studio, Marche_4D), pas toutes les actions.
    assert options["bake_anim"] is True
    assert options["bake_anim_use_nla_strips"] is True
    assert options["bake_anim_use_all_actions"] is False
    # Textures copiees dans le .fbx : le fichier reste complet sur un autre poste.
    assert options["path_mode"] == "COPY"
    assert options["embed_textures"] is True


@pytest.mark.parametrize(
    ("nom", "attendu"),
    [
        ("Personnage_A", "Personnage_A"),
        ("Kofi: le chef", "Kofi__le_chef"),  # ':' et espace interdits ou genants sous Windows
        ("../../hors_exports", "______hors_exports"),  # pas de remontee de dossier
        ("Mère-Afiong", "Mère-Afiong"),  # les accents sont acceptes
    ],
)
def test_safe_file_stem_ne_garde_que_des_caracteres_surs(nom, attendu):
    assert exporter.safe_file_stem(nom) == attendu

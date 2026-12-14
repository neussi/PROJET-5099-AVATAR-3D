"""Tests du shader de carnation continue."""

import pytest

from core.skin import skin_rgba


def test_melanin_darkens_skin_continuously():
    reds = [skin_rgba(i / 10, 0.0)[0] for i in range(11)]
    assert reds == sorted(reds, reverse=True)
    assert len(set(reds)) == 11


def test_undertone_warms_and_cools():
    cold, warm = skin_rgba(0.5, -1.0), skin_rgba(0.5, 1.0)
    assert warm[0] > cold[0]
    assert warm[2] < cold[2]


def test_dark_skin_never_turns_blue():
    for undertone in (-1.0, 0.0, 1.0):
        r, g, b, _ = skin_rgba(1.0, undertone)
        assert r > g > b


def test_nodes_drive_color_and_flatten_for_export():
    bpy = pytest.importorskip("bpy")
    from core.skin import ensure_skin_nodes, flat_skin_materials

    mat = bpy.data.materials.new("Test_Skin")
    ensure_skin_nodes(mat)
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Subsurface Weight"].default_value = 0.5
    ensure_skin_nodes(mat)
    assert bsdf.inputs["Subsurface Weight"].default_value == pytest.approx(0.5)
    base = bsdf.inputs["Base Color"]
    tree.nodes["Mboa_Melanin"].outputs["Value"].default_value = 0.8
    tree.nodes["Mboa_Undertone"].outputs["Value"].default_value = -0.5
    assert base.is_linked

    with flat_skin_materials():
        assert not base.is_linked
        assert tuple(base.default_value) == pytest.approx(skin_rgba(0.8, -0.5), abs=1e-6)
    assert base.is_linked

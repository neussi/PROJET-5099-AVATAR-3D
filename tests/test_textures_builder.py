import json
import re
import struct
import sys
import zlib
from pathlib import Path

import pytest

from scripts import textures_builder as builder


def lire_blocs(png: bytes) -> dict[bytes, bytes]:
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    position = 8
    blocs = {}
    while position < len(png):
        taille, nom = struct.unpack_from(">I4s", png, position)
        fin = position + 8 + taille
        donnees = png[position + 8:fin]
        crc, = struct.unpack_from(">I", png, fin)
        assert crc == zlib.crc32(nom + donnees)
        blocs[nom] = donnees
        position = fin + 4
    assert position == len(png)
    assert tuple(blocs) == (b"IHDR", b"IDAT", b"IEND")
    return blocs


@pytest.mark.parametrize(("canaux", "mode"), [(3, 2), (4, 6)])
def test_encodeur_png(canaux: int, mode: int) -> None:
    pixels = bytes(range(8 * 7 * canaux))
    blocs = lire_blocs(builder.encoder_png(8, 7, canaux, pixels))
    entete = struct.unpack(">IIBBBBB", blocs[b"IHDR"])
    assert entete == (8, 7, 8, mode, 0, 0, 0)
    lignes = zlib.decompress(blocs[b"IDAT"])
    pas = 8 * canaux + 1
    assert all(lignes[i] == 0 for i in range(0, len(lignes), pas))
    assert b"".join(lignes[i + 1:i + pas] for i in range(0, len(lignes), pas)) == pixels


@pytest.mark.parametrize("texture", builder.TEXTURES, ids=lambda t: t.id)
def test_rendu_deterministe_et_masque(texture: builder.Texture) -> None:
    largeur, hauteur = (128, 32) if texture.type == "frise" else (64, 64)
    taille = (largeur, hauteur)
    diffuse, masque = builder.rendre(texture, taille)
    autre_diffuse, autre_masque = builder.rendre(texture, taille)
    assert builder.encoder_png(*taille, texture.canaux, diffuse) == builder.encoder_png(
        *taille, texture.canaux, autre_diffuse
    )
    assert builder.encoder_png(*taille, 3, masque) == builder.encoder_png(*taille, 3, autre_masque)
    assert len(diffuse) == largeur * hauteur * texture.canaux
    assert len(masque) == largeur * hauteur * 3
    assert all(sum(masque[i:i + 3]) == 255 for i in range(0, len(masque), 3))
    if texture.canaux == 4:
        alpha = set(diffuse[3::4])
        assert 0 in alpha
        assert max(alpha) > 190
        assert set(range(1, 255)) & alpha
    assert len(set(diffuse)) > 4


@pytest.mark.parametrize("texture", builder.TEXTURES, ids=lambda t: t.id)
def test_periodicite_et_raccords(texture: builder.Texture) -> None:
    pixel = builder.echantillonneur(texture, *texture.taille_px)
    points = [(0.0, 0.0), (0.125, 0.625), (0.4375, 0.3125), (0.97537, 0.047181)]
    for u, v in points:
        if texture.type != "medaillon":
            assert pixel(u, v) == pixel(u + 1, v) == pixel(u - 1, v)
        if texture.type == "tuile":
            assert pixel(u, v) == pixel(u, v + 1) == pixel(u, v - 1)

    # Approcher la frontière de part et d'autre détecte un motif simplement coupé au bord.
    if texture.type != "medaillon":
        for i in range(1, 256):
            t = i / 256
            gauche, _ = pixel(1e-8, t)
            droite, _ = pixel(1 - 1e-8, t)
            assert max(abs(a - b) for a, b in zip(gauche, droite, strict=True)) <= 1
            if texture.type == "tuile":
                haut, _ = pixel(t, 1e-8)
                bas, _ = pixel(t, 1 - 1e-8)
                assert max(abs(a - b) for a, b in zip(haut, bas, strict=True)) <= 1


def test_couleur_parametrable_et_calques() -> None:
    bazin = builder.TEXTURES[0]
    taille = (64, 64)
    reference, masque = builder.rendre(bazin, taille)
    recolore, autre_masque = builder.rendre(bazin, taille, {"#2B4C7E": (120, 66, 35)})
    assert recolore != reference
    assert masque == autre_masque == b"\xff\x00\x00" * (64 * 64)
    plastron = builder.TEXTURES[1]
    pixel = builder.echantillonneur(plastron, *plastron.taille_px)
    assert pixel(0, 0) == ((0, 0, 0, 0), (0, 0, 255))
    assert pixel(0.30, 0.15)[1] == (0, 255, 0)


def test_generation_unitaire_et_manifeste_partiel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(builder.Texture, "taille_px", property(lambda texture: (64, 64)))
    for identifiant in ("sandja_pagne_noir", "chemise_coton_blanc"):
        monkeypatch.setattr(sys, "argv", ["textures_builder.py", "--only", identifiant,
                                          "--out", str(tmp_path)])
        builder.main()
    entrees = json.loads((tmp_path / "textures.json").read_text(encoding="utf-8"))
    assert [entree["id"] for entree in entrees] == ["sandja_pagne_noir", "chemise_coton_blanc"]
    for entree in entrees:
        for fichier in entree["fichiers"].values():
            original = (tmp_path / fichier).read_bytes()
            assert struct.unpack_from(">II", lire_blocs(original)[b"IHDR"]) == (64, 64)
    builder.main()
    assert (tmp_path / "apercu_textures.png").is_file()
    assert (tmp_path / "LICENCE.md").is_file()


def test_manifeste_livre() -> None:
    decisions = builder.RACINE / "docs/references_tenues/DECISIONS.md"
    contenu = decisions.read_text(encoding="utf-8")
    tenues = set(re.findall(r"^\| \d+ \| `([a-z_]+)`", contenu, re.MULTILINE))
    manifeste = builder.SORTIE / "textures.json"
    entrees = json.loads(manifeste.read_text(encoding="utf-8"))
    attendu = json.loads(json.dumps([texture.entree() for texture in builder.TEXTURES]))
    assert entrees == attendu
    for entree in entrees:
        assert entree["tenue"] in tenues
        assert (builder.RACINE / entree["fiche"]).is_file()
        assert all(re.fullmatch(r"#[0-9A-F]{6}", couleur) for couleur in entree["couleurs_defaut"])
        for usage, fichier in entree["fichiers"].items():
            chemin = builder.SORTIE / fichier
            assert 0 < chemin.stat().st_size <= builder.MAX_FICHIER
            with chemin.open("rb") as png:
                entete = png.read(29)
            assert entete[:8] == builder.SIGNATURE_PNG
            assert entete[12:16] == b"IHDR"
            assert list(struct.unpack_from(">II", entete, 16)) == entree["taille_px"]
            assert entete[24] == 8
            assert entete[25] == (6 if usage == "diffuse" and entree["type"] != "tuile" else 2)
    assert 0 < builder.APERCU.stat().st_size <= builder.MAX_FICHIER
    assert sum(f.stat().st_size for f in builder.SORTIE.rglob("*") if f.is_file()) <= (
        builder.MAX_DOSSIER
    )

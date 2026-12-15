"""Vérifie les vêtements exportés et leurs références sans lancer Blender."""

import json
import struct
from pathlib import Path
from uuid import UUID

import pytest

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "assets" / "outfits"
CLOTHES = SORTIE / "clothes"
TENUES_PREVUES = {
    "traditional_boubou": ("mboa_grand_boubou", "mboa_pantalon_droit"),
    "traditional_pagne": ("mboa_kaba_ngondo",),
    "traditional_sandja": ("mboa_sandja_pagne", "mboa_chemise_sandja", "mboa_pantalon_sombre"),
    "traditional_toghu": ("mboa_toghu_tunique", "mboa_toghu_kaba"),
    "traditional_obom_ceremonie": ("mboa_obom_robe", "mboa_obom_tunique"),
    "traditional_ndop_moderne": ("mboa_ndop_demi_boubou", "mboa_ndop_robe"),
    "traditional_pagne_mayafi": ("mboa_pagne_nord", "mboa_haut_nord", "mboa_voile_mayafi"),
    "contemporary_wax": ("mboa_wax_ensemble", "mboa_chemise_wax"),
    "traditional_bamoun": ("mboa_boubou_bamoun",),
}


def contenu_mhclo(chemin: Path) -> tuple[dict[str, str], list[list[str]]]:
    champs = {}
    correspondances = []
    dans_correspondances = False
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        if ligne.startswith("# "):
            if ":" in ligne:
                cle, valeur = ligne[2:].split(":", 1)
                champs[cle] = valeur.strip()
            continue
        if ligne == "delete_verts":
            break
        if ligne.startswith("verts "):
            dans_correspondances = True
            continue
        if dans_correspondances:
            correspondances.append(ligne.split())
        else:
            cle, _, valeur = ligne.partition(" ")
            champs[cle] = valeur
    return champs, correspondances


@pytest.fixture(scope="module")
def catalogue() -> dict:
    return json.loads((SORTIE / "vetements.json").read_text(encoding="utf-8"))


def test_manifeste_vetements(catalogue: dict) -> None:
    chemins = {f.stem for f in CLOTHES.glob("*/*.mhclo")}
    assert chemins == set(catalogue)
    assert set(TENUES_PREVUES["traditional_boubou"]) <= chemins
    textures = RACINE / "assets" / "textures" / "textures.json"
    connues = {t["id"] for t in json.loads(textures.read_text(encoding="utf-8"))}
    for nom, entree in catalogue.items():
        assert nom in TENUES_PREVUES[entree["tenue"]]
        assert entree["genre"] in ("H", "F")
        assert entree["textures"] and set(entree["textures"]) <= connues
        assert nom not in entree["porte_avec"]
        assert set(entree["porte_avec"]) <= chemins
    assert "CC0" in (SORTIE / "LICENCE.md").read_text(encoding="utf-8")


def test_structure_des_assets(catalogue: dict) -> None:
    identifiants = set()
    for nom in catalogue:
        dossier = CLOTHES / nom
        champs, lignes = contenu_mhclo(dossier / f"{nom}.mhclo")
        assert champs["name"] == nom and champs["license"] == "CC0"
        assert champs["author"] == "Projet AVATAR 3D (ENSPY)" and champs["description"]
        uuid = UUID(champs["uuid"])
        assert uuid not in identifiants
        identifiants.add(uuid)
        assert champs["obj_file"] == f"{nom}.obj"
        assert champs["material"] == f"{nom}.mhmat"
        mesh = (dossier / champs["obj_file"]).read_text(encoding="utf-8").splitlines()
        faces = [ligne.split()[1:] for ligne in mesh if ligne.startswith("f ")]
        assert {len(face) for face in faces} in ({3}, {4})
        assert all(len(v.split("/")) >= 2 and v.split("/")[1] for face in faces for v in face)
        assert sum(ligne.startswith("v ") for ligne in mesh) == len(lignes) > 0
        for ligne in lignes:
            assert len(ligne) in (1, 9)
            if len(ligne) == 9:
                assert sum(float(v) for v in ligne[3:6]) == pytest.approx(1.0, abs=.0002)
            assert all(0 <= int(i) < 19158 for i in ligne[:min(3, len(ligne))])
        materiau = (dossier / champs["material"]).read_text(encoding="utf-8").splitlines()
        textures = {cle: valeur for ligne in materiau if ligne and not ligne.startswith("//")
                    for cle, _, valeur in [ligne.partition(" ")]
                    if cle.lower().endswith("texture") and valeur.strip()}
        assert textures["diffuseTexture"] in (f"{nom}_diffuse.png", f"{nom}_diffuse.jpg")
        assert all((dossier / texture).is_file() for texture in textures.values())
        with (dossier / f"{nom}_masque.png").open("rb") as masque:
            entete = masque.read(26)
        assert entete[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack_from(">IIBB", entete, 16) == (1024, 1024, 8, 2)


def test_taille_des_livrables() -> None:
    tailles = [f.stat().st_size for f in SORTIE.rglob("*") if f.is_file()]
    assert max(tailles) <= 3_000_000
    assert sum(tailles) <= 40_000_000
    planches = RACINE / "docs" / "references_tenues" / "apercu_vetements"
    assert all(0 < f.stat().st_size <= 500_000 for f in planches.glob("*.png"))


@pytest.mark.parametrize(("premier", "second"), [
    ("mboa_pantalon_droit", "mboa_pantalon_sombre"),
    ("mboa_grand_boubou", "mboa_boubou_bamoun"),
])
def test_coupes_partagees(catalogue: dict, premier: str, second: str) -> None:
    if second not in catalogue:
        return

    def geometrie(nom: str) -> list[str]:
        obj = CLOTHES / nom / f"{nom}.obj"
        return [ligne for ligne in obj.read_text(encoding="utf-8").splitlines()
                if ligne.startswith(("v ", "f "))]

    assert geometrie(premier) == geometrie(second)

"""Tests de bout en bout de la ligne de commande : on lance `python -m core.cli` comme un utilisateur."""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

from core.outfits import ASSETS_DIR, OUTFITS_DIR
from core.presets_manager import load_preset

ROOT_DIR = Path(__file__).resolve().parent.parent


def _cli(*args: str) -> subprocess.CompletedProcess[str]:
    """Lance la CLI dans un vrai processus et renvoie code de retour, sortie et erreurs."""
    return subprocess.run(
        [sys.executable, "-m", "core.cli", *args],
        cwd=ROOT_DIR,
        check=False,  # on veut lire le code de retour nous-memes, meme en cas d'erreur
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )


def test_list_presets_affiche_les_fichiers_de_presets():
    res = _cli("list-presets")
    assert res.returncode == 0
    lignes = res.stdout.split()
    assert "personnage_a.json" in lignes
    assert len(lignes) >= 10


def test_parse_affiche_la_configuration_json():
    res = _cli("parse", "Femme de 60 ans", "--name", "Awa")
    assert res.returncode == 0
    cfg = json.loads(res.stdout)
    assert cfg["name"] == "Awa"
    assert cfg["age"] == 60
    assert cfg["gender_presentation"] == "feminine"


def test_parse_out_enregistre_le_fichier_meme_dans_un_dossier_absent(tmp_path: Path):
    cible = tmp_path / "sous" / "dossier" / "awa.json"
    res = _cli("parse", "Femme de 60 ans", "--name", "Awa", "--out", str(cible))
    assert res.returncode == 0
    assert json.loads(cible.read_text(encoding="utf-8"))["name"] == "Awa"


def test_variant_applique_age_coiffure_et_suffixe():
    base = load_preset("personnage_a")
    res = _cli("variant", "personnage_a", "--suffix", "v2", "--age-delta", "5", "--hair", "braids_long")
    assert res.returncode == 0
    cfg = json.loads(res.stdout)
    assert cfg["name"] == f"{base.name}_v2"
    assert cfg["age"] == base.age + 5
    assert cfg["hair"]["style"] == "braids_long"


def test_package_addon_cree_un_zip_installable(tmp_path: Path):
    cible = tmp_path / "addon.zip"
    res = _cli("package-addon", "--out", str(cible))
    assert res.returncode == 0
    with zipfile.ZipFile(cible) as zf:
        fichiers = set(zf.namelist())
        assert "mboa_avatar_3d/__init__.py" in fichiers
        assert "mboa_avatar_3d/assets/textures/textures.json" in fichiers
        for fichier in OUTFITS_DIR.rglob("*"):
            if fichier.is_file() and fichier.name != ".gitkeep":
                attendu = (Path("mboa_avatar_3d/assets") / fichier.relative_to(ASSETS_DIR)).as_posix()
                assert attendu in fichiers
        zf.extractall(tmp_path / "installe")
    paquet = tmp_path / "installe" / "mboa_avatar_3d"
    controle = """
import sys
from pathlib import Path
from types import ModuleType
paquet = Path(sys.argv[1])
module = ModuleType("mboa_avatar_3d")
module.__path__ = [str(paquet)]
sys.modules[module.__name__] = module
from mboa_avatar_3d.core.outfits import OUTFITS_DIR, palettes_mboa
assert OUTFITS_DIR == paquet / "assets" / "outfits"
assert len(palettes_mboa()) == 18
"""
    subprocess.run([sys.executable, "-c", controle, str(paquet)], check=True, timeout=30)


def test_variant_accepte_une_nouvelle_tenue():
    res = _cli("variant", "personnage_a", "--outfit", "traditional_toghu")
    assert res.returncode == 0
    assert json.loads(res.stdout)["outfit"]["style"] == "traditional_toghu"


def test_sans_commande_affiche_l_usage():
    res = _cli()
    assert res.returncode == 2  # code d'erreur standard d'argparse
    assert "usage: mboa-avatar" in res.stderr


# --- Erreurs de l'utilisateur : un message clair, jamais de trace Python (traceback) ---


def test_preset_inconnu_message_clair():
    res = _cli("variant", "inexistant")
    assert res.returncode == 1
    assert "Preset introuvable" in res.stderr
    assert "Traceback" not in res.stderr


def test_coiffure_invalide_liste_les_valeurs_possibles():
    res = _cli("variant", "personnage_a", "--hair", "afro")
    assert res.returncode == 2
    assert "afro_short" in res.stderr  # l'utilisateur voit les choix valides
    assert "Traceback" not in res.stderr


def test_tenue_invalide_liste_les_valeurs_possibles():
    res = _cli("variant", "personnage_a", "--outfit", "boubou")
    assert res.returncode == 2
    assert "traditional_boubou" in res.stderr
    assert "Traceback" not in res.stderr


def test_nom_vide_message_clair():
    res = _cli("parse", "homme", "--name", "")
    assert res.returncode == 1
    assert "name doit contenir entre 1 et 64 caracteres" in res.stderr
    assert "Traceback" not in res.stderr

"""Tests de la detection de l'executable Blender par le serveur web."""

from pathlib import Path

import pytest

from core.schema import AvatarConfig
from web_app import server


@pytest.fixture
def poste_sans_blender(monkeypatch, tmp_path: Path) -> Path:
    """Simule un poste ou Blender n'est ni configure, ni dans le PATH, ni installe."""
    monkeypatch.delenv("BLENDER_PATH", raising=False)
    monkeypatch.setattr(server.shutil, "which", lambda _name: None)
    monkeypatch.setattr(server, "WINDOWS_BLENDER_DIR", tmp_path / "Blender Foundation")
    monkeypatch.setattr(server, "LINUX_USER_BLENDER", tmp_path / "home" / "blender")
    return tmp_path


def _faux_blender(dossier: Path) -> Path:
    """Cree un fichier vide qui joue le role de blender.exe."""
    dossier.mkdir(parents=True)
    exe = dossier / "blender.exe"
    exe.write_text("")
    return exe


def test_aucun_blender_renvoie_none(poste_sans_blender):
    assert server._find_blender() is None


def test_variable_blender_path_prioritaire(poste_sans_blender, monkeypatch):
    exe = _faux_blender(poste_sans_blender / "perso")
    _faux_blender(poste_sans_blender / "Blender Foundation" / "Blender 4.2")
    monkeypatch.setenv("BLENDER_PATH", str(exe))
    assert server._find_blender() == str(exe)


def test_variable_blender_path_invalide_ignoree(poste_sans_blender, monkeypatch):
    monkeypatch.setenv("BLENDER_PATH", str(poste_sans_blender / "inexistant.exe"))
    assert server._find_blender() is None


def test_dossier_windows_version_4_la_plus_recente(poste_sans_blender):
    racine = poste_sans_blender / "Blender Foundation"
    _faux_blender(racine / "Blender 4.2")
    attendu = _faux_blender(racine / "Blender 4.10")
    _faux_blender(racine / "Blender 5.0")
    assert server._find_blender() == str(attendu)


def test_url_export_utilise_des_slashs():
    """Sous Windows, str(Path) met des antislash : l'URL doit toujours utiliser '/'."""
    chemin = server.EXPORTS_DIR / "web_previz" / "Avatar_Test.glb"
    assert server._export_url(chemin) == "/exports/web_previz/Avatar_Test.glb"


@pytest.mark.parametrize("nom", ["Kofi: le chef", "../../hors_exports", "a/b\\c"])
def test_fichiers_web_restent_dans_le_dossier_de_previsualisation(nom):
    glb, fbx = server._web_export_paths(AvatarConfig(name=nom))
    dossier = server.EXPORTS_DIR / "web_previz"
    assert glb.parent == dossier and fbx.parent == dossier
    assert ":" not in glb.name and glb.suffix == ".glb" and fbx.suffix == ".fbx"

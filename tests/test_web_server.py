"""Tests de la detection de l'executable Blender par le serveur web."""

import json
import threading
import urllib.error
import urllib.parse
import urllib.request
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
    glb, fbx = server._web_export_paths(AvatarConfig(name=nom), "abc123")
    dossier = server.EXPORTS_DIR / "web_previz"
    assert glb.parent == dossier and fbx.parent == dossier
    assert ":" not in glb.name and glb.suffix == ".glb" and fbx.suffix == ".fbx"


def test_deux_jobs_du_meme_nom_ont_des_fichiers_distincts():
    """Deux generations simultanees de 'Avatar_1' ne doivent pas s'ecraser."""
    cfg = AvatarConfig(name="Avatar_1")
    glb_a, fbx_a = server._web_export_paths(cfg, "job_a")
    glb_b, fbx_b = server._web_export_paths(cfg, "job_b")
    assert glb_a != glb_b and fbx_a != fbx_b
    assert glb_a.name.startswith("Avatar_1")


@pytest.fixture
def serveur():
    """Lance le vrai serveur web sur un port libre (0 = choisi par le systeme)."""
    httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.StudioHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def _requete(url: str, data: bytes | None = None) -> tuple[int, dict]:
    """Envoie la requete et renvoie (code HTTP, JSON de la reponse), erreurs comprises."""
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as res:
            return res.status, json.loads(res.read())
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read())


def test_preset_connu(serveur):
    code, corps = _requete(f"{serveur}/api/preset?name=personnage_a")
    assert code == 200 and corps["name"] == "Personnage_A_Boissons"


@pytest.mark.parametrize("nom", ["inexistant", str(server.ROOT_DIR / "presets" / "personnage_a.json")])
def test_preset_hors_liste_renvoie_404(serveur, nom):
    code, corps = _requete(f"{serveur}/api/preset?name={urllib.parse.quote(nom)}")
    assert code == 404 and "error" in corps


@pytest.mark.parametrize(
    "corps_envoye",
    [b"pas du json", b"[1, 2]", json.dumps({"description": "Femme de 30 ans", "name": ""}).encode()],
)
def test_parse_requete_invalide_renvoie_400(serveur, corps_envoye):
    code, corps = _requete(f"{serveur}/api/parse", data=corps_envoye)
    assert code == 400 and corps["error"]


def test_fichiers_statiques_servis_avec_bon_type_mime(serveur, monkeypatch, tmp_path: Path):
    """La route /static/ sert CSS et JS locaux avec le Content-Type adapte."""
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "styles.css").write_text("body { color: #fff; }", encoding="utf-8")
    (static_dir / "app.js").write_text("console.log('ok');", encoding="utf-8")
    monkeypatch.setattr(server, "WEB_DIR", tmp_path)
    monkeypatch.setattr(server, "STATIC_DIR", static_dir)

    with urllib.request.urlopen(f"{serveur}/static/styles.css", timeout=10) as res:
        assert res.status == 200
        assert "text/css" in res.headers["Content-Type"]
        assert b"color: #fff" in res.read()

    with urllib.request.urlopen(f"{serveur}/static/app.js", timeout=10) as res:
        assert res.status == 200
        assert "application/javascript" in res.headers["Content-Type"]


@pytest.mark.parametrize("chemin", ["/static/../server.py", "/static/%2e%2e/server.py", "/static/inexistant.css"])
def test_static_bloque_hors_dossier_et_absents(serveur, chemin):
    """Toute tentative de sortie du dossier static ou fichier absent renvoie 404."""
    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(f"{serveur}{chemin}", timeout=10)
    assert exc.value.code == 404


def test_page_accueil_reference_et_sert_les_assets_locaux(serveur):
    """La page d'accueil charge la feuille de styles et le script locaux de l'atelier."""
    with urllib.request.urlopen(f"{serveur}/", timeout=10) as res:
        html = res.read().decode("utf-8")
        assert res.status == 200
        assert "/static/styles.css" in html
        assert "/static/app.js" in html

    for chemin, mime in (("/static/styles.css", "text/css"), ("/static/app.js", "application/javascript")):
        with urllib.request.urlopen(f"{serveur}{chemin}", timeout=10) as res:
            assert res.status == 200
            assert mime in res.headers["Content-Type"]

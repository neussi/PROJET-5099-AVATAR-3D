"""Serveur Web local avec suivi de progression etape par etape pour Studio Mboa Motion."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from core.exporter import safe_file_stem
from core.nlp_parser import parse_description
from core.outfits import TENUES_MBOA, couleurs_defaut
from core.presets_manager import list_presets, load_preset
from core.schema import AvatarConfig, GenderPresentation

ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = Path(__file__).resolve().parent
STATIC_DIR = WEB_DIR / "static"
EXPORTS_DIR = ROOT_DIR / "exports"

STATIC_CONTENT_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml; charset=utf-8",
    ".png": "image/png",
    ".woff2": "font/woff2",
}

JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()


# Emplacements d'installation standard de Blender selon le systeme.
WINDOWS_BLENDER_DIR = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
LINUX_USER_BLENDER = Path.home() / ".local" / "bin" / "blender"


def _version_tuple(folder_name: str) -> tuple[int, ...]:
    """Extrait la version d'un dossier ("Blender 4.10" -> (4, 10)) pour un tri numerique."""
    return tuple(int(n) for n in re.findall(r"\d+", folder_name))


def _find_windows_blender() -> str | None:
    """Renvoie le blender.exe 4.x le plus recent du dossier d'installation Windows."""
    candidates = list(WINDOWS_BLENDER_DIR.glob("Blender 4.*/blender.exe"))
    if not candidates:
        return None
    return str(max(candidates, key=lambda exe: _version_tuple(exe.parent.name)))


def _find_blender() -> str | None:
    """Cherche Blender 4.x : BLENDER_PATH, puis PATH, puis emplacements standard."""
    for candidate in (
        os.environ.get("BLENDER_PATH"),
        shutil.which("blender"),
        _find_windows_blender(),
        str(LINUX_USER_BLENDER),
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def _export_url(path: Path) -> str:
    """Convertit un fichier exporte en URL ('/' sur tous les systemes, meme Windows)."""
    return "/" + path.relative_to(ROOT_DIR).as_posix()


def _web_export_paths(cfg: AvatarConfig, run_id: str) -> tuple[Path, Path]:
    """Chemins du GLB et du FBX de previsualisation, toujours dans exports/web_previz.

    run_id (identifiant unique de la generation) est ajoute au nom : deux generations
    simultanees du meme avatar n'ecrivent donc jamais dans le meme fichier.
    """
    stem = f"{safe_file_stem(cfg.name)}_{run_id}"
    out_dir = EXPORTS_DIR / "web_previz"
    return out_dir / f"{stem}.glb", out_dir / f"{stem}.fbx"


def _new_run_id() -> str:
    """Identifiant court et unique d'une generation (12 caracteres hexadecimaux)."""
    return uuid.uuid4().hex[:12]


def _run_blender_generate(
    cfg: AvatarConfig,
    run_id: str,
    progress_cb=None,
) -> tuple[Path, Path]:
    blender = _find_blender()
    if not blender:
        raise RuntimeError(
            "Blender 4.x introuvable sur le poste. Installez Blender 4.2 LTS ou definissez "
            "la variable d'environnement BLENDER_PATH vers l'executable blender."
        )

    if progress_cb:
        progress_cb(35, 1)

    out_glb, out_fbx = _web_export_paths(cfg, run_id)
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(dir=out_glb.parent) as temporaire:
        dossier = Path(temporaire)
        cfg_path = dossier / "avatar.json"
        cfg_path.write_text(json.dumps(cfg.to_dict()), encoding="utf-8")
        py_snippet = f'''\
import sys
from pathlib import Path
import bpy
sys.path.insert(0, {str(ROOT_DIR)!r})
from core.schema import AvatarConfig
from core.generator import build_avatar
from core.exporter import select_avatar_objects
from core.mpfb_background import activer_mpfb
from core.outfit_colors import textures_exportables
from core.skin import flat_skin_materials

activer_mpfb(Path({str(dossier / "etat_blender")!r}))
cfg = AvatarConfig.from_json_file({str(cfg_path)!r})
build_avatar(cfg, base_blend_path={str(ROOT_DIR / "assets" / "base" / "base_humanoid.blend")!r})
print("STEP:MORPH_OK", flush=True)
selection = select_avatar_objects()
options_fbx = ({{"path_mode": "COPY", "embed_textures": True}}
               if any(o.name.startswith("Outfit_mboa_") for o in selection) else {{}})
with flat_skin_materials(), textures_exportables(selection):
    bpy.ops.export_scene.gltf(filepath={str(out_glb)!r}, use_selection=True,
                             export_format="GLB", export_apply=True)
    print("STEP:GLB_OK", flush=True)
    bpy.ops.export_scene.fbx(filepath={str(out_fbx)!r}, use_selection=True, add_leaf_bones=False,
                            bake_anim=False, **options_fbx)
    print("STEP:FBX_OK", flush=True)
'''
        with subprocess.Popen(
            [blender, "--background", "--factory-startup", "--offline-mode",
             "--python-exit-code", "1", "--python-expr", py_snippet],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        ) as proc:
            lines: list[str] = []
            assert proc.stdout is not None
            for line in proc.stdout:
                lines.append(line)
                if "STEP:MORPH_OK" in line and progress_cb:
                    progress_cb(65, 2)
                elif "STEP:GLB_OK" in line and progress_cb:
                    progress_cb(88, 3)
                elif "STEP:FBX_OK" in line and progress_cb:
                    progress_cb(96, 4)

            rc = proc.wait(timeout=60)
            if rc != 0 or not (out_glb.is_file() and out_fbx.is_file()):
                raise RuntimeError("".join(lines[-20:]) or "?chec Blender")

    return out_glb, out_fbx


def _execute_job(job_id: str, payload: dict) -> None:
    t0 = time.perf_counter()

    def _update(pct: int, active_idx: int, status: str = "running", extra: dict | None = None) -> None:
        with JOBS_LOCK:
            job = JOBS[job_id]
            job["progress"] = pct
            job["status"] = status
            for idx, step in enumerate(job["steps"]):
                if status == "done" or idx < active_idx:
                    step["state"] = "done"
                elif idx == active_idx:
                    step["state"] = "in_progress"
                else:
                    step["state"] = "pending"
            if extra:
                job.update(extra)

    try:
        _update(15, 0)
        if payload.get("auto_parse") and payload.get("description"):
            cfg = parse_description(payload["description"], name=payload.get("name", "Studio_Web_Avatar"))
        else:
            cfg = AvatarConfig.from_dict(payload)
        _update(30, 1, extra={"config": cfg.to_dict()})

        out_glb, out_fbx = _run_blender_generate(cfg, job_id, progress_cb=_update)

        _update(
            100,
            5,
            status="done",
            extra={
                "glb_url": _export_url(out_glb),
                "fbx_url": _export_url(out_fbx),
                "elapsed_s": round(time.perf_counter() - t0, 2),
            },
        )
    # Volontairement large : ce code tourne dans un thread. Toute erreur non rattrapee
    # tuerait le thread sans rien dire, et la page attendrait un job "running" pour toujours.
    except Exception as exc:  # noqa: BLE001
        with JOBS_LOCK:
            JOBS[job_id]["status"] = "error"
            JOBS[job_id]["error"] = str(exc)


class StudioHandler(SimpleHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            html = (WEB_DIR / "index.html").read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if parsed.path == "/api/presets":
            names = [p.stem for p in list_presets()]
            self._send_json({"presets": names})
            return

        if parsed.path == "/api/outfit-colors":
            self._send_json({
                style.value: {genre.value: couleurs_defaut(style, genre)
                              for genre in GenderPresentation}
                for style in TENUES_MBOA
            })
            return

        if parsed.path == "/api/preset":
            qs = parse_qs(parsed.query)
            name = qs.get("name", ["personnage_a"])[0]
            # Seuls les presets de la liste sont servis (pas de chemin arbitraire sur le disque).
            if name not in {p.stem for p in list_presets()}:
                self._send_json({"error": f"Preset introuvable : {name}"}, status=HTTPStatus.NOT_FOUND)
                return
            self._send_json(load_preset(name).to_dict())
            return

        if parsed.path == "/api/job":
            qs = parse_qs(parsed.query)
            job_id = qs.get("id", [""])[0]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if job is None:
                self._send_json({"error": "Job introuvable"}, status=HTTPStatus.NOT_FOUND)
                return
            self._send_json(job)
            return

        if parsed.path.startswith("/static/"):
            rel = unquote(parsed.path.removeprefix("/static/")).lstrip("/")
            static_root = STATIC_DIR.resolve()
            target = (static_root / rel).resolve()
            if static_root in target.parents and target.is_file():
                data = target.read_bytes()
                ctype = STATIC_CONTENT_TYPES.get(target.suffix.lower(), "application/octet-stream")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

        if parsed.path.startswith("/vendor/"):
            rel = parsed.path.lstrip("/")
            target = (WEB_DIR / rel).resolve()
            if (WEB_DIR / "vendor").resolve() in target.parents and target.exists():
                data = target.read_bytes()
                ctype = "application/javascript; charset=utf-8" if target.suffix == ".js" else "application/octet-stream"
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

        if parsed.path.startswith("/exports/"):
            rel = parsed.path.lstrip("/")
            target = (ROOT_DIR / rel).resolve()
            if EXPORTS_DIR.resolve() in target.parents and target.exists():
                data = target.read_bytes()
                ctype = "model/gltf-binary" if target.suffix == ".glb" else "application/octet-stream"
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json({"error": "Corps de requete JSON invalide."}, status=HTTPStatus.BAD_REQUEST)
            return
        if not isinstance(body, dict):
            self._send_json({"error": "Le corps doit etre un objet JSON."}, status=HTTPStatus.BAD_REQUEST)
            return

        if self.path == "/api/parse":
            try:
                cfg = parse_description(body.get("description", ""), name=body.get("name", "Studio_Web_Avatar"))
            except ValueError as exc:  # ex. nom vide ou trop long refuse par le schema
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                return
            self._send_json(cfg.to_dict())
            return

        if self.path == "/api/jobs":
            job_id = _new_run_id()
            with JOBS_LOCK:
                JOBS[job_id] = {
                    "id": job_id,
                    "status": "running",
                    "progress": 5,
                    "steps": [
                        {"label": "Analyse semantique de la description", "state": "in_progress"},
                        {"label": "Application morphologie et carnation", "state": "pending"},
                        {"label": "Habillage modulaire (coiffure et tenue)", "state": "pending"},
                        {"label": "Export glTF (.glb) pour previsualisation 3D", "state": "pending"},
                        {"label": "Export FBX (.fbx) compatible Mixamo", "state": "pending"},
                    ],
                    "error": None,
                }
            thread = threading.Thread(target=_execute_job, args=(job_id, body), daemon=True)
            thread.start()
            self._send_json({"job_id": job_id})
            return

        if self.path == "/api/generate":
            t0 = time.perf_counter()
            try:
                cfg = AvatarConfig.from_dict(body)
                out_glb, out_fbx = _run_blender_generate(cfg, _new_run_id())
                self._send_json({
                    "glb_url": _export_url(out_glb),
                    "fbx_url": _export_url(out_fbx),
                    "elapsed_s": round(time.perf_counter() - t0, 2),
                })
            except (BrokenPipeError, ConnectionResetError):
                pass
            # Volontairement large : quelle que soit l'erreur (Blender, schema, disque),
            # le client doit recevoir une reponse JSON 500 plutot qu'une connexion coupee.
            except Exception as exc:  # noqa: BLE001
                self._send_json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        self.send_error(HTTPStatus.NOT_FOUND)


def main(port: int = 8088) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), StudioHandler)
    print(f"Studio Web Mboa Avatar 3D pret sur http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()

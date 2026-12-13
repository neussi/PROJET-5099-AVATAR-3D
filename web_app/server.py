"""Serveur Web local (bibliotheque standard Python) pour previsualisation 3D."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from core.nlp_parser import parse_description
from core.presets_manager import list_presets, load_preset
from core.schema import AvatarConfig

ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = Path(__file__).resolve().parent
EXPORTS_DIR = ROOT_DIR / "exports"


def _find_blender() -> str | None:
    for candidate in (
        shutil.which("blender"),
        str(Path.home() / ".local" / "bin" / "blender"),
    ):
        if candidate and Path(candidate).exists():
            return candidate
    return None


def _run_blender_generate(cfg: AvatarConfig) -> Path:
    blender = _find_blender()
    if not blender:
        raise RuntimeError("Blender 4.x introuvable sur le poste.")

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
        tmp.write(json.dumps(cfg.to_dict()))
        cfg_path = Path(tmp.name)

    out_glb = EXPORTS_DIR / "web_previz" / f"{cfg.name}.glb"
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    py_snippet = (
        "import sys, bpy; "
        f"sys.path.insert(0, {str(ROOT_DIR)!r}); "
        "from core.schema import AvatarConfig; "
        "from core.generator import build_avatar; "
        f"cfg = AvatarConfig.from_json_file({str(cfg_path)!r}); "
        f"build_avatar(cfg, base_blend_path={str(ROOT_DIR / 'assets' / 'base' / 'base_humanoid.blend')!r}); "
        "bpy.ops.object.select_all(action='DESELECT'); "
        "allowed = {'Mboa_Base_Body', 'Mboa_Armature_Mixamo', 'Mboa_Eye_L', 'Mboa_Eye_R', 'Mboa_Iris_L', 'Mboa_Iris_R'}; "
        "[o.select_set(True) for o in bpy.data.objects if not o.hide_render and (o.name in allowed or o.name.startswith('Hair_') or o.name.startswith('Outfit_'))]; "
        f"bpy.ops.export_scene.gltf(filepath={str(out_glb)!r}, use_selection=True, export_format='GLB', export_apply=True)"
    )

    try:
        proc = subprocess.run(
            [blender, "--background", "--python-expr", py_snippet],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr or proc.stdout or "Echec Blender")
    finally:
        cfg_path.unlink(missing_ok=True)

    return out_glb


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

        if parsed.path == "/api/preset":
            qs = parse_qs(parsed.query)
            name = qs.get("name", ["personnage_a"])[0]
            cfg = load_preset(name)
            self._send_json(cfg.to_dict())
            return

        if parsed.path.startswith("/exports/"):
            rel = parsed.path.lstrip("/")
            target = (ROOT_DIR / rel).resolve()
            if EXPORTS_DIR.resolve() in target.parents and target.exists():
                data = target.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "model/gltf-binary")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")

        if self.path == "/api/parse":
            cfg = parse_description(body.get("description", ""))
            self._send_json(cfg.to_dict())
            return

        if self.path == "/api/generate":
            t0 = time.perf_counter()
            try:
                cfg = AvatarConfig.from_dict(body)
                glb_path = _run_blender_generate(cfg)
                rel_url = "/" + str(glb_path.relative_to(ROOT_DIR))
                self._send_json({
                    "glb_url": rel_url,
                    "elapsed_s": round(time.perf_counter() - t0, 2),
                })
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as exc:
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

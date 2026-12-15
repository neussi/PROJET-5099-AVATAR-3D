"""Interface en ligne de commande pour tester, generer des presets et packager l'add-on."""

from __future__ import annotations

import argparse
import ast
import sys
import zipfile
from pathlib import Path

from core.nlp_parser import parse_description
from core.outfits import ASSETS_DIR, OUTFITS_DIR
from core.presets_manager import create_variant, list_presets, load_preset
from core.schema import HairStyleId, OutfitStyleId

ROOT_DIR = Path(__file__).resolve().parent.parent
ADDON_PACKAGES = ("blender_addon", "core")


def _make_imports_relative(source: str, depth: int) -> str:
    """Transforme `from core.x import y` en `from ..core.x import y` pour la copie de l'add-on.

    Dans le depot, `core` et `blender_addon` sont des paquets de premier niveau. Dans le zip, ils
    deviennent `mboa_avatar_3d.core` et `mboa_avatar_3d.blender_addon`. Avec des imports relatifs,
    l'add-on n'a plus besoin d'ajouter son dossier a sys.path et ne prend plus le nom global
    `core` : sa copie ne masque donc plus celle du depot (serveur web, scripts).
    `depth` est le nombre de parties du chemin du fichier (core/generator.py -> 2 -> `..`).
    """
    lines = source.splitlines(keepends=True)
    for node in ast.walk(ast.parse(source)):
        if (
            isinstance(node, ast.ImportFrom)
            and node.level == 0
            and (node.module or "").split(".")[0] in ADDON_PACKAGES
        ):
            index, col = node.lineno - 1, node.col_offset
            lines[index] = lines[index][:col] + lines[index][col:].replace("from ", "from " + "." * depth, 1)
    return "".join(lines)


def package_blender_addon(output_zip: str | Path | None = None) -> Path:
    """Empaquette blender_addon/ et core/ dans un fichier .zip installable dans Blender."""
    target = Path(output_zip) if output_zip else ROOT_DIR / "dist" / "mboa_avatar_3d_addon.zip"
    target.parent.mkdir(parents=True, exist_ok=True)

    root_init = (
        '"""Point d\'entree de l\'add-on Blender Mboa Avatar 3D."""\n\n'
        "bl_info = {\n"
        '    "name": "Mboa Avatar 3D Generator",\n'
        '    "author": "Groupe 3 - ENSPY (UE ANI IA 5099)",\n'
        '    "version": (0, 2, 0),\n'
        '    "blender": (4, 0, 0),\n'
        '    "location": "View3D > Sidebar > Mboa Avatar",\n'
        '    "description": "Generation parametrique et textuelle d\'avatars 3D",\n'
        '    "category": "Object",\n'
        "}\n\n"
        "from .blender_addon import register, unregister\n\n"
        '__all__ = ["bl_info", "register", "unregister"]\n'
    )

    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("mboa_avatar_3d/__init__.py", root_init)
        for folder_name in ADDON_PACKAGES:
            folder = ROOT_DIR / folder_name
            for file_path in folder.rglob("*.py"):
                if "__pycache__" in file_path.parts:
                    continue
                relative = file_path.relative_to(ROOT_DIR)
                source = _make_imports_relative(file_path.read_text(encoding="utf-8"), depth=len(relative.parts))
                zf.writestr(str(Path("mboa_avatar_3d") / relative), source)
        # Les presets JSON sont lus par core/presets_manager.py dans mboa_avatar_3d/presets/.
        for preset_path in list_presets():
            arcname = Path("mboa_avatar_3d") / "presets" / preset_path.name
            zf.write(preset_path, arcname=str(arcname))
        fichiers = sorted(p for p in OUTFITS_DIR.rglob("*") if p.is_file() and not p.name.startswith("."))
        fichiers.append(ASSETS_DIR / "textures" / "textures.json")
        for fichier in fichiers:
            arcname = Path("mboa_avatar_3d") / fichier.relative_to(ASSETS_DIR.parent)
            zf.write(fichier, arcname=arcname.as_posix())
    return target


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="mboa-avatar",
        description="Outil CLI AVATAR 3D pour Studio Mboa Motion",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    parse_cmd = sub.add_parser("parse", help="Convertit une description FR en JSON")
    parse_cmd.add_argument("description", type=str)
    parse_cmd.add_argument("--name", type=str, default="Avatar_Mboa")
    parse_cmd.add_argument("--out", type=str, default="")

    sub.add_parser("list-presets", help="Liste les presets disponibles")

    var_cmd = sub.add_parser("variant", help="Genere une variante depuis un preset")
    var_cmd.add_argument("preset", type=str)
    var_cmd.add_argument("--suffix", type=str, default="var")
    var_cmd.add_argument("--age-delta", type=int, default=0)
    # choices : argparse refuse toute autre valeur et affiche la liste des valeurs possibles.
    var_cmd.add_argument("--hair", choices=[h.value for h in HairStyleId], default=None)
    var_cmd.add_argument("--outfit", choices=[o.value for o in OutfitStyleId], default=None)

    pkg_cmd = sub.add_parser("package-addon", help="Cree le zip installable dans Blender 4.x")
    pkg_cmd.add_argument("--out", type=str, default="")

    args = parser.parse_args()
    try:
        return _run_command(args)
    except (FileNotFoundError, ValueError) as exc:
        # Erreur de l'utilisateur (preset absent, valeur refusee par le schema) :
        # un message court sur la sortie d'erreur plutot qu'une trace Python.
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1


def _run_command(args: argparse.Namespace) -> int:
    """Execute la sous-commande choisie et renvoie le code de sortie (0 = succes)."""
    if args.command == "parse":
        cfg = parse_description(args.description, name=args.name)
        if args.out:
            out_path = cfg.to_json_file(args.out)
            print(f"Configuration enregistree : {out_path}")
        else:
            import json
            print(json.dumps(cfg.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "list-presets":
        for p in list_presets():
            print(p.name)
        return 0

    if args.command == "variant":
        base = load_preset(args.preset)
        hair = HairStyleId(args.hair) if args.hair else None
        outfit = OutfitStyleId(args.outfit) if args.outfit else None
        var_cfg = create_variant(
            base,
            variant_suffix=args.suffix,
            age_delta=args.age_delta,
            hair_style=hair,
            outfit_style=outfit,
        )
        import json
        print(json.dumps(var_cfg.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "package-addon":
        zip_path = package_blender_addon(args.out or None)
        print(f"Add-on package cree : {zip_path}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

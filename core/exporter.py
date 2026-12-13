"""Export multi-format (FBX, OBJ, glTF) avec organisation automatique des fichiers."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from core.schema import AvatarConfig, ExportConfig

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None


def build_export_filename(config: AvatarConfig, fmt: str) -> str:
    """Genere un nom de fichier normalise pour le pipeline Studio Mboa Motion."""
    safe_name = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in config.name)
    stamp = datetime.now().strftime("%Y%m%d")
    ext = "glb" if fmt == "gltf" else fmt
    return f"{safe_name}_{config.hair.style.value}_{stamp}.{ext}"


def build_export_path(config: AvatarConfig, export_cfg: ExportConfig, fmt: str) -> Path:
    """Construit le chemin complet range par personnage et format."""
    safe_name = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in config.name)
    base_dir = Path(export_cfg.output_dir) / safe_name
    return base_dir / build_export_filename(config, fmt)


def select_avatar_objects() -> int:
    """Selectionne automatiquement les objets visibles de l'avatar avant export."""
    if bpy is None:
        return 0
    bpy.ops.object.select_all(action="DESELECT")
    allowed = {"Mboa_Base_Body", "Mboa_Armature_Mixamo", "Mboa_Eyes", "Mboa_Eyebrows", "Mboa_Sneakers"}
    count = 0
    for obj in bpy.data.objects:
        if obj.hide_render:
            continue
        if obj.name in allowed or obj.name.startswith(("Hair_", "Outfit_", "Acc_")):
            obj.select_set(True)
            count += 1
    return count


def export_avatar(config: AvatarConfig, export_cfg: ExportConfig) -> list[Path]:
    """Exporte l'avatar courant vers les formats demandes."""
    if bpy is None:
        raise RuntimeError("Execution requise dans Blender 4.x.")

    select_avatar_objects()
    generated_files: list[Path] = []

    for fmt in export_cfg.formats:
        target = build_export_path(config, export_cfg, fmt)
        target.parent.mkdir(parents=True, exist_ok=True)
        if fmt == "fbx":
            bpy.ops.export_scene.fbx(
                filepath=str(target),
                use_selection=True,
                add_leaf_bones=False,
                bake_anim=False,
            )
        elif fmt == "obj":
            bpy.ops.wm.obj_export(filepath=str(target), export_selected_objects=True)
        elif fmt == "gltf":
            bpy.ops.export_scene.gltf(
                filepath=str(target),
                use_selection=True,
                export_format="GLB",
                export_apply=True,
            )
        generated_files.append(target)

    return generated_files

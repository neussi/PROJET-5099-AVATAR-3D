"""Export multi-format (FBX, OBJ, glTF) avec organisation automatique des fichiers."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from core.outfit_colors import textures_exportables
from core.schema import AvatarConfig, ExportConfig
from core.skin import flat_skin_materials

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None

# Objets qui composent l'avatar (meme regle que la previsualisation web).
AVATAR_OBJECT_NAMES = {
    "Mboa_Base_Body",
    "Mboa_Armature_Mixamo",
    "Mboa_Eyes",
    "Mboa_Eyebrows",
    "Mboa_Sneakers",
}
AVATAR_OBJECT_PREFIXES = ("Hair_", "Outfit_", "Acc_")


def is_avatar_name(name: str) -> bool:
    """Vrai si un objet de ce nom fait partie de l'avatar (visible ou non)."""
    return name in AVATAR_OBJECT_NAMES or name.startswith(AVATAR_OBJECT_PREFIXES)


def is_avatar_object(name: str, hide_render: bool) -> bool:
    """Vrai si l'objet fait partie de l'avatar et est visible au rendu."""
    return not hide_render and is_avatar_name(name)


def select_avatar_objects() -> list:
    """Selectionne uniquement les objets visibles de l'avatar et les renvoie."""
    if bpy is None:
        raise RuntimeError("Execution requise dans Blender 4.x.")

    selection = []
    for obj in bpy.context.view_layer.objects:
        keep = is_avatar_object(obj.name, obj.hide_render)
        obj.select_set(keep)
        if keep:
            selection.append(obj)
    return selection


def safe_file_stem(name: str) -> str:
    """Nom de fichier sur : lettres, chiffres, '_' et '-' ; tout le reste devient '_'.

    Empeche les caracteres interdits sous Windows (':' '?' ...) et les remontees de dossier ('../').
    """
    return "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in name)


def build_export_filename(config: AvatarConfig, fmt: str) -> str:
    """Genere un nom de fichier normalise pour le pipeline Studio Mboa Motion."""
    safe_name = safe_file_stem(config.name)
    stamp = datetime.now().strftime("%Y%m%d")
    ext = "glb" if fmt == "gltf" else fmt
    return f"{safe_name}_{config.hair.style.value}_{stamp}.{ext}"


def build_export_path(config: AvatarConfig, export_cfg: ExportConfig, fmt: str) -> Path:
    """Construit le chemin complet range par personnage et format."""
    safe_name = safe_file_stem(config.name)
    base_dir = Path(export_cfg.output_dir) / safe_name
    return base_dir / build_export_filename(config, fmt)


def export_avatar(config: AvatarConfig, export_cfg: ExportConfig) -> list[Path]:
    """Selectionne l'avatar puis l'exporte vers les formats demandes."""
    if bpy is None:
        raise RuntimeError("Execution requise dans Blender 4.x.")

    selection = select_avatar_objects()
    if not selection:
        raise RuntimeError(
            "Aucun objet d'avatar dans la scene : generez l'avatar avant d'exporter."
        )

    generated_files: list[Path] = []

    dossier_obj = (build_export_path(config, export_cfg, "obj").parent
                   if "obj" in export_cfg.formats else None)
    with flat_skin_materials(), textures_exportables(selection, dossier_obj):
        for fmt in export_cfg.formats:
            target = build_export_path(config, export_cfg, fmt)
            target.parent.mkdir(parents=True, exist_ok=True)
            if fmt == "fbx":
                bpy.ops.export_scene.fbx(
                    filepath=str(target),
                    use_selection=True,
                    add_leaf_bones=False,
                    # Une prise d'animation par piste NLA (Respiration_Studio, Marche_4D),
                    # sans les actions d'autres objets du fichier.
                    bake_anim=True,
                    bake_anim_use_nla_strips=True,
                    bake_anim_use_all_actions=False,
                    # Textures copiees dans le .fbx : sans cela il ne garde que des chemins
                    # absolus vers ce poste, et les textures manquent chez le studio.
                    path_mode="COPY",
                    embed_textures=True,
                )
            elif fmt == "obj":
                bpy.ops.wm.obj_export(
                    filepath=str(target), export_selected_objects=True, path_mode="RELATIVE",
                )
            elif fmt == "gltf":
                bpy.ops.export_scene.gltf(
                    filepath=str(target),
                    use_selection=True,
                    export_format="GLB",
                    export_apply=True,
                )
            generated_files.append(target)

    return generated_files

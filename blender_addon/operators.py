"""Operateurs Blender pour generer, gerer les presets, dupliquer et exporter."""

import json

import bpy  # type: ignore

from core.exporter import export_avatar
from core.generator import build_avatar
from core.nlp_parser import parse_description
from core.presets_manager import apply_ui_overrides, create_variant, load_preset, save_preset
from core.schema import AvatarConfig, ExportConfig

# Propriete du panneau -> chemin du champ dans AvatarConfig.
UI_FIELDS = {
    "avatar_name": "name",
    "description_text": "description",
    "age": "age",
    "melanin": "skin.melanin",
    "undertone": "skin.undertone",
    "height_scale": "morphology.height_scale",
    "body_weight": "morphology.body_weight",
    "muscularity": "morphology.muscularity",
    "face_roundness": "facial_traits.face_roundness",
    "nose_width": "facial_traits.nose_width",
    "lip_fullness": "facial_traits.lip_fullness",
    "hair_style": "hair.style",
    "outfit_style": "outfit.style",
}


def _props_to_config(props) -> AvatarConfig:
    """Repart de la configuration complete chargee et y applique les valeurs du panneau."""
    base = json.loads(props.config_json) if props.config_json else AvatarConfig().to_dict()
    overrides = {path: getattr(props, prop) for prop, path in UI_FIELDS.items()}
    return apply_ui_overrides(base, overrides)


def _apply_config_to_props(props, cfg: AvatarConfig) -> None:
    # Memorise la configuration complete, y compris les champs absents du panneau.
    props.config_json = json.dumps(cfg.to_dict())
    props.avatar_name = cfg.name
    props.description_text = cfg.description
    props.age = cfg.age
    props.melanin = cfg.skin.melanin
    props.undertone = cfg.skin.undertone
    props.body_weight = cfg.morphology.body_weight
    props.muscularity = cfg.morphology.muscularity
    props.height_scale = cfg.morphology.height_scale
    props.face_roundness = cfg.facial_traits.face_roundness
    props.nose_width = cfg.facial_traits.nose_width
    props.lip_fullness = cfg.facial_traits.lip_fullness
    props.hair_style = cfg.hair.style.value
    props.outfit_style = cfg.outfit.style.value

    if bpy.data.objects.get("Mboa_Base_Body") is not None:
        build_avatar(cfg)


class MBOA_OT_GenerateFromText(bpy.types.Operator):
    bl_idname = "mboa.generate_from_text"
    bl_label = "Generer depuis la description"
    bl_description = "Analyse la description et met a jour les curseurs et l'avatar"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = parse_description(props.description_text, name=props.avatar_name)
        _apply_config_to_props(props, cfg)
        self.report({"INFO"}, f"Parametres appliques pour {cfg.name}")
        return {"FINISHED"}


class MBOA_OT_LoadPreset(bpy.types.Operator):
    bl_idname = "mboa.load_preset"
    bl_label = "Charger le preset"
    bl_description = "Charge un preset de diversite predefini"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = load_preset(props.preset_choice)
        _apply_config_to_props(props, cfg)
        self.report({"INFO"}, f"Preset charge : {cfg.name}")
        return {"FINISHED"}


class MBOA_OT_SavePreset(bpy.types.Operator):
    bl_idname = "mboa.save_preset"
    bl_label = "Sauvegarder comme preset"
    bl_description = "Enregistre la configuration actuelle dans presets/"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = _props_to_config(props)
        path = save_preset(cfg)
        self.report({"INFO"}, f"Preset sauvegarde : {path.name}")
        return {"FINISHED"}


class MBOA_OT_CreateVariant(bpy.types.Operator):
    bl_idname = "mboa.create_variant"
    bl_label = "Creer une variante"
    bl_description = "Duplique la configuration courante avec une variation d'age"

    def execute(self, context):
        props = context.scene.mboa_avatar
        base = _props_to_config(props)
        variant = create_variant(base, variant_suffix="var", age_delta=5)
        _apply_config_to_props(props, variant)
        self.report({"INFO"}, f"Variante creee : {variant.name}")
        return {"FINISHED"}


class MBOA_OT_ExportAvatar(bpy.types.Operator):
    bl_idname = "mboa.export_avatar"
    bl_label = "Exporter l'avatar"
    bl_description = "Exporte l'avatar vers le dossier exports/ situe a cote du fichier .blend"

    def execute(self, context):
        if not bpy.data.filepath:
            self.report({"ERROR"}, "Enregistrez d'abord le fichier .blend : l'export se fait a cote.")
            return {"CANCELLED"}

        props = context.scene.mboa_avatar
        cfg = _props_to_config(props)
        # "//" designe le dossier du fichier .blend ouvert.
        exp_cfg = ExportConfig(formats=[props.export_format], output_dir=bpy.path.abspath("//exports"))
        try:
            files = export_avatar(cfg, exp_cfg)
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Export termine : {files[0]}")
        return {"FINISHED"}

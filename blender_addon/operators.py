"""Operateurs Blender pour generer, gerer les presets, dupliquer et exporter."""

import bpy  # type: ignore

from core.exporter import export_avatar
from core.generator import build_avatar
from core.nlp_parser import parse_description
from core.presets_manager import create_variant, load_preset, save_preset
from core.schema import (
    AvatarConfig,
    ExportConfig,
    FacialTraitsConfig,
    HairConfig,
    HairStyleId,
    MorphologyConfig,
    OutfitConfig,
    OutfitStyleId,
    SkinConfig,
)


def _props_to_config(props) -> AvatarConfig:
    return AvatarConfig(
        name=props.avatar_name,
        description=props.description_text,
        age=props.age,
        skin=SkinConfig(melanin=props.melanin, undertone=props.undertone),
        morphology=MorphologyConfig(
            height_scale=props.height_scale,
            body_weight=props.body_weight,
            muscularity=props.muscularity,
        ),
        facial_traits=FacialTraitsConfig(
            face_roundness=props.face_roundness,
            nose_width=props.nose_width,
            lip_fullness=props.lip_fullness,
        ),
        hair=HairConfig(style=HairStyleId(props.hair_style)),
        outfit=OutfitConfig(style=OutfitStyleId(props.outfit_style)),
    )


def _apply_config_to_props(props, cfg: AvatarConfig) -> None:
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
    bl_description = "Exporte l'avatar selectionne vers le dossier exports/"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = _props_to_config(props)
        exp_cfg = ExportConfig(formats=[props.export_format])
        files = export_avatar(cfg, exp_cfg)
        self.report({"INFO"}, f"Export termine : {files[0]}")
        return {"FINISHED"}

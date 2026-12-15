"""Operateurs Blender pour generer, gerer les presets, dupliquer et exporter."""

import json

import bpy  # type: ignore

from blender_addon.properties import user_presets_dir
from core.exporter import export_avatar
from core.generator import build_avatar, check_mpfb_prerequisites
from core.nlp_parser import parse_description
from core.presets_manager import (
    config_from_ui,
    create_variant,
    find_preset,
    load_preset,
    save_preset,
)
from core.schema import AvatarConfig, ExportConfig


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
    props.outfit_primary_color = cfg.outfit.primary_color_hex
    props.outfit_secondary_color = cfg.outfit.secondary_color_hex
    props.analysis_summary = (
        f"{cfg.gender_presentation.value} | {cfg.age} ans | {cfg.hair.style.value} | {cfg.outfit.style.value}"
    )


def _build_or_report(operator, cfg: AvatarConfig) -> bool:
    """Genere l'avatar, ou affiche pourquoi c'est impossible (MPFB ou son pack d'assets absent)."""
    problem = check_mpfb_prerequisites(bpy)
    if problem is not None:
        operator.report({"ERROR"}, problem)
        return False
    build_avatar(cfg)
    return True


class MBOA_OT_AnalyzeText(bpy.types.Operator):
    bl_idname = "mboa.analyze_text"
    bl_label = "1. Analyser la description"
    bl_description = "Analyse la description et remplit les curseurs avant generation"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = parse_description(props.description_text, name=props.avatar_name)
        _apply_config_to_props(props, cfg)
        self.report({"INFO"}, f"Analyse terminee : {props.analysis_summary}")
        return {"FINISHED"}


class MBOA_OT_GenerateAvatar(bpy.types.Operator):
    bl_idname = "mboa.generate_avatar"
    bl_label = "2. Generer l'avatar 3D"
    bl_description = "Genere ou met a jour le personnage 3D avec les reglages actuels"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = config_from_ui(props)
        if not _build_or_report(self, cfg):
            return {"CANCELLED"}
        self.report({"INFO"}, f"Avatar 3D genere : {cfg.name}")
        return {"FINISHED"}


class MBOA_OT_GenerateFromText(bpy.types.Operator):
    bl_idname = "mboa.generate_from_text"
    bl_label = "Generer en 1 clic"
    bl_description = "Analyse la description et genere immediatement l'avatar 3D"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = parse_description(props.description_text, name=props.avatar_name)
        _apply_config_to_props(props, cfg)
        if not _build_or_report(self, cfg):
            return {"CANCELLED"}
        self.report({"INFO"}, f"Avatar 3D genere : {cfg.name}")
        return {"FINISHED"}


class MBOA_OT_LoadPreset(bpy.types.Operator):
    bl_idname = "mboa.load_preset"
    bl_label = "Charger le preset"
    bl_description = "Charge un preset de diversite predefini"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = load_preset(find_preset(props.preset_choice, user_presets_dir()))
        _apply_config_to_props(props, cfg)
        if not _build_or_report(self, cfg):
            return {"CANCELLED"}
        self.report({"INFO"}, f"Preset charge : {cfg.name}")
        return {"FINISHED"}


class MBOA_OT_SavePreset(bpy.types.Operator):
    bl_idname = "mboa.save_preset"
    bl_label = "Sauvegarder comme preset"
    bl_description = "Enregistre la configuration actuelle dans vos presets personnels"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = config_from_ui(props)
        path = save_preset(cfg, presets_dir=user_presets_dir())
        self.report({"INFO"}, f"Preset sauvegarde : {path}")
        return {"FINISHED"}


class MBOA_OT_CreateVariant(bpy.types.Operator):
    bl_idname = "mboa.create_variant"
    bl_label = "Creer une variante"
    bl_description = "Duplique la configuration courante avec une variation d'age"

    def execute(self, context):
        props = context.scene.mboa_avatar
        base = config_from_ui(props)
        variant = create_variant(base, variant_suffix="var", age_delta=5)
        _apply_config_to_props(props, variant)
        if not _build_or_report(self, variant):
            return {"CANCELLED"}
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
        cfg = config_from_ui(props)
        # "//" designe le dossier du fichier .blend ouvert.
        exp_cfg = ExportConfig(formats=[props.export_format], output_dir=bpy.path.abspath("//exports"))
        try:
            files = export_avatar(cfg, exp_cfg)
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Export termine : {files[0]}")
        return {"FINISHED"}

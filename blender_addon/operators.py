"""Operateurs Blender pour generer, dupliquer et exporter un avatar."""

import bpy  # type: ignore

from core.exporter import export_avatar
from core.generator import apply_morphology, apply_skin_shader
from core.nlp_parser import parse_description
from core.schema import AvatarConfig, ExportConfig, MorphologyConfig, SkinConfig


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
    )


class MBOA_OT_GenerateFromText(bpy.types.Operator):
    bl_idname = "mboa.generate_from_text"
    bl_label = "Generer depuis la description"
    bl_description = "Analyse la description et met a jour les curseurs et l'avatar"

    def execute(self, context):
        props = context.scene.mboa_avatar
        cfg = parse_description(props.description_text, name=props.avatar_name)

        props.age = cfg.age
        props.melanin = cfg.skin.melanin
        props.undertone = cfg.skin.undertone
        props.body_weight = cfg.morphology.body_weight
        props.muscularity = cfg.morphology.muscularity
        props.height_scale = cfg.morphology.height_scale
        props.nose_width = cfg.facial_traits.nose_width
        props.lip_fullness = cfg.facial_traits.lip_fullness

        body_obj = bpy.data.objects.get("Mboa_Base_Body")
        if body_obj is not None:
            apply_morphology(body_obj, cfg)
            apply_skin_shader(body_obj, cfg)

        self.report({"INFO"}, f"Parametres appliques pour {cfg.name}")
        return {"FINISHED"}


class MBOA_OT_CreateVariant(bpy.types.Operator):
    bl_idname = "mboa.create_variant"
    bl_label = "Creer une variante"
    bl_description = "Duplique la configuration courante avec une variation legere"

    def execute(self, context):
        props = context.scene.mboa_avatar
        props.avatar_name = f"{props.avatar_name}_var"
        props.age = min(90, props.age + 5)
        self.report({"INFO"}, f"Variante creee : {props.avatar_name}")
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

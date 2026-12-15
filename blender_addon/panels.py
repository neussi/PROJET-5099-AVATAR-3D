"""Panneau lateral N-Panel de l'add-on Mboa Avatar 3D."""

import textwrap

import bpy  # type: ignore

from core.generator import check_mpfb_prerequisites


class MBOA_PT_MainPanel(bpy.types.Panel):
    bl_label = "Mboa Avatar 3D"
    bl_idname = "MBOA_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Mboa Avatar"

    def draw(self, context):
        layout = self.layout
        props = context.scene.mboa_avatar

        problem = check_mpfb_prerequisites(bpy)
        if problem is not None:
            box_alert = layout.box()
            box_alert.alert = True
            box_alert.label(text="Generation impossible", icon="ERROR")
            # Un label Blender ne revient pas a la ligne : on decoupe le message nous-memes.
            for line in textwrap.wrap(problem, width=40):
                box_alert.label(text=line)

        box_text = layout.box()
        box_text.label(text="1. Description & Analyse (FR)")
        box_text.prop(props, "avatar_name")
        box_text.prop(props, "description_text", text="")
        row_text = box_text.row(align=True)
        row_text.operator("mboa.analyze_text", icon="VIEWZOOM")
        row_text.operator("mboa.generate_from_text", icon="PLAY")
        box_text.label(text=props.analysis_summary)

        box_preset = layout.box()
        box_preset.label(text="Presets de diversite")
        box_preset.prop(props, "preset_choice", text="")
        row = box_preset.row(align=True)
        row.operator("mboa.load_preset", icon="FILE_FOLDER")
        row.operator("mboa.save_preset", icon="FILE_TICK")

        box_morph = layout.box()
        box_morph.label(text="Morphologie et Carnation")
        box_morph.prop(props, "age")
        box_morph.prop(props, "melanin")
        box_morph.prop(props, "undertone")
        box_morph.prop(props, "height_scale")
        box_morph.prop(props, "body_weight")
        box_morph.prop(props, "muscularity")
        box_morph.prop(props, "face_roundness")
        box_morph.prop(props, "nose_width")
        box_morph.prop(props, "lip_fullness")

        box_style = layout.box()
        box_style.label(text="Coiffure et Tenue")
        box_style.prop(props, "hair_style")
        box_style.prop(props, "outfit_style")
        box_style.prop(props, "outfit_primary_color")
        box_style.prop(props, "outfit_secondary_color")

        box_actions = layout.box()
        box_actions.label(text="3. Generation, Variantes & Export")
        box_actions.operator("mboa.generate_avatar", icon="OUTLINER_OB_ARMATURE")
        box_actions.operator("mboa.create_variant", icon="DUPLICATE")
        box_actions.prop(props, "export_format")
        box_actions.operator("mboa.export_avatar", icon="EXPORT")

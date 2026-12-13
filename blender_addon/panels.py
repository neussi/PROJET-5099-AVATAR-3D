"""Panneau lateral N-Panel de l'add-on Mboa Avatar 3D."""

import bpy  # type: ignore


class MBOA_PT_MainPanel(bpy.types.Panel):
    bl_label = "Mboa Avatar 3D"
    bl_idname = "MBOA_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Mboa Avatar"

    def draw(self, context):
        layout = self.layout
        props = context.scene.mboa_avatar

        box_text = layout.box()
        box_text.label(text="Description physique (FR)")
        box_text.prop(props, "avatar_name")
        box_text.prop(props, "description_text", text="")
        box_text.operator("mboa.generate_from_text", icon="PLAY")

        box_morph = layout.box()
        box_morph.label(text="Morphologie et Carnation")
        box_morph.prop(props, "age")
        box_morph.prop(props, "melanin")
        box_morph.prop(props, "undertone")
        box_morph.prop(props, "height_scale")
        box_morph.prop(props, "body_weight")
        box_morph.prop(props, "muscularity")
        box_morph.prop(props, "nose_width")
        box_morph.prop(props, "lip_fullness")

        box_actions = layout.box()
        box_actions.label(text="Variantes et Export")
        box_actions.operator("mboa.create_variant", icon="DUPLICATE")
        box_actions.prop(props, "export_format")
        box_actions.operator("mboa.export_avatar", icon="EXPORT")

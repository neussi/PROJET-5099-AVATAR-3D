"""Proprietes et curseurs de l'interface Blender pour Mboa Avatar 3D."""

import bpy  # type: ignore


class MboaAvatarProperties(bpy.types.PropertyGroup):
    description_text: bpy.props.StringProperty(
        name="Description",
        description="Decrivez le physique du personnage en francais",
        default="Femme de 28 ans, carnation ambree, cheveux courts en afro naturel, morphologie athletique",
    )
    avatar_name: bpy.props.StringProperty(
        name="Nom",
        default="Avatar_Mboa_01",
    )
    age: bpy.props.IntProperty(name="Age apparent", default=28, min=10, max=90)
    melanin: bpy.props.FloatProperty(name="Carnation (melanine)", default=0.65, min=0.0, max=1.0)
    undertone: bpy.props.FloatProperty(name="Sous-ton", default=0.15, min=-1.0, max=1.0)
    body_weight: bpy.props.FloatProperty(name="Corpulence", default=0.35, min=0.0, max=1.0)
    muscularity: bpy.props.FloatProperty(name="Musculature", default=0.35, min=0.0, max=1.0)
    height_scale: bpy.props.FloatProperty(name="Taille", default=1.0, min=0.80, max=1.20)
    nose_width: bpy.props.FloatProperty(name="Largeur du nez", default=0.55, min=0.0, max=1.0)
    lip_fullness: bpy.props.FloatProperty(name="Volume des levres", default=0.60, min=0.0, max=1.0)
    export_format: bpy.props.EnumProperty(
        name="Format",
        items=[
            ("gltf", "glTF (.glb)", "Format glTF binaire standard"),
            ("fbx", "FBX (.fbx)", "Format FBX compatible Mixamo et Blender"),
            ("obj", "OBJ (.obj)", "Maillage statique Wavefront OBJ"),
        ],
        default="gltf",
    )

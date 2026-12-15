"""Add-on Blender 4.x : Mboa Avatar 3D Generator."""

bl_info = {
    "name": "Mboa Avatar 3D Generator",
    "author": "Groupe 1 - ENSPY (UE ANI IA 5099)",
    "version": (0, 2, 0),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > Mboa Avatar",
    "description": "Generation parametrique et textuelle d'avatars 3D pour Studio Mboa Motion",
    "category": "Object",
}

import bpy  # type: ignore

from blender_addon.operators import (
    MBOA_OT_AnalyzeText,
    MBOA_OT_CreateVariant,
    MBOA_OT_ExportAvatar,
    MBOA_OT_GenerateAvatar,
    MBOA_OT_GenerateFromText,
    MBOA_OT_LoadPreset,
    MBOA_OT_SavePreset,
)
from blender_addon.panels import MBOA_PT_MainPanel
from blender_addon.properties import MboaAvatarProperties

CLASSES = (
    MboaAvatarProperties,
    MBOA_OT_AnalyzeText,
    MBOA_OT_GenerateAvatar,
    MBOA_OT_GenerateFromText,
    MBOA_OT_LoadPreset,
    MBOA_OT_SavePreset,
    MBOA_OT_CreateVariant,
    MBOA_OT_ExportAvatar,
    MBOA_PT_MainPanel,
)


def register() -> None:
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mboa_avatar = bpy.props.PointerProperty(type=MboaAvatarProperties)


def unregister() -> None:
    del bpy.types.Scene.mboa_avatar
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)

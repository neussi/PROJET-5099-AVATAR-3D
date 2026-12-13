"""Outils de rigging standard Mixamo et transfert de poids sur les vetements."""

from __future__ import annotations

from typing import Any

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None

REQUIRED_MIXAMO_BONES = (
    "mixamorig:Hips",
    "mixamorig:Spine",
    "mixamorig:Spine1",
    "mixamorig:Spine2",
    "mixamorig:Neck",
    "mixamorig:Head",
)


def validate_mixamo_armature(armature_obj: Any) -> list[str]:
    """Retourne la liste des os Mixamo obligatoires manquants."""
    if armature_obj is None or not getattr(armature_obj, "data", None):
        return list(REQUIRED_MIXAMO_BONES)
    bones = armature_obj.data.bones
    return [bone for bone in REQUIRED_MIXAMO_BONES if bone not in bones]


def transfer_weights_to_outfit(source_body: Any, target_outfit: Any, armature_obj: Any) -> None:
    """Transfere les groupes de sommets du corps vers un vetement modulaire."""
    if bpy is None:
        raise RuntimeError("Execution requise dans Blender 4.x.")

    modifier = target_outfit.modifiers.new(name="Mboa_WeightTransfer", type="DATA_TRANSFER")
    modifier.object = source_body
    modifier.use_vert_data = True
    modifier.data_types_verts = {"VGROUP_WEIGHTS"}
    modifier.vert_mapping = "POLYINTERP_NEAREST"

    bpy.context.view_layer.objects.active = target_outfit
    bpy.ops.object.datalayout_transfer(modifier=modifier.name)
    bpy.ops.object.modifier_apply(modifier=modifier.name)

    arm_mod = target_outfit.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object = armature_obj

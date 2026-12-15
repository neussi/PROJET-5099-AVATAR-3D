"""Proprietes et curseurs de l'interface Blender pour Mboa Avatar 3D."""

import json
from pathlib import Path

import bpy  # type: ignore

from core.generator import apply_morphology, apply_skin_shader
from core.outfits import LIBELLES_MBOA, couleurs_defaut
from core.presets_manager import config_from_ui, list_all_presets
from core.schema import GenderPresentation, OutfitStyleId


def user_presets_dir() -> Path:
    """Dossier des presets perso, dans la configuration Blender de l'utilisateur.

    Hors du dossier de l'add-on : une mise a jour ou une desinstallation ne les efface pas.
    """
    return Path(bpy.utils.user_resource("CONFIG", path="mboa_avatar_3d/presets", create=True))


def _preset_items(self, context):
    items = [(p.stem, p.stem.replace("_", " ").title(), "") for p in list_all_presets(user_presets_dir())]
    return items or [("personnage_a", "Personnage A", "")]


def _realtime_preview_update(self, context):
    """Met a jour en temps reel la carnation et la morphologie dans le viewport Blender."""
    body_obj = bpy.data.objects.get("Mboa_Base_Body")
    if body_obj is None:
        return
    # Pas de try/except : en cas d'erreur, Blender l'affiche dans la console sans bloquer l'interface.
    cfg = config_from_ui(self)
    apply_skin_shader(body_obj, cfg)
    apply_morphology(body_obj, cfg)


def _mettre_a_jour_teintes(self, context):
    cfg = json.loads(self.config_json) if self.config_json else {}
    genre = GenderPresentation(cfg.get("gender_presentation", "neutral"))
    principale, secondaire = couleurs_defaut(OutfitStyleId(self.outfit_style), genre)
    self.outfit_primary_color = principale
    self.outfit_secondary_color = secondaire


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
    analysis_summary: bpy.props.StringProperty(
        name="Resume analyse",
        default="Cliquez sur Analyser pour extraire les parametres",
    )
    config_json: bpy.props.StringProperty(
        name="Configuration complete",
        description="Derniere configuration chargee (JSON), pour ne perdre aucun champ a la sauvegarde",
        default="",
        options={"HIDDEN"},
    )
    preset_choice: bpy.props.EnumProperty(
        name="Preset",
        description="Selectionner un preset de diversite",
        items=_preset_items,
    )
    age: bpy.props.IntProperty(name="Age apparent", default=28, min=0, max=95, update=_realtime_preview_update)
    melanin: bpy.props.FloatProperty(name="Carnation (melanine)", default=0.65, min=0.0, max=1.0, update=_realtime_preview_update)
    undertone: bpy.props.FloatProperty(name="Sous-ton", default=0.15, min=-1.0, max=1.0, update=_realtime_preview_update)
    body_weight: bpy.props.FloatProperty(name="Corpulence", default=0.35, min=0.0, max=1.0, update=_realtime_preview_update)
    muscularity: bpy.props.FloatProperty(name="Musculature", default=0.35, min=0.0, max=1.0, update=_realtime_preview_update)
    height_scale: bpy.props.FloatProperty(name="Taille", default=1.0, min=0.80, max=1.20, update=_realtime_preview_update)
    face_roundness: bpy.props.FloatProperty(name="Rondeur visage", default=0.50, min=0.0, max=1.0, update=_realtime_preview_update)
    nose_width: bpy.props.FloatProperty(name="Largeur du nez", default=0.55, min=0.0, max=1.0, update=_realtime_preview_update)
    lip_fullness: bpy.props.FloatProperty(name="Volume des levres", default=0.60, min=0.0, max=1.0, update=_realtime_preview_update)
    hair_style: bpy.props.EnumProperty(
        name="Coiffure",
        items=[
            ("shaved", "Crane rase", ""),
            ("afro_short", "Afro court", ""),
            ("afro_long", "Afro long", ""),
            ("braids_short", "Tresses courtes", ""),
            ("braids_long", "Tresses longues", ""),
            ("locks_short", "Locks courtes", ""),
            ("locks_long", "Locks longues", ""),
            ("short_fade", "Degrade court", ""),
        ],
        default="afro_short",
    )
    outfit_style: bpy.props.EnumProperty(
        name="Tenue",
        items=[
            ("contemporary_casual", "Contemporaine casual", ""),
            ("contemporary_urban", "Urbaine contemporaine", ""),
            ("contemporary_sport", "Tenue sport", ""),
            *((style.value, libelle, "") for style, libelle in LIBELLES_MBOA.items()),
        ],
        default="contemporary_casual",
        update=_mettre_a_jour_teintes,
    )
    outfit_primary_color: bpy.props.StringProperty(name="Teinte principale", default="#2B4C7E")
    outfit_secondary_color: bpy.props.StringProperty(name="Teinte secondaire", default="#D9A441")
    export_format: bpy.props.EnumProperty(
        name="Format",
        items=[
            ("gltf", "glTF (.glb)", "Format glTF binaire standard"),
            ("fbx", "FBX (.fbx)", "Format FBX compatible Mixamo et Blender"),
            ("obj", "OBJ (.obj)", "Maillage statique Wavefront OBJ"),
        ],
        default="gltf",
    )

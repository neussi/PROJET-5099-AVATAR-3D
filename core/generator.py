"""Moteur de generation 3D dans Blender a partir d'une configuration AvatarConfig."""

from __future__ import annotations

import importlib
import re
import sys
from collections.abc import Callable, Container, Iterable
from pathlib import Path
from typing import Any

from core.exporter import is_avatar_name
from core.outfit_colors import appliquer_teintes
from core.outfits import OUTFITS_DIR, TENUES_MBOA, couleurs_defaut
from core.rigging import transfer_weights_to_outfit
from core.schema import AvatarConfig, FacialTraitsConfig, HairStyleId, OutfitStyleId
from core.skin import ensure_skin_nodes

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None

HAIR_OBJECT_MAP = {
    HairStyleId.SHAVED: None,
    HairStyleId.AFRO_SHORT: "Hair_Afro_Short",
    HairStyleId.AFRO_LONG: "Hair_Afro_Long",
    HairStyleId.BRAIDS_SHORT: "Hair_Braids_Short",
    HairStyleId.BRAIDS_LONG: "Hair_Braids_Long",
    HairStyleId.LOCKS_SHORT: "Hair_Locks_Short",
    HairStyleId.LOCKS_LONG: "Hair_Locks_Long",
    HairStyleId.SHORT_FADE: "Hair_Short_Fade",
}

OUTFIT_OBJECT_MAP = {
    OutfitStyleId.CONTEMPORARY_CASUAL: "Outfit_Contemporary_Casual",
    OutfitStyleId.CONTEMPORARY_URBAN: "Outfit_Contemporary_Urban",
    OutfitStyleId.CONTEMPORARY_SPORT: "Outfit_Contemporary_Sport",
    OutfitStyleId.TRADITIONAL_BOUBOU: "Outfit_Traditional_Boubou",
    OutfitStyleId.TRADITIONAL_PAGNE: "Outfit_Traditional_Pagne",
    OutfitStyleId.TRADITIONAL_SANDJA: "Outfit_Traditional_Pagne",
    OutfitStyleId.TRADITIONAL_TOGHU: "Outfit_Traditional_Boubou",
    OutfitStyleId.TRADITIONAL_OBOM_CEREMONIE: "Outfit_Traditional_Boubou",
    OutfitStyleId.TRADITIONAL_NDOP_MODERNE: "Outfit_Traditional_Boubou",
    OutfitStyleId.TRADITIONAL_PAGNE_MAYAFI: "Outfit_Traditional_Pagne",
    OutfitStyleId.CONTEMPORARY_WAX: "Outfit_Contemporary_Casual",
    OutfitStyleId.TRADITIONAL_BAMOUN: "Outfit_Traditional_Boubou",
}


def _require_blender() -> Any:
    if bpy is None:
        raise RuntimeError(
            "Ce module doit etre execute depuis l'environnement Python interne de Blender 4.x."
        )
    return bpy


def apply_morphology(body_obj: Any, config: AvatarConfig) -> None:
    """Applique les shape keys morphologiques et faciaux au maillage de base."""
    if not body_obj or not getattr(body_obj, "data", None):
        return
    shape_keys = getattr(body_obj.data, "shape_keys", None)
    if not shape_keys:
        return

    age_elder = max(0.0, min(1.0, (config.age - 45) / 35.0))
    mapping = {
        "body_weight": config.morphology.body_weight,
        "muscularity": config.morphology.muscularity,
        "shoulder_width": config.morphology.shoulder_width,
        "hip_width": config.morphology.hip_width,
        "face_roundness": config.facial_traits.face_roundness,
        "jaw_width": config.facial_traits.jaw_width,
        "cheekbone_height": config.facial_traits.cheekbone_height,
        "nose_width": config.facial_traits.nose_width,
        "nose_bridge": config.facial_traits.nose_bridge,
        "lip_fullness": config.facial_traits.lip_fullness,
        "eye_size": config.facial_traits.eye_size,
        "age_elder": age_elder,
    }
    for key_name, value in mapping.items():
        if key_name in shape_keys.key_blocks:
            shape_keys.key_blocks[key_name].value = float(value)

    # Corps MPFB : ses shape keys de visage portent le nom des fichiers de targets.
    face_weights = facial_target_weights(config.facial_traits)
    for target in _all_face_targets():
        key_name = target.split("/")[-1]
        if key_name in shape_keys.key_blocks:
            shape_keys.key_blocks[key_name].value = face_weights.get(target, 0.0)

    armature_obj = bpy.data.objects.get("Mboa_Armature_Mixamo") if bpy else None
    _apply_height_scale(body_obj, armature_obj, config.morphology.height_scale)


def _apply_height_scale(body_obj: Any, armature_obj: Any, scale: float) -> None:
    """Applique la taille : echelle de l'armature (le corps, son enfant, suit) ou du corps seul."""
    if armature_obj is not None:
        armature_obj.scale = (scale, scale, scale)
        body_obj.scale = (1.0, 1.0, 1.0)
    else:
        body_obj.scale = (scale, scale, scale)


def apply_skin_shader(body_obj: Any, config: AvatarConfig) -> None:
    """Met a jour les parametres continus du shader de carnation."""
    if not body_obj or not getattr(body_obj, "active_material", None):
        return
    mat = body_obj.active_material
    if not mat.use_nodes or not mat.node_tree:
        return

    ensure_skin_nodes(mat)
    nodes = mat.node_tree.nodes
    nodes["Mboa_Melanin"].outputs["Value"].default_value = config.skin.melanin
    nodes["Mboa_Undertone"].outputs["Value"].default_value = config.skin.undertone
    for node in nodes:
        if node.type == "BSDF_PRINCIPLED":
            node.inputs["Roughness"].default_value = config.skin.roughness


def _hex_to_rgba(hex_str: str) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    if len(h) != 6:
        return (0.15, 0.30, 0.50, 1.0)
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)


def _apply_outfit_color(outfit_obj: Any, config: AvatarConfig) -> None:
    if not outfit_obj or not getattr(outfit_obj, "active_material", None):
        return
    mat = outfit_obj.active_material
    if not mat.use_nodes or not mat.node_tree:
        return
    if config.outfit.primary_color_hex != "#2B4C7E":
        rgba = _hex_to_rgba(config.outfit.primary_color_hex)
        nt = mat.node_tree
        for node in list(nt.nodes):
            if node.type == "BSDF_PRINCIPLED" and "Base Color" in node.inputs:
                inp = node.inputs["Base Color"]
                if inp.is_linked:
                    src_socket = inp.links[0].from_socket
                    nt.links.remove(inp.links[0])
                    mix = nt.nodes.new("ShaderNodeMix")
                    mix.data_type = "RGBA"
                    mix.blend_type = "COLOR"
                    mix.inputs["Factor"].default_value = 0.85
                    mix.inputs["B"].default_value = rgba
                    nt.links.new(src_socket, mix.inputs["A"])
                    nt.links.new(mix.outputs["Result"], inp)
                else:
                    inp.default_value = rgba
            elif node.type == "VALTORGB" and len(node.color_ramp.elements) > 0:
                node.color_ramp.elements[0].color = rgba


def _toggle_modular_assets(
    blender: Any,
    asset_map: dict,
    selected_key: object,
    body_obj: Any,
    armature_obj: Any,
    config: AvatarConfig | None = None,
) -> None:
    """Affiche uniquement l'asset modulaire choisi et transfere les poids si besoin."""
    target_name = asset_map.get(selected_key)
    for obj_name in dict.fromkeys(asset_map.values()):
        if obj_name is None:
            continue
        obj = blender.data.objects.get(obj_name)
        if obj is None:
            continue
        is_selected = obj_name == target_name
        obj.hide_viewport = not is_selected
        obj.hide_render = not is_selected
        mask_mod = body_obj.modifiers.get(f"Mask_{obj_name}") if body_obj else None
        if mask_mod is not None:
            mask_mod.show_viewport = is_selected
            mask_mod.show_render = is_selected
        if is_selected and armature_obj is not None and "Armature" not in obj.modifiers:
            transfer_weights_to_outfit(body_obj, obj, armature_obj)
        if is_selected and obj_name.startswith("Outfit_"):
            _apply_outfit_color(obj, config)


def _mpfb_age_value(age: int) -> float:
    """Convertit un age humain (0-95 ans) en parametre macro MakeHuman (0.0-1.0)."""
    if age <= 1:
        return 0.0
    if age <= 5:
        return 0.02 + (age - 1) * 0.025
    if age <= 12:
        return 0.12 + (age - 5) * 0.015
    if age <= 18:
        return 0.225 + (age - 12) * 0.024
    if age <= 45:
        return 0.37 + (age - 18) * 0.008
    return min(1.0, 0.586 + ((age - 45) / 45.0) * 0.414)


# Macro "height" neutre de MPFB : 1,61 m (femme) / 1,73 m (homme), mesure sous Blender 4.2.
MPFB_NEUTRAL_HEIGHT = 0.5


def _build_macro_details(config: AvatarConfig) -> dict[str, Any]:
    """Construit le dictionnaire macrodetail MPFB2 a partir d'AvatarConfig."""
    if config.gender_presentation.value == "feminine":
        gender_val = 0.05
    elif config.gender_presentation.value == "masculine":
        gender_val = 0.95
    else:
        gender_val = 0.50

    desc = (config.description or "").lower()
    if any(k in desc for k in ("caucasien", "europeen", "pale")):
        race = {"african": 0.10, "caucasian": 0.80, "asian": 0.10}
    elif "asiatique" in desc:
        race = {"african": 0.10, "caucasian": 0.15, "asian": 0.75}
    elif config.skin.melanin < 0.45:
        race = {"african": 0.78, "caucasian": 0.15, "asian": 0.07}
    else:
        race = {"african": 0.85, "caucasian": 0.10, "asian": 0.05}

    # La taille (height_scale) n'est pas transmise a MPFB : elle est appliquee ensuite par
    # l'echelle de l'armature, comme en mode de secours et dans l'apercu temps reel.
    height_norm = MPFB_NEUTRAL_HEIGHT
    if config.age <= 2:
        height_norm = 0.10
        firmness = 0.70
    elif config.age <= 5:
        height_norm = 0.22
        firmness = 0.68
    elif config.age >= 70:
        firmness = 0.06
    elif config.age >= 50:
        firmness = 0.18
    else:
        firmness = 0.60 if config.age < 35 else 0.42

    return {
        "gender": gender_val,
        "age": _mpfb_age_value(config.age),
        "muscle": config.morphology.muscularity,
        "weight": config.morphology.body_weight,
        "proportions": 0.50,
        "height": height_norm,
        "cupsize": 0.50,
        "firmness": firmness,
        "race": race,
    }


def _select_mpfb_assets(config: AvatarConfig) -> tuple[str | None, list[tuple[str, str, str]]]:
    """Choisit dynamiquement les assets MPFB2 (coiffure, tenues, chaussures, accessoires)."""
    is_fem = config.gender_presentation.value == "feminine"
    desc = (config.description or "").lower()

    hair_map = {
        HairStyleId.SHAVED: None,
        HairStyleId.AFRO_SHORT: "hair/afro01/afro01.mhclo",
        HairStyleId.AFRO_LONG: "hair/afro01/afro01.mhclo",
        HairStyleId.BRAIDS_SHORT: "hair/braid01/braid01.mhclo",
        HairStyleId.BRAIDS_LONG: "hair/braid01/braid01.mhclo",
        HairStyleId.LOCKS_SHORT: "hair/braid01/braid01.mhclo",
        HairStyleId.LOCKS_LONG: "hair/braid01/braid01.mhclo",
        HairStyleId.SHORT_FADE: "hair/short03/short03.mhclo",
    }
    hair_rel = hair_map.get(config.hair.style, None)

    clothes: list[tuple[str, str, str]] = []
    style = config.outfit.style
    if style in TENUES_MBOA:
        tenue = TENUES_MBOA[style][is_fem]
        clothes.extend((f"Outfit_{nom}", f"clothes/{nom}/{nom}.mhclo", "Clothes")
                       for nom in tenue.pieces)
        paire = tenue.chaussures
        clothes.append(("Mboa_Sneakers", f"clothes/{paire}/{paire}.mhclo", "Clothes"))
    elif style == OutfitStyleId.CONTEMPORARY_URBAN:
        if is_fem:
            clothes.append(("Outfit_Contemporary_Urban", "clothes/female_elegantsuit01/female_elegantsuit01.mhclo", "Clothes"))
            clothes.append(("Mboa_Sneakers", "clothes/toigo_ankle_boots_female/toigo_ankle_boots_female.mhclo", "Clothes"))
        else:
            clothes.append(("Outfit_Contemporary_Urban", "clothes/male_elegantsuit01/male_elegantsuit01.mhclo", "Clothes"))
            clothes.append(("Mboa_Sneakers", "clothes/shoes03/shoes03.mhclo", "Clothes"))
    elif style == OutfitStyleId.CONTEMPORARY_SPORT:
        if is_fem:
            clothes.append(("Outfit_Contemporary_Sport", "clothes/female_sportsuit01/female_sportsuit01.mhclo", "Clothes"))
        else:
            clothes.append(("Outfit_Contemporary_Sport", "clothes/male_casualsuit01/male_casualsuit01.mhclo", "Clothes"))
        clothes.append(("Mboa_Sneakers", "clothes/shoes02/shoes02.mhclo", "Clothes"))
    else:
        if is_fem:
            clothes.append(("Outfit_Contemporary_Casual", "clothes/female_casualsuit02/female_casualsuit02.mhclo", "Clothes"))
        elif "polo" in desc:
            clothes.append(("Outfit_Contemporary_Casual", "clothes/namuhekam_male_polo_shirt/namuhekam_male_polo_shirt.mhclo", "Clothes"))
            clothes.append(("Outfit_Pants", "clothes/cortu_cargo_pants/cortu_cargo_pants.mhclo", "Clothes"))
        else:
            clothes.append(("Outfit_Contemporary_Casual", "clothes/male_casualsuit02/male_casualsuit02.mhclo", "Clothes"))
        clothes.append(("Mboa_Sneakers", "clothes/shoes02/shoes02.mhclo", "Clothes"))

    if style not in TENUES_MBOA and "chapeau" in config.outfit.accessories:
        clothes.append(("Acc_Hat", "clothes/fedora01/fedora01.mhclo", "Clothes"))

    return hair_rel, clothes


Piece = tuple[str, str, str]  # (nom de l'objet, chemin relatif du .mhclo, type d'asset MPFB)


def base_pack_outfit(config: AvatarConfig) -> list[Piece]:
    """Tenue de repli tiree du pack d'assets de base MakeHuman (installe avec MPFB).

    Les tenues traditionnelles viennent de packs communautaires separes : sans eux, l'avatar
    serait genere nu. Ce survetement et ces chaussures font partie du pack de base.
    """
    suit = "female_casualsuit02" if config.gender_presentation.value == "feminine" else "male_casualsuit02"
    return [
        ("Outfit_Contemporary_Casual", f"clothes/{suit}/{suit}.mhclo", "Clothes"),
        ("Mboa_Sneakers", "clothes/shoes02/shoes02.mhclo", "Clothes"),
    ]


def resolve_outfit(
    preferred: list[Piece], fallback: list[Piece], exists: Callable[[str], bool]
) -> tuple[list[Piece], list[str]]:
    """Choisit les pieces a charger et renvoie aussi les assets manquants de la tenue voulue.

    Si une seule piece de la tenue manque, toute la tenue est remplacee par `fallback` : une tenue
    a moitie chargee (des chaussures sans robe) serait pire. Les accessoires (objets "Acc_") sont
    a part : un accessoire absent est simplement ignore au chargement.
    """
    garments = [piece for piece in preferred if not piece[0].startswith("Acc_")]
    accessories = [piece for piece in preferred if piece[0].startswith("Acc_")]
    missing = [rel for _, rel, _ in garments if not exists(rel)]
    return (fallback if missing else garments) + accessories, missing


# MPFB est une extension Blender : son module s'appelle bl_ext.<depot>.mpfb, ou le depot
# depend de l'installation (blender_org via "Get Extensions", user_default via un zip...).
MPFB_MODULE_PATTERN = re.compile(r"^bl_ext\.[^.]+\.mpfb$")


def find_mpfb_module(addon_names: Iterable[str], loaded_modules: Container[str]) -> str | None:
    """Retourne le module de MPFB actif, quel que soit son depot.

    Les preferences de Blender peuvent garder le nom d'un add-on desinstalle : on ne retient
    que le module reellement charge (present dans `loaded_modules`, en pratique sys.modules).
    """
    for name in addon_names:
        if MPFB_MODULE_PATTERN.match(name) and name in loaded_modules:
            return name
    return None


def load_mpfb_services(blender: Any) -> tuple[Any, Any, Any] | None:
    """Charge HumanService, LocationService et TargetService de MPFB, ou None si absent."""
    module = find_mpfb_module(blender.context.preferences.addons.keys(), sys.modules)
    if module is None:
        return None
    human_service = importlib.import_module(f"{module}.services.humanservice").HumanService
    location_service = importlib.import_module(f"{module}.services.locationservice").LocationService
    target_service = importlib.import_module(f"{module}.services.targetservice").TargetService
    return human_service, location_service, target_service


# MPFB seul ne fournit que le corps : les yeux, les sourcils, les cheveux et la tenue de repli
# viennent du pack "makehuman_system_assets". Sans lui, l'avatar serait genere nu et sans yeux.
MPFB_BASE_ASSETS = (
    "eyes/high-poly/high-poly.mhclo",
    "clothes/male_casualsuit02/male_casualsuit02.mhclo",
)

MPFB_MISSING_MESSAGE = (
    "MPFB 2 n'est pas active. Installez-le via Edition > Preferences > Get Extensions "
    "(chercher 'MPFB'), activez-le, puis relancez la generation."
)

ASSET_PACK_MISSING_MESSAGE = (
    "Pack d'assets MPFB manquant. Telechargez makehuman_system_assets.zip "
    "(static.makehumancommunity.org/assets/assetpacks.html), puis chargez-le via l'onglet "
    "MPFB > Apply assets > Library Settings > Load pack from zip file."
)


def mpfb_prerequisites_problem(mpfb_active: bool, asset_exists: Callable[[str], bool]) -> str | None:
    """Retourne None si la generation peut se lancer, sinon le message a montrer a l'artiste."""
    if not mpfb_active:
        return MPFB_MISSING_MESSAGE
    if not all(asset_exists(rel) for rel in MPFB_BASE_ASSETS):
        return ASSET_PACK_MISSING_MESSAGE
    return None


def check_mpfb_prerequisites(blender: Any) -> str | None:
    """Version Blender de mpfb_prerequisites_problem : interroge MPFB reellement installe."""
    services = load_mpfb_services(blender)
    if services is None:
        return mpfb_prerequisites_problem(False, lambda rel: False)
    location_service = services[1]
    roots = [root for root in (location_service.get_user_data(), location_service.get_mpfb_data()) if root]

    def exists(rel: str) -> bool:
        return any(Path(root, rel).exists() for root in roots)

    return mpfb_prerequisites_problem(True, exists)


# Curseur du visage -> morph targets MPFB (dossier data/targets), sous la forme
# (targets si curseur < 0.5, targets si curseur > 0.5). 0.5 = visage neutre.
FACE_TARGETS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    # head-fat plutot que head-oval/head-round : verifie au rendu, oval/round changent a peine la forme.
    "face_roundness": (("head/head-fat-decr",), ("head/head-fat-incr",)),
    "jaw_width": (("chin/chin-width-decr",), ("chin/chin-width-incr",)),
    "cheekbone_height": (
        ("cheek/l-cheek-trans-down", "cheek/r-cheek-trans-down"),
        ("cheek/l-cheek-trans-up", "cheek/r-cheek-trans-up"),
    ),
    "nose_width": (("nose/nose-scale-horiz-decr",), ("nose/nose-scale-horiz-incr",)),
    "nose_bridge": (("nose/nose-hump-decr",), ("nose/nose-hump-incr",)),
    "lip_fullness": (
        ("mouth/mouth-upperlip-volume-decr", "mouth/mouth-lowerlip-volume-decr"),
        ("mouth/mouth-upperlip-volume-incr", "mouth/mouth-lowerlip-volume-incr"),
    ),
    "eye_size": (
        ("eyes/l-eye-scale-decr", "eyes/r-eye-scale-decr"),
        ("eyes/l-eye-scale-incr", "eyes/r-eye-scale-incr"),
    ),
}


def _all_face_targets() -> list[str]:
    """Tous les targets du visage, cotes "decr" et "incr" confondus."""
    return [target for sides in FACE_TARGETS.values() for side in sides for target in side]


def facial_target_weights(facial: FacialTraitsConfig) -> dict[str, float]:
    """Convertit les curseurs du visage (0..1) en poids de morph targets MPFB.

    Sous 0.5 on applique les targets "decr", au-dessus les targets "incr" ; le poids va
    de 0 (curseur a 0.5) a 1 (curseur a 0 ou a 1). Les targets de poids nul sont omis.
    """
    weights: dict[str, float] = {}
    for slider, (decr_targets, incr_targets) in FACE_TARGETS.items():
        value = getattr(facial, slider)
        weight = round(abs(value - 0.5) * 2, 4)
        if weight == 0:
            continue
        for target in decr_targets if value < 0.5 else incr_targets:
            weights[target] = weight
    return weights


def sum_shape_offsets(basis: list[float], shapes: list[list[float]]) -> list[float]:
    """Additionne les deformations de plusieurs shape keys (coordonnees x, y, z a plat).

    Sert a fusionner deux targets symetriques (cote gauche + cote droit) en une seule
    shape key : resultat = base + somme des (forme - base).
    """
    result = list(basis)
    for shape in shapes:
        for i, (coord, base) in enumerate(zip(shape, basis)):
            result[i] += coord - base
    return result


# Actions creees par _add_4d_animations, avec le suffixe ".001", ".002"... que Blender ajoute
# quand le nom est deja pris.
AVATAR_ACTION_PATTERN = re.compile(r"^(Respiration_Studio|Marche_4D)(\.\d{3})?$")


def remove_avatar_objects(blender: Any) -> int:
    """Supprime les objets et les animations de l'avatar precedent, sans toucher au reste."""
    old_objects = [obj for obj in blender.data.objects if is_avatar_name(obj.name)]
    for obj in old_objects:
        blender.data.objects.remove(obj, do_unlink=True)
    # Sans cela, les animations des avatars precedents restaient dans le fichier et partaient
    # dans les exports GLB.
    for action in [a for a in blender.data.actions if AVATAR_ACTION_PATTERN.match(a.name)]:
        blender.data.actions.remove(action)
    return len(old_objects)


def _build_dynamic_mpfb_avatar(
    blender: Any, config: AvatarConfig, HumanService: Any, LocationService: Any, TargetService: Any
) -> Any:
    """Genere dynamiquement un humain 3D complet via MPFB2 (age, genre, morphologie, habits)."""
    import os

    # Ne pas reinitialiser Blender (read_factory_settings) : cela effacerait la scene de
    # l'artiste et desactiverait les add-ons, dont Mboa et MPFB. On retire l'ancien avatar.
    remove_avatar_objects(blender)

    macro = _build_macro_details(config)
    basemesh = HumanService.create_human(
        mask_helpers=True,
        detailed_helpers=True,
        extra_vertex_groups=True,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=macro,
    )
    basemesh.name = "Mboa_Base_Body"

    # Traits du visage : avant le rig et les vetements, pour qu'ils s'ajustent au visage deforme.
    # Tous les targets sont charges (poids 0 si inutiles) pour que l'apercu temps reel les regle.
    targets_dir = LocationService.get_mpfb_data("targets")
    face_weights = facial_target_weights(config.facial_traits)
    for target in _all_face_targets():
        full_path = os.path.join(targets_dir, f"{target}.target.gz")
        TargetService.load_target(basemesh, full_path, weight=face_weights.get(target, 0.0))

    # Materiau de carnation PBR compatible glTF + Eevee/Cycles
    skin_mat = blender.data.materials.new(name="Mboa_Skin_Shader")
    skin_mat.use_nodes = True
    basemesh.data.materials.clear()
    basemesh.data.materials.append(skin_mat)
    apply_skin_shader(basemesh, config)

    armature = HumanService.add_builtin_rig(basemesh, "mixamo", import_weights=True)
    if armature is not None:
        armature.name = "Mboa_Armature_Mixamo"

    data_roots = [
        OUTFITS_DIR,
        LocationService.get_user_data(),
        LocationService.get_mpfb_data(),
    ]

    def _resolve_asset_path(rel_path: str) -> str | None:
        for root in data_roots:
            if not root:
                continue
            cand = os.path.join(root, rel_path)
            if os.path.exists(cand):
                return cand
        return None

    def _load_asset(obj_name: str, rel_path: str, asset_type: str, is_outfit: bool = False, is_hair: bool = False) -> Any:
        full_path = _resolve_asset_path(rel_path)
        if not full_path:
            print(f"[WARN] Asset introuvable: {rel_path}", flush=True)
            return None
        obj = HumanService.add_mhclo_asset(
            full_path,
            basemesh,
            asset_type=asset_type,
            material_type="MAKESKIN",
            set_up_rigging=True,
            interpolate_weights=True,
            subdiv_levels=0,
        )
        if obj is not None:
            obj.name = obj_name
            if obj_name.startswith("Outfit_mboa_"):
                dossier = Path(full_path)
                appliquer_teintes(
                    obj, dossier.with_name(f"{dossier.stem}_masque.png"),
                    (config.outfit.primary_color_hex, config.outfit.secondary_color_hex),
                    couleurs_defaut(config.outfit.style, config.gender_presentation),
                )
            elif is_outfit:
                _apply_outfit_color(obj, config)
            if is_hair and obj.active_material and obj.active_material.use_nodes:
                hair_rgba = _hex_to_rgba(config.hair.color_hex)
                for node in obj.active_material.node_tree.nodes:
                    if node.type == "BSDF_PRINCIPLED" and "Base Color" in node.inputs:
                        node.inputs["Base Color"].default_value = hair_rgba
            for mod in list(basemesh.modifiers):
                if mod.type == "MASK" and not mod.name.startswith("Hide") and not mod.name.startswith("Mask_"):
                    mod.name = f"Mask_{obj_name}"
        return obj

    _load_asset("Mboa_Eyes", "eyes/high-poly/high-poly.mhclo", "Eyes")
    _load_asset("Mboa_Eyebrows", "eyebrows/eyebrow001/eyebrow001.mhclo", "Eyebrows")

    hair_rel, preferred = _select_mpfb_assets(config)
    clothes, missing = resolve_outfit(
        preferred, base_pack_outfit(config), exists=lambda rel: _resolve_asset_path(rel) is not None
    )
    if missing:
        print(
            f"[WARN] Tenue '{config.outfit.style.value}' indisponible, assets manquants : "
            f"{', '.join(missing)}. Tenue de base utilisee a la place (installez le pack "
            "d'assets MakeHuman qui les contient).",
            flush=True,
        )
    if any(nom == "Outfit_mboa_voile_mayafi" for nom, _, _ in clothes):
        print("[INFO] Coiffure masquée sous le voile mayafi.", flush=True)
        hair_rel = None
    if hair_rel:
        _load_asset("Hair_Active", hair_rel, "Hair", is_hair=True)
    for obj_name, rel_path, asset_type in clothes:
        _load_asset(obj_name, rel_path, asset_type, is_outfit=obj_name.startswith("Outfit_"))

    if armature is not None:
        _add_4d_animations(blender, armature)

    # Taille en dernier, une fois cheveux et vetements rattaches a l'armature.
    _apply_height_scale(basemesh, armature, config.morphology.height_scale)
    return basemesh


def _add_4d_animations(blender: Any, armature: Any) -> None:
    """Ajoute deux animations squelettiques 4D (Respiration et Marche) exportables en glTF."""
    import math

    def _bone(names: tuple[str, ...]) -> Any:
        for n in names:
            b = armature.pose.bones.get(n)
            if b is not None:
                return b
        return None

    def _set_euler(bone: Any, frame: int, xyz: tuple[float, float, float]) -> None:
        if bone is None:
            return
        bone.rotation_mode = "XYZ"
        bone.rotation_euler = xyz
        bone.keyframe_insert(data_path="rotation_euler", frame=frame)

    armature.animation_data_create()

    l_arm = _bone(("mixamorig:LeftArm", "LeftArm"))
    r_arm = _bone(("mixamorig:RightArm", "RightArm"))
    spine = _bone(("mixamorig:Spine1", "Spine1", "mixamorig:Spine", "Spine"))
    head = _bone(("mixamorig:Head", "Head"))
    l_leg = _bone(("mixamorig:LeftUpLeg", "LeftUpLeg"))
    r_leg = _bone(("mixamorig:RightUpLeg", "RightUpLeg"))
    l_knee = _bone(("mixamorig:LeftLeg", "LeftLeg"))
    r_knee = _bone(("mixamorig:RightLeg", "RightLeg"))

    # Action 1: Respiration_Studio (posture naturelle detendue + respiration 4D)
    act_idle = blender.data.actions.new(name="Respiration_Studio")
    armature.animation_data.action = act_idle
    for frame, breath in ((1, 0.0), (24, 1.0), (48, 0.0)):
        _set_euler(l_arm, frame, (0.0, 0.0, math.radians(-22 - 2 * breath)))
        _set_euler(r_arm, frame, (0.0, 0.0, math.radians(22 + 2 * breath)))
        _set_euler(spine, frame, (math.radians(2.5 * breath), 0.0, 0.0))
        _set_euler(head, frame, (math.radians(-1.5 * breath), math.radians(3.0 * (breath - 0.5)), 0.0))

    track_idle = armature.animation_data.nla_tracks.new()
    track_idle.name = "Respiration_Studio"
    track_idle.strips.new("Respiration_Studio", 1, act_idle)

    # Action 2: Marche_4D (cycle de marche fluide)
    act_walk = blender.data.actions.new(name="Marche_4D")
    armature.animation_data.action = act_walk
    for frame, phase in ((1, 0.0), (10, 1.0), (19, 0.0), (28, -1.0), (37, 0.0)):
        swing = math.radians(22 * phase)
        _set_euler(l_leg, frame, (swing, 0.0, 0.0))
        _set_euler(r_leg, frame, (-swing, 0.0, 0.0))
        _set_euler(l_knee, frame, (math.radians(max(0.0, -24 * phase)), 0.0, 0.0))
        _set_euler(r_knee, frame, (math.radians(max(0.0, 24 * phase)), 0.0, 0.0))
        _set_euler(l_arm, frame, (-swing * 0.7, 0.0, math.radians(-22)))
        _set_euler(r_arm, frame, (swing * 0.7, 0.0, math.radians(22)))
        _set_euler(spine, frame, (0.0, math.radians(4 * phase), 0.0))

    track_walk = armature.animation_data.nla_tracks.new()
    track_walk.name = "Marche_4D"
    track_walk.strips.new("Marche_4D", 1, act_walk)

    armature.animation_data.action = act_idle
    blender.context.scene.frame_start = 1
    blender.context.scene.frame_end = 48


def build_avatar(config: AvatarConfig, base_blend_path: str | Path | None = None) -> Any:
    """Construit ou met a jour l'avatar complet dans la scene Blender active."""
    blender = _require_blender()

    mpfb_services = load_mpfb_services(blender)
    if mpfb_services is not None:
        return _build_dynamic_mpfb_avatar(blender, config, *mpfb_services)

    if base_blend_path is not None:
        blend_file = Path(base_blend_path)
        if blend_file.exists():
            blender.ops.wm.open_mainfile(filepath=str(blend_file))

    body_obj = blender.data.objects.get("Mboa_Base_Body")
    if body_obj is None:
        if base_blend_path is None:
            # Cas de l'add-on : il n'embarque pas de scene de base, MPFB est donc indispensable.
            raise RuntimeError(MPFB_MISSING_MESSAGE)
        raise ValueError("Objet 'Mboa_Base_Body' introuvable dans la scene Blender.")

    armature_obj = blender.data.objects.get("Mboa_Armature_Mixamo")

    apply_morphology(body_obj, config)
    apply_skin_shader(body_obj, config)
    _toggle_modular_assets(blender, HAIR_OBJECT_MAP, config.hair.style, body_obj, armature_obj, config)
    style = config.outfit.style
    if style in TENUES_MBOA:
        print(f"[WARN] La tenue {style.value} demande MPFB. "
              "Une tenue de secours est affichée.", flush=True)
        if config.gender_presentation.value == "feminine" and style in {
            OutfitStyleId.TRADITIONAL_TOGHU, OutfitStyleId.TRADITIONAL_OBOM_CEREMONIE,
            OutfitStyleId.TRADITIONAL_NDOP_MODERNE,
        }:
            style = OutfitStyleId.TRADITIONAL_PAGNE
        elif style == OutfitStyleId.TRADITIONAL_PAGNE_MAYAFI and config.gender_presentation.value != "feminine":
            style = OutfitStyleId.TRADITIONAL_BOUBOU
    _toggle_modular_assets(blender, OUTFIT_OBJECT_MAP, style, body_obj, armature_obj, config)

    glasses = blender.data.objects.get("Acc_Glasses")
    if glasses is not None:
        show_glasses = "lunettes" in config.outfit.accessories
        glasses.hide_viewport = not show_glasses
        glasses.hide_render = not show_glasses

    return body_obj

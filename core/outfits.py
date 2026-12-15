"""Catalogue des tenues camerounaises utilisées par les interfaces et le générateur."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from core.schema import GenderPresentation, OutfitStyleId

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
OUTFITS_DIR = ASSETS_DIR / "outfits"
DEFAULT_COLORS = ("#2B4C7E", "#D9A441")


@dataclass(frozen=True)
class Tenue:
    pieces: tuple[str, ...]
    chaussures: str


GANDOURA = Tenue(("mboa_grand_boubou", "mboa_pantalon_droit"), "shoes05")
SANDJA = Tenue(("mboa_sandja_pagne", "mboa_chemise_sandja"), "shoes05")
KABA = Tenue(("mboa_kaba_ngondo",), "shoes04")

# Les deux colonnes correspondent au genre masculin ou neutre, puis au genre féminin.
TENUES_MBOA: dict[OutfitStyleId, tuple[Tenue, Tenue]] = {
    OutfitStyleId.TRADITIONAL_BOUBOU: (GANDOURA, Tenue(("mboa_grand_boubou",), "shoes04")),
    OutfitStyleId.TRADITIONAL_PAGNE: (SANDJA, KABA),
    OutfitStyleId.TRADITIONAL_SANDJA: (SANDJA, KABA),
    OutfitStyleId.TRADITIONAL_TOGHU: (
        Tenue(("mboa_toghu_tunique", "mboa_pantalon_sombre"), "shoes03"),
        Tenue(("mboa_toghu_kaba",), "shoes04"),
    ),
    OutfitStyleId.TRADITIONAL_OBOM_CEREMONIE: (
        Tenue(("mboa_obom_tunique", "mboa_pantalon_sombre"), "shoes05"),
        Tenue(("mboa_obom_robe",), "shoes04"),
    ),
    OutfitStyleId.TRADITIONAL_NDOP_MODERNE: (
        Tenue(("mboa_ndop_demi_boubou", "mboa_pantalon_sombre"), "shoes05"),
        Tenue(("mboa_ndop_robe",), "shoes04"),
    ),
    OutfitStyleId.TRADITIONAL_PAGNE_MAYAFI: (
        GANDOURA, Tenue(("mboa_pagne_nord", "mboa_haut_nord", "mboa_voile_mayafi"), "shoes04"),
    ),
    OutfitStyleId.CONTEMPORARY_WAX: (
        Tenue(("mboa_chemise_wax", "mboa_pantalon_sombre"), "shoes03"),
        Tenue(("mboa_wax_ensemble",), "shoes04"),
    ),
    OutfitStyleId.TRADITIONAL_BAMOUN: (
        Tenue(("mboa_boubou_bamoun", "mboa_pantalon_sombre"), "shoes05"),
        Tenue(("mboa_boubou_bamoun",), "shoes04"),
    ),
}

LIBELLES_MBOA = {
    OutfitStyleId.TRADITIONAL_BOUBOU: "Grand boubou (gandoura)",
    OutfitStyleId.TRADITIONAL_PAGNE: "Kaba ngondo / pagne",
    OutfitStyleId.TRADITIONAL_SANDJA: "Sandja",
    OutfitStyleId.TRADITIONAL_TOGHU: "Toghu",
    OutfitStyleId.TRADITIONAL_OBOM_CEREMONIE: "Obom (cérémonie Fang-Beti)",
    OutfitStyleId.TRADITIONAL_NDOP_MODERNE: "Ndop (imprimé moderne)",
    OutfitStyleId.TRADITIONAL_PAGNE_MAYAFI: "Pagne et mayafi (Grand-Nord)",
    OutfitStyleId.CONTEMPORARY_WAX: "Wax contemporain",
    OutfitStyleId.TRADITIONAL_BAMOUN: "Boubou bamoun (tiè-yàa)",
}


@cache
def palettes_mboa() -> dict[str, tuple[str, str]]:
    try:
        tissus = json.loads((ASSETS_DIR / "textures" / "textures.json").read_text(encoding="utf-8"))
        catalogue = json.loads((OUTFITS_DIR / "vetements.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    couleurs = {tissu["id"]: tissu["couleurs_defaut"] for tissu in tissus}
    palettes = {}
    for nom, description in catalogue.items():
        base, *ornements = description["textures"]
        palette = couleurs[base]
        secondaire = (couleurs["broderie_plastron_boubou"][0]
                      if "broderie_plastron_boubou" in ornements
                      else (palette + [DEFAULT_COLORS[1]])[1])
        palettes[nom] = (palette[0], secondaire)
    return palettes


def couleurs_defaut(style: OutfitStyleId, genre: GenderPresentation) -> tuple[str, str]:
    variantes = TENUES_MBOA.get(style)
    if variantes is None:
        return DEFAULT_COLORS
    piece = variantes[genre == GenderPresentation.FEMININE].pieces[0]
    return palettes_mboa().get(piece, DEFAULT_COLORS)

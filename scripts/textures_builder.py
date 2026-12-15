"""Génère les textures et les masques des tenues camerounaises en PNG."""

from __future__ import annotations

import argparse
import json
import random
import struct
import zlib
from collections.abc import Callable
from dataclasses import dataclass
from math import atan2, cos, floor, hypot, sin, sqrt, tau
from pathlib import Path
from time import perf_counter
from typing import Literal

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "assets/textures"
APERCU = RACINE / "docs/references_tenues/apercu_textures.png"
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"
MAX_FICHIER = 2_000_000
MAX_DOSSIER = 30_000_000

RGB = tuple[int, int, int]
Pixel = tuple[int, ...]
TypeTexture = Literal["tuile", "frise", "medaillon"]
# Chaque paire contient l'indice de l'encre et une distance signée en unités UV.
# L'intérieur a une distance positive. Les couches sont dans l'ordre de peinture.
Couches = tuple[tuple[int, float], ...]
Motif = Callable[[float, float], Couches]
Relief = Callable[[float, float], float]
PRINCIPALE, SECONDAIRE, FIXE = range(3)


def encoder_png(largeur: int, hauteur: int, canaux: int, pixels: bytes) -> bytes:
    """Encode des lignes RGB ou RGBA 8 bits et calcule le CRC de chaque bloc."""
    if largeur <= 0 or hauteur <= 0 or canaux not in (3, 4):
        raise ValueError("Dimensions ou mode PNG invalide")
    pas = largeur * canaux
    if len(pixels) != pas * hauteur:
        raise ValueError("Taille des pixels incompatible avec les dimensions")

    def bloc(nom: bytes, donnees: bytes) -> bytes:
        return struct.pack(">I", len(donnees)) + nom + donnees + struct.pack(
            ">I", zlib.crc32(nom + donnees)
        )

    entete = struct.pack(">IIBBBBB", largeur, hauteur, 8, 2 if canaux == 3 else 6, 0, 0, 0)
    lignes = b"".join(b"\x00" + pixels[i:i + pas] for i in range(0, len(pixels), pas))
    return SIGNATURE_PNG + bloc(b"IHDR", entete) + bloc(
        b"IDAT", zlib.compress(lignes, level=6)
    ) + bloc(b"IEND", b"")


def centrer(valeur: float) -> float:
    """Ramène une coordonnée dans une cellule centrée en zéro."""
    return (valeur + 0.5) % 1.0 - 0.5


def bruit_periodique(aleatoire: random.Random, colonnes: int, lignes: int) -> Relief:
    """Interpôle des valeurs sur une grille avec des voisins pris modulo sa taille."""
    valeurs = [[aleatoire.uniform(-1, 1) for _ in range(colonnes)] for _ in range(lignes)]

    def bruit(u: float, v: float) -> float:
        x, y = u * colonnes, v * lignes
        i, j = floor(x), floor(y)
        a, b = x - i, y - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        bas, haut = valeurs[j % lignes], valeurs[(j + 1) % lignes]
        gauche, droite = i % colonnes, (i + 1) % colonnes
        bas_x = bas[gauche] + a * (bas[droite] - bas[gauche])
        haut_x = haut[gauche] + a * (haut[droite] - haut[gauche])
        return bas_x + b * (haut_x - bas_x)

    return bruit


def relief_tisse(aleatoire: random.Random, frequence: int, amplitude: float) -> Relief:
    grain = bruit_periodique(aleatoire, 55, 61)

    def relief(u: float, v: float) -> float:
        chaine = cos(tau * frequence * u)
        trame = cos(tau * (frequence - 8) * v)
        return amplitude * (0.54 * chaine * trame + 0.2 * trame + 0.45 * grain(u, v))

    return relief


def relief_ecorce(aleatoire: random.Random) -> Relief:
    plis = bruit_periodique(aleatoire, 7, 5)
    fibres = bruit_periodique(aleatoire, 151, 21)
    veines = bruit_periodique(aleatoire, 41, 5)
    traces = bruit_periodique(aleatoire, 32, 38)

    def relief(u: float, v: float) -> float:
        # La courbure lente dévie les fibres sans introduire de joint à la répétition.
        pli = plis(u, v)
        x = u + 0.011 * sin(tau * v) + 0.007 * pli
        return 12 * veines(x, v) + (8 + 5 * pli) * fibres(x, v) + 12 * pli + 6 * traces(u, v)

    return relief


def relief_wax(aleatoire: random.Random) -> Relief:
    coton = relief_tisse(aleatoire, 192, 3)
    reserve = bruit_periodique(aleatoire, 91, 85)

    def relief(u: float, v: float) -> float:
        # De fines variations du dépôt de couleur suivent une trame irrégulière.
        valeur = abs(reserve(u, v) + 0.15 * sin(tau * (12 * v - 19 * u)))
        return coton(u, v) + 9 * max(0, 1 - 29 * valeur)

    return relief


def toile_unie(u: float, v: float) -> Couches:
    return ()


def bazin(u: float, v: float) -> Couches:
    x, y = abs(centrer(u * 4)), abs(centrer(v * 4))
    losange = x + y
    anneau = abs(hypot(x, y) - 0.14)
    filigrane = max(0.008 - abs(losange - 0.31), 0.012 - anneau)
    return ((1, (0.36 - losange) / 6), (2, filigrane / 4))


def plastron_boubou(u: float, v: float) -> Couches:
    x = abs(u - 0.5)
    # Le haut forme deux branches du col. Le bas dessine une poche en ogive.
    col = min(0.49 - v, v - 0.036, x - 0.014)
    axe = 0.274 - 0.527 * v
    ecart = x - axe
    branches = min(col, 0.061 - abs(ecart))
    nervures = min(branches, 0.004 - abs(centrer(ecart * 52)) / 52)
    chevrons = min(col, 0.046 - abs(ecart), 0.005 - abs(centrer(v * 26 + ecart * 20)) / 26)

    dy = v - 0.688
    contour = max(abs(dy) - 0.168, x + 0.78 * max(0, dy) - 0.171)
    cadre = 0.019 - abs(contour)
    cadre_fin = 0.004 - abs(contour + 0.036)
    distance_centre = 1.2 * x + abs(v - 0.656)
    losanges = max(0.006 - abs(distance_centre - 0.14), 0.007 - abs(distance_centre - 0.09))
    treillis = min(0.084 - distance_centre, 0.004 - abs(centrer(x * 36 + dy * 26)) / 36)
    points = min(col, 0.008 - hypot(abs(ecart) - 0.079, centrer(v * 20) / 20))
    pointe = min(0.903 - v, v - 0.82, 0.065 - x - 0.72 * (v - 0.82))
    return (
        (0, max(branches, cadre, pointe)),
        (1, max(nervures, cadre_fin, losanges, points)),
        (2, max(chevrons, treillis)),
    )


def bordure_boubou(u: float, v: float) -> Couches:
    x, y = abs(centrer(u * 9)) / 9, abs(v - 0.5)
    angulaire = abs(y - (0.29 - x * 4.8))
    rails = 0.017 - abs(y - 0.401)
    tresse = min(0.33 - y, 0.033 - angulaire)
    perles = (0.105 - hypot(centrer(u * 18), (y - 0.351) * 3.9)) / 18
    return ((0, max(rails, tresse) / 4), (1, perles), (2, min(tresse, 0.012 - angulaire) / 4))


def wax_kaba(u: float, v: float) -> Couches:
    ligne = floor(v * 4)
    x = abs(centrer(u * 4 - 0.5 * (ligne % 2)))
    y = abs((v * 4) % 1 - 0.5)
    # Deux losanges décalés et évidés produisent une navette angulaire.
    contour = x + 0.89 * y
    creux = abs(x - 0.135) + 0.97 * y
    navette = min(0.412 - contour, creux - 0.187)
    noyau = 0.132 - (abs(x - 0.14) + 1.23 * y)
    points = 0.039 - hypot(x - 0.397, y - 0.37)
    traits = min(0.38 - contour, creux - 0.24, 0.025 - abs(centrer((x - y) * 8)))
    return ((1, navette / 6), (2, max(noyau, points, traits) / 5))


def toghu(u: float, v: float) -> Couches:
    x, y = centrer(u * 2), centrer(v * 2)
    distance_losange = abs(x) + abs(y)
    a, b = abs(centrer(u * 2 + 0.5)), abs(centrer(v * 2 + 0.5))
    etoile = min(0.298 - max(a, b) - 2.8 * min(a, b), 0.258 - a - b)
    rouge = max(0.026 - abs(distance_losange - 0.308), etoile)
    or_ = max(0.025 - abs(distance_losange - 0.248), etoile - 0.062)
    orange = max(0.019 - abs(distance_losange - 0.178), 0.125 - abs(x) - abs(y))
    blanc = max(0.054 - distance_losange, 0.038 - hypot(a, b))
    points = 0.034 - hypot(abs(x) - 0.46, y)
    return ((2, rouge / 3), (1, max(or_, points) / 3), (3, orange / 3), (4, blanc / 3))


def bordure_toghu(u: float, v: float) -> Couches:
    x, y = abs(centrer(u * 6)), abs(v - 0.5)
    losange = x + y * 1.45
    zigzag = abs(y - 0.315 - 0.195 * x)
    rouge = max(0.296 - losange, 0.035 - zigzag)
    or_ = max(0.023 - abs(losange - 0.244), 0.016 - abs(y - 0.447))
    orange = max(0.022 - abs(losange - 0.176), 0.014 - abs(y - 0.286))
    blanc = max(0.092 - losange, 0.04 - hypot(x - 0.46, y * 1.5))
    return ((1, rouge / 6), (0, or_ / 6), (2, orange / 6), (3, blanc / 6))


def obom(u: float, v: float) -> Couches:
    # Variations de patine longitudinales, continues et sans dessin imprimé.
    x = u + 0.009 * sin(tau * v)
    patine = cos(tau * x * 7) * 0.23 + 0.17 * cos(tau * (x * 13 + v * 2))
    return ((1, 0.04 * (patine - 0.23)),)


def cauris(u: float, v: float) -> Couches:
    x = centrer(u * 10)
    y = (v - 0.5) * 2.5
    a, b = x + 0.23 * y, y - 0.23 * x
    ovale = hypot(a / 0.39, b / 0.305)
    crete = 0.16 - hypot((a + 0.09) / 1.8, b - 0.044)
    fente = min(0.269 - abs(a), 0.039 - abs(b - 0.21 * a))
    dents = min(0.252 - abs(a), 0.083 - abs(b - 0.21 * a),
                0.013 - abs(centrer(a * 15.5)) / 15.5)
    rouge = 0.137 - hypot(centrer(u * 10 + 0.5), (abs(v - 0.5) - 0.31) * 2.5)
    gris = 0.075 - hypot(x, (abs(v - 0.5) - 0.367) * 2.5)
    return (
        (1, (1 - ovale) / 30), (0, (0.91 - ovale) / 30), (4, crete / 10),
        (1, dents / 10), (5, fente / 10), (2, rouge / 10), (3, gris / 10),
    )


@dataclass(frozen=True)
class Tache:
    x: float
    y: float
    rayon_x: float
    rayon_y: float
    angle: float
    pleine: bool


def leopard(aleatoire: random.Random) -> Motif:
    """Crée des rosettes fragmentées et des taches pleines sur un tore."""
    nombre = 11
    cellules: dict[tuple[int, int], list[Tache]] = {}
    for j in range(nombre):
        for i in range(nombre):
            rosette = Tache(i + 0.5 + aleatoire.uniform(-0.39, 0.39),
                            j + 0.5 + aleatoire.uniform(-0.39, 0.39),
                            aleatoire.uniform(0.19, 0.41), aleatoire.uniform(0.17, 0.31),
                            aleatoire.uniform(0, tau), aleatoire.random() < 0.13)
            point = Tache(i + aleatoire.random(), j + aleatoire.random(),
                          aleatoire.uniform(0.035, 0.115), aleatoire.uniform(0.07, 0.135),
                          aleatoire.uniform(0, tau), True)
            for tache in (rosette, point):
                for y in range(floor(tache.y - 0.52), floor(tache.y + 0.52) + 1):
                    for x in range(floor(tache.x - 0.52), floor(tache.x + 0.52) + 1):
                        cellules.setdefault((x % nombre, y % nombre), []).append(tache)

    def motif(u: float, v: float) -> Couches:
        x, y = u * nombre, v * nombre
        interieur = encre = -1.0
        for tache in cellules.get((floor(x), floor(y)), ()):
            dx, dy = x - tache.x, y - tache.y
            if abs(dx) > 0.52:
                dx -= nombre * round(dx / nombre)
            if abs(dy) > 0.52:
                dy -= nombre * round(dy / nombre)
            if max(abs(dx), abs(dy)) >= 0.52:
                continue
            angle = atan2(dy, dx) + tache.angle
            distance = hypot(dx / tache.rayon_x, dy / tache.rayon_y)
            rayon = 0.89 + 0.11 * cos(3 * angle) + 0.098 * sin(5 * angle)
            bord = (rayon - distance) * min(tache.rayon_x, tache.rayon_y) / nombre
            if tache.pleine:
                encre = max(encre, bord)
            else:
                interieur = max(interieur, bord)
                epaisseur = 0.32 + 0.30 * sin(3 * angle + 0.6)
                encre = max(encre, min(bord, epaisseur * 0.023 - bord))
        return ((1, interieur), (2, encre))

    return motif


def ndop(u: float, v: float) -> Couches:
    bande = floor(u * 8)
    x = abs((u * 8) % 1 - 0.5)
    panneau = floor(v * 2)
    y = abs((v * 2) % 1 - 0.5)
    style = (bande + 2 * panneau) % 4
    if style == 0:
        distance = x + 0.99 * y
        reserve = max(0.026 - abs(distance - 0.384), 0.038 - abs(distance - 0.238))
    elif style == 1:
        rayon = hypot(x, centrer(v * 8 - 0.5))
        reserve = max(0.04 - abs(rayon - 0.29), 0.092 - rayon)
    elif style == 2:
        chevrons = abs(centrer(v * 8 + 0.70 * x))
        reserve = min(0.333 - x, 0.105 - chevrons)
    else:
        distance = abs(x - 0.186) + abs(centrer(v * 10 + 0.25)) * 0.39
        reserve = 0.107 - distance
    plis = 0.028 - abs(x - 0.48)
    return ((2, plis / 8), (1, min(reserve, 0.47 - y) / 10))


def pagne_nord(u: float, v: float) -> Couches:
    y = abs(centrer(v * 4))
    x = abs(centrer(u * 4 + (0.5 if floor(v * 4 + 0.5) % 2 else 0)))
    losange = x + 1.43 * y
    terre = max(0.391 - losange, 0.027 - abs(y - 0.434))
    or_ = max(0.046 - abs(losange - 0.31), 0.074 - hypot(centrer(u * 24), y - 0.428))
    vert = 0.168 - losange
    blanc = max(0.034 - abs(losange - 0.201), 0.056 - losange)
    return ((1, terre / 6), (2, or_ / 6), (3, vert / 6), (4, blanc / 6))


def wax_urbain_01(u: float, v: float) -> Couches:
    ligne = floor(v * 4)
    x = centrer(u * 3 + (ligne % 2) * 0.5)
    y = (v * 4) % 1 - 0.215
    rayon = hypot(x, y * 0.9)
    angle = atan2(y * 0.9, x)
    eventail = min(y - 0.014, 0.432 - rayon)
    filets = max(0.024 - abs(rayon - 0.341), 0.035 - abs(rayon - 0.214))
    rayons = min(eventail, 0.36 - rayon, rayon - 0.078,
                 (0.111 - abs(centrer(angle * 1.59))) * rayon)
    grains = 0.056 - hypot(centrer(u * 12), y + 0.094)
    return ((1, eventail / 4), (2, max(min(eventail, filets), rayons, grains) / 4),
            (3, min(eventail, 0.082 - rayon) / 4))


def wax_urbain_02(u: float, v: float) -> Couches:
    x, y = centrer(u * 4), centrer(v * 3)
    # Un ruban en ligne brisée traverse la cellule et ressort à la même hauteur.
    axe = 0.61 * abs(x) - 0.15
    ecart = abs(centrer(y - axe))
    ruban = 0.122 - ecart
    liseres = 0.022 - abs(ecart - 0.155)
    capsule = 0.165 - max(abs(x) * 0.85, abs(centrer(y + 0.5)) + 0.35 * abs(x))
    encoche = min(ruban, 0.024 - abs(centrer(x * 5)), ecart - 0.047)
    return ((1, max(ruban, capsule) / 5), (2, max(liseres, encoche) / 5),
            (3, (capsule - 0.079) / 5))


def tie_yaa(u: float, v: float) -> Couches:
    x = abs(centrer(u * 5))
    hauteur = abs(v - 0.5)
    y = abs(centrer(v * 2))
    losange = x + 1.28 * y
    lignes = max(0.03 - abs(losange - 0.36), 0.04 - abs(losange - 0.205))
    pois = 0.043 - hypot(x - 0.39, abs(y - 0.22))
    return ((1, max(lignes, pois) / 6), (2, hauteur - 0.2625), (3, hauteur - 0.4125))


@dataclass(frozen=True)
class Encre:
    hex: str
    canal: int
    nuance: int = 0
    fil: bool = False
    diffusion: float = 0.0


@dataclass(frozen=True)
class Texture:
    id: str
    type: TypeTexture
    taille_cm: tuple[int, int]
    tenue: str
    fiche: str
    rugosite: float
    brillance: float
    graine: int
    encres: tuple[Encre, ...]
    motif: Motif = toile_unie
    tissage: tuple[int, float] = (192, 4)
    creer_motif: Callable[[random.Random], Motif] | None = None
    creer_relief: Callable[[random.Random], Relief] | None = None

    @property
    def taille_px(self) -> tuple[int, int]:
        return (1024, 256 if self.type == "frise" else 1024)

    @property
    def canaux(self) -> int:
        return 3 if self.type == "tuile" else 4

    @property
    def fichiers(self) -> dict[str, str]:
        return {usage: f"{self.id}/{self.id}_{usage}.png" for usage in ("diffuse", "masque")}

    def dessin(self) -> tuple[Motif, Relief]:
        aleatoire = random.Random(self.graine)
        motif = self.creer_motif(aleatoire) if self.creer_motif else self.motif
        if self.creer_relief:
            return motif, self.creer_relief(aleatoire)
        return motif, relief_tisse(aleatoire, *self.tissage)

    def entree(self) -> dict[str, object]:
        return {
            "id": self.id,
            "type": self.type,
            "fichiers": self.fichiers,
            "taille_px": self.taille_px,
            "taille_reelle_cm": self.taille_cm,
            "couleurs_defaut": list(dict.fromkeys(encre.hex for encre in self.encres)),
            "tenue": self.tenue,
            "fiche": f"docs/references_tenues/{self.fiche}.md",
            "rugosite_suggeree": self.rugosite,
            "brillance_suggeree": self.brillance,
        }


# Les nuances dérivées d'une même référence suivent sa teinte lors de la régénération.
TEXTURES = (
    Texture("bazin_damasse", "tuile", (40, 40), "traditional_boubou",
            "gandoura_grand_boubou", 0.29, 0.40, 509901,
            (Encre("#2B4C7E", PRINCIPALE), Encre("#2B4C7E", PRINCIPALE, 4),
             Encre("#2B4C7E", PRINCIPALE, 10)), bazin, (192, 5)),
    Texture("broderie_plastron_boubou", "medaillon", (50, 54), "traditional_boubou",
            "gandoura_grand_boubou", 0.40, 0.45, 509902,
            (Encre("#D9A441", SECONDAIRE, -19, True), Encre("#D9A441", SECONDAIRE, 18, True),
             Encre("#D9A441", SECONDAIRE, 0, True)), plastron_boubou),
    Texture("broderie_bordure_boubou", "frise", (24, 5), "traditional_boubou",
            "gandoura_grand_boubou", 0.40, 0.45, 509903,
            (Encre("#D9A441", SECONDAIRE, -15, True), Encre("#D9A441", SECONDAIRE, 23, True),
             Encre("#D9A441", SECONDAIRE, 5, True)), bordure_boubou),
    Texture("wax_kaba_01", "tuile", (44, 44), "traditional_pagne", "kaba_ngondo",
            0.54, 0.15, 509904, (Encre("#1E3F73", PRINCIPALE), Encre("#38A3C7", SECONDAIRE),
                                 Encre("#E2B532", FIXE)), wax_kaba, creer_relief=relief_wax),
    Texture("sandja_pagne_noir", "tuile", (20, 20), "traditional_sandja", "sandja",
            0.82, 0.11, 509905, (Encre("#18191C", PRINCIPALE),), tissage=(156, 5)),
    Texture("chemise_coton_blanc", "tuile", (20, 20), "traditional_sandja", "sandja",
            0.69, 0.16, 509906, (Encre("#F6F7F9", FIXE),), tissage=(248, 4)),
    Texture("toghu_velours_noir", "tuile", (44, 44), "traditional_toghu", "toghu",
            0.76, 0.68, 509907, (Encre("#141518", PRINCIPALE), Encre("#E5A924", SECONDAIRE,
            fil=True), Encre("#C82822", FIXE, fil=True), Encre("#DF5A1E", FIXE, fil=True),
            Encre("#F2EFE8", FIXE, fil=True)), toghu, (208, 5)),
    Texture("toghu_bordure", "frise", (24, 7), "traditional_toghu", "toghu",
            0.54, 0.48, 509908, (Encre("#E5A924", SECONDAIRE, fil=True),
            Encre("#C82822", FIXE, fil=True), Encre("#DF5A1E", FIXE, fil=True),
            Encre("#F2EFE8", FIXE, fil=True)), bordure_toghu),
    Texture("obom_ecorce", "tuile", (24, 24), "traditional_obom_ceremonie", "obom_fang_beti",
            0.91, 0.04, 509909, (Encre("#C8A25B", FIXE), Encre("#7E472A", FIXE, diffusion=0.045)),
            obom, creer_relief=relief_ecorce),
    Texture("obom_bordure_cauris", "frise", (24, 6), "traditional_obom_ceremonie", "obom_fang_beti",
            0.47, 0.08, 509910, (Encre("#EFE8D8", FIXE), Encre("#EFE8D8", FIXE, -47),
            Encre("#B82E24", FIXE), Encre("#8B8A86", FIXE), Encre("#EFE8D8", FIXE, 15),
            Encre("#EFE8D8", FIXE, -93)), cauris),
    Texture("imprime_leopard", "tuile", (40, 40), "traditional_obom_ceremonie", "obom_fang_beti",
            0.65, 0.12, 509911, (Encre("#D4A762", FIXE), Encre("#9B562F", FIXE),
                                 Encre("#2B201D", FIXE)), creer_motif=leopard),
    Texture("ndop_moderne", "tuile", (40, 40), "traditional_ndop_moderne", "ndop",
            0.74, 0.12, 509912, (Encre("#1B355C", PRINCIPALE), Encre("#EFECE4", FIXE),
                                 Encre("#1B355C", PRINCIPALE, -8)), ndop, (162, 6)),
    Texture("pagne_nord_01", "tuile", (48, 48), "traditional_pagne_mayafi", "tenues_feminines_nord",
            0.62, 0.13, 509913, (Encre("#171C2B", PRINCIPALE), Encre("#9E5327", SECONDAIRE),
            Encre("#DFB228", FIXE), Encre("#24633E", FIXE), Encre("#F2EFE9", FIXE)), pagne_nord),
    Texture("voile_leger", "tuile", (16, 16), "traditional_pagne_mayafi", "tenues_feminines_nord",
            0.62, 0.24, 509914, (Encre("#F5F4EE", PRINCIPALE),), tissage=(215, 4)),
    Texture("wax_urbain_01", "tuile", (48, 48), "contemporary_wax", "pagne_wax_national",
            0.55, 0.16, 509915, (Encre("#1D4B8F", PRINCIPALE), Encre("#E8B824", SECONDAIRE),
            Encre("#F3EFE2", FIXE), Encre("#C93228", FIXE)), wax_urbain_01,
            creer_relief=relief_wax),
    Texture("wax_urbain_02", "tuile", (48, 48), "contemporary_wax", "pagne_wax_national",
            0.57, 0.15, 509916, (Encre("#1F7A47", PRINCIPALE), Encre("#C93228", SECONDAIRE),
            Encre("#F3EFE2", FIXE), Encre("#181A1E", FIXE)), wax_urbain_02,
            creer_relief=relief_wax),
    Texture("tie_yaa_bamoun", "tuile", (40, 40), "traditional_bamoun", "tenue_bamoun",
            0.70, 0.14, 509917, (Encre("#1B3256", PRINCIPALE), Encre("#EFECE4", FIXE),
                                 Encre("#191A1E", FIXE), Encre("#C92420", FIXE)), tie_yaa),
)


def echantillonneur(
    texture: Texture, largeur: int, hauteur: int, couleurs: dict[str, RGB] | None = None
) -> Callable[[float, float], tuple[Pixel, RGB]]:
    """Associe les motifs à une palette optionnelle indexée par les hexadécimaux du manifeste."""
    motif, relief = texture.dessin()
    demi_bord = 0.63 / sqrt(largeur * hauteur)
    demi_bords = [max(demi_bord, encre.diffusion) for encre in texture.encres]
    canaux = [encre.canal for encre in texture.encres]
    fils = [encre.fil for encre in texture.encres]
    palettes = couleurs or {}
    tables_rgb = []
    for encre in texture.encres:
        couleur = palettes.get(encre.hex)
        if couleur is None:
            couleur = tuple(bytes.fromhex(encre.hex[1:]))
        tables_rgb.append([
            tuple(max(0, min(255, c + encre.nuance + n)) for c in couleur)
            for n in range(-64, 65)
        ])
    fond = ((0, 1.0),) if texture.type == "tuile" else ()
    transparent = texture.canaux == 4
    masques = ((255, 0, 0), (0, 255, 0), (0, 0, 255))

    def pixel(u: float, v: float) -> tuple[Pixel, RGB]:
        if not 0 <= u < 1:
            if texture.type == "medaillon":
                return (0, 0, 0, 0), masques[FIXE]
            u %= 1
        if texture.type == "tuile":
            if not 0 <= v < 1:
                v %= 1
        elif not 0 <= v < 1:
            return (0, 0, 0, 0), masques[FIXE]
        reste = 1.0
        contributions = []
        for indice, distance in reversed(fond + motif(u, v)):
            bord = demi_bords[indice]
            if distance >= bord:
                contributions.append((indice, reste))
                reste = 0.0
                break
            if distance > -bord:
                poids = 0.5 + 0.5 * distance / bord
                contributions.append((indice, reste * poids))
                reste *= 1.0 - poids

        alpha = round((1 - reste) * 255)
        if alpha == 0:
            return (0, 0, 0, 0), masques[FIXE]
        grain = relief(u, v)
        if reste == 0 and len(contributions) == 1:
            indice = contributions[0][0]
            if fils[indice]:
                grain += 13 * cos(tau * (185 * u + 113 * v))
            rvb = tables_rgb[indice][64 + round(grain)]
            return (rvb + (255,) if transparent else rvb), masques[canaux[indice]]

        rouge = vert = bleu = 0.0
        teinte = [0.0, 0.0, reste]
        for indice, poids in contributions:
            ombre = 13 * cos(tau * (185 * u + 113 * v)) if fils[indice] else 0
            r, g, b = tables_rgb[indice][64 + round(grain + ombre)]
            rouge += poids * r
            vert += poids * g
            bleu += poids * b
            teinte[canaux[indice]] += poids
        # Le PNG RGBA stocke la couleur non prémultipliée, y compris sur le bord des fils.
        rvb = tuple(round(c / (1 - reste)) for c in (rouge, vert, bleu))
        r = round(255 * teinte[0])
        g = min(255 - r, round(255 * teinte[1]))
        return (rvb + (alpha,) if transparent else rvb), (r, g, 255 - r - g)

    return pixel


def rendre(
    texture: Texture, taille: tuple[int, int] | None = None, couleurs: dict[str, RGB] | None = None
) -> tuple[bytes, bytes]:
    """Échantillonne les centres des pixels, avec lissage par la distance aux contours."""
    largeur, hauteur = taille or texture.taille_px
    pixel = echantillonneur(texture, largeur, hauteur, couleurs)
    diffuse, masque = bytearray(), bytearray()
    abscisses = [(x + 0.5) / largeur for x in range(largeur)]
    for y in range(hauteur):
        v = (y + 0.5) / hauteur
        for u in abscisses:
            couleur, teinte = pixel(u, v)
            diffuse.extend(couleur)
            masque.extend(teinte)
    return bytes(diffuse), bytes(masque)


# Alphabet de 3 × 5 pixels : chaque chiffre représente les trois bits d'une ligne.
GLYPHES = {
    "a": "25755", "b": "65656", "c": "34443", "d": "65556", "e": "74647",
    "f": "74644", "g": "34553", "h": "55755", "i": "72227", "j": "11152",
    "k": "55655", "l": "44447", "m": "57755", "n": "57775", "o": "25552",
    "p": "65644", "q": "25571", "r": "65655", "s": "34216", "t": "72222",
    "u": "55557", "v": "55552", "w": "55775", "x": "55255", "y": "55222",
    "z": "71247", "0": "75557", "1": "26227", "2": "71247", "3": "71217",
    "4": "55711", "5": "74616", "6": "34652", "7": "71122", "8": "25252",
    "9": "25316", "_": "00007",
}


def planche(textures: list[Texture]) -> bytes:
    """Assemble des vignettes de 256 px, avec quatre répétitions pour chaque tuile."""
    colonnes = min(4, len(textures))
    lignes = (len(textures) + colonnes - 1) // colonnes
    marge, pas_x, pas_y = 16, 272, 296
    largeur, hauteur = marge + colonnes * pas_x, marge + lignes * pas_y
    image = bytearray(bytes((22, 29, 43)) * (largeur * hauteur))

    def ligne(x: int, y: int, pixels: bytes) -> None:
        debut = (y * largeur + x) * 3
        image[debut:debut + len(pixels)] = pixels

    def rectangle(x: int, y: int, w: int, h: int, couleur: RGB) -> None:
        pixels = bytes(couleur) * w
        for dy in range(h):
            ligne(x, y + dy, pixels)

    def coller(texture: Texture, x: int, y: int, w: int, h: int, repetitions: int = 1) -> None:
        pixels, _ = rendre(texture, (w, h))
        canaux = texture.canaux
        for dy in range(h):
            if canaux == 3:
                bande = pixels[dy * w * 3:(dy + 1) * w * 3]
            else:
                bande = bytearray()
                for dx in range(w):
                    i = (dy * w + dx) * 4
                    alpha = pixels[i + 3]
                    gris = 57 if (dx // 8 + dy // 8) % 2 else 48
                    bande.extend((c * alpha + gris * (255 - alpha) + 127) // 255
                                 for c in pixels[i:i + 3])
            ligne(x, y + dy, bande * repetitions)
            if texture.type == "tuile":
                ligne(x, y + dy + h, bande * repetitions)

    for indice, texture in enumerate(textures):
        x = marge + (indice % colonnes) * pas_x
        y = marge + (indice // colonnes) * pas_y
        rectangle(x - 1, y - 1, 258, 281, (53, 64, 83))
        rectangle(x, y, 256, 279, (31, 41, 57))
        if texture.type == "tuile":
            coller(texture, x, y, 128, 128, 2)
        elif texture.type == "frise":
            coller(texture, x, y + 69, 256, 64)
            coller(texture, x, y + 152, 128, 32, 2)
        else:
            coller(texture, x, y, 256, 256)
        depart = x + (256 - (8 * len(texture.id) - 2)) // 2
        for i, lettre in enumerate(texture.id):
            for dy, bits in enumerate(GLYPHES[lettre]):
                for dx in range(3):
                    if int(bits) & (4 >> dx):
                        rectangle(depart + i * 8 + dx * 2, y + 263 + dy * 2,
                                  2, 2, (231, 235, 240))
    return encoder_png(largeur, hauteur, 3, bytes(image))


LICENCE = """# Licence des textures

Les textures et leurs masques sont des créations originales générées par
`scripts/textures_builder.py`. Elles s'inspirent des fiches de
`docs/references_tenues/`. Le script dessine les motifs et simule les matières
avec des formes et du bruit périodique, sans copier d'image.

Les textures, les masques et leur planche d'aperçu sont placés sous
[CC0 1.0 universel](https://creativecommons.org/publicdomain/zero/1.0/deed.fr),
comme les assets MakeHuman.

Les masques RGB indiquent les zones de couleur principale (R), secondaire (G)
et fixe (B). Le canal B reçoit aussi la part transparente des calques. L'alpha
du diffuse détermine l'opacité lors de la composition sur un vêtement.
"""


def enregistrer(chemin: Path, donnees: bytes) -> None:
    if len(donnees) > MAX_FICHIER:
        raise ValueError(f"{chemin.name} dépasse 2 Mo ({len(donnees):,} octets)")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_bytes(donnees)


def generer(texture: Texture, dossier: Path) -> None:
    diffuse, masque = rendre(texture)
    largeur, hauteur = texture.taille_px
    images = {"diffuse": encoder_png(largeur, hauteur, texture.canaux, diffuse),
              "masque": encoder_png(largeur, hauteur, 3, masque)}
    for usage, chemin in texture.fichiers.items():
        enregistrer(dossier / chemin, images[usage])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=[texture.id for texture in TEXTURES],
                        help="générer une seule texture")
    parser.add_argument("--out", type=Path, default=SORTIE,
                        help="dossier de sortie (par défaut assets/textures)")
    arguments = parser.parse_args()
    dossier = arguments.out.resolve()
    debut = perf_counter()
    for texture in TEXTURES:
        if arguments.only is not None and texture.id != arguments.only:
            continue
        depart = perf_counter()
        generer(texture, dossier)
        print(f"{texture.id} : {perf_counter() - depart:.2f} s", flush=True)

    presentes = [texture for texture in TEXTURES
                 if all((dossier / fichier).is_file() for fichier in texture.fichiers.values())]
    entrees = [texture.entree() for texture in presentes]
    manifeste = json.dumps(entrees, ensure_ascii=False, indent=2)
    enregistrer(dossier / "textures.json", (manifeste + "\n").encode("utf-8"))
    enregistrer(dossier / "LICENCE.md", LICENCE.encode("utf-8"))
    chemin_apercu = APERCU if dossier == SORTIE.resolve() else dossier / APERCU.name
    enregistrer(chemin_apercu, planche(presentes))
    total = sum(chemin.stat().st_size for chemin in dossier.rglob("*") if chemin.is_file())
    if total > MAX_DOSSIER:
        raise ValueError(f"Le dossier dépasse 30 Mo ({total:,} octets)")
    print(f"{len(presentes)} textures dans le manifeste, {total:,} octets dans {dossier}")
    print(f"Génération terminée en {perf_counter() - debut:.2f} s")


if __name__ == "__main__":
    main()

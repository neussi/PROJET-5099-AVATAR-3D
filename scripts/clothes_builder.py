"""Construit les vêtements camerounais et les exporte avec MakeClothes."""

from __future__ import annotations

import argparse
import importlib
import json
import struct
import sys
import zlib
from dataclasses import dataclass
from itertools import pairwise
from math import atan2, cos, pi, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid5

import addon_utils
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

RACINE = Path(__file__).resolve().parent.parent
MPFB = "bl_ext.blender_org.mpfb"
ETAT = RACINE / "dist" / "makeclothes"
SORTIE = RACINE / "assets" / "outfits"
TEXTURES = RACINE / "assets" / "textures"
AUTEUR = "Projet AVATAR 3D (ENSPY)"
LIMITE_FICHIER = 3_000_000
LIMITE_TOTAL = 40_000_000
TAILLE_ATLAS = 1024


@dataclass(frozen=True)
class Coupe:
    ourlet: float
    bas_largeur: float
    taille_largeur: float
    profondeur: float
    ampleur_manche: float
    manche_x: float
    manche_z: float
    col: str = "v"
    fronces: float = 0.0
    empiecement: bool = False
    col_montant: bool = False
    ajustement: float = 0.0
    supports_anatomiques: bool = True
    pan_radial: bool = True


@dataclass(frozen=True)
class Pagne:
    ourlet: float
    taille: float
    largeur: float
    profondeur: float
    rabat: bool = False


@dataclass(frozen=True)
class Ensemble:
    haut: Coupe
    jupe: Pagne


@dataclass(frozen=True)
class Mayafi:
    ourlet: float


# Distances en mètres sur le corps MPFB de référence. Les variantes réutilisent la coupe.
GANDOURA = Coupe(.20, .312, .240, .188, .090, .360, 1.132,
                 supports_anatomiques=False, pan_radial=False)
PANTALON = (.142, .968, .023)
KABA = Coupe(.145, .320, .235, .190, .085, .324, 1.159, "carre", .015, True,
             supports_anatomiques=False, pan_radial=False)
SANDJA = Pagne(.145, .926, .241, .166, True)
CHEMISE_SANDJA = Coupe(.819, .263, .260, .203, .077, .424, 1.050, "rond", col_montant=True)
TOGHU_TUNIQUE = Coupe(.495, .280, .234, .194, .084, .358, 1.134)
TOGHU_KABA = Coupe(.225, .292, .234, .187, .074, .389, 1.090, "rond", .009, True,
                   supports_anatomiques=False)
OBOM_ROBE = Coupe(.225, .292, .233, .185, .090, .326, 1.156, "carre", .007, True,
                  supports_anatomiques=False)
# Sans supports anatomiques (comme WAX_HOMME) : accrochées séparément aux bras, les manches
# courtes tiraient le tissu contre l'épaule des corps corpulents (jusqu'à 2,3 % de traversées).
OBOM_TUNIQUE = Coupe(.765, .251, .230, .182, .080, .324, 1.158, supports_anatomiques=False)
NDOP_TUNIQUE = Coupe(.582, .275, .230, .192, .079, .332, 1.150, supports_anatomiques=False)
NDOP_ROBE = Coupe(.182, .277, .226, .183, .078, .329, 1.153, "rond", supports_anatomiques=False)
PAGNE_NORD = Pagne(.152, .926, .246, .165, True)
HAUT_NORD = Coupe(.803, .264, .254, .199, .079, .417, 1.059, "rond", .006)
WAX_FEMME = Ensemble(Coupe(.914, .233, .223, .188, .080, .315, 1.167, "carre",
                           ajustement=.017, supports_anatomiques=False), Pagne(.165, .947,
                                                                            .245, .160))
WAX_HOMME = Coupe(.810, .253, .235, .184, .075, .316, 1.166, "rond", col_montant=True,
                  supports_anatomiques=False)


@dataclass(frozen=True)
class Vetement:
    id: str
    tenue: str
    genre: str
    description: str
    coupe: Coupe | Pagne | Ensemble | Mayafi | tuple[float, float, float]
    tissu: str
    plastron: str = ""
    bordure: str = ""
    ensemble: tuple[str, ...] = ()
    tissu_empiecement: str = ""
    galon_col: bool = False
    partage: bool = False

    def manifeste(self) -> dict:
        return {"tenue": self.tenue, "genre": self.genre,
                "textures": [
                    t for t in (self.tissu, self.plastron, self.bordure, self.tissu_empiecement)
                    if t
                ],
                "porte_avec": list(self.ensemble),
                "partage": self.partage,
                "pan_long": (isinstance(self.coupe, (Ensemble, Pagne))
                             or isinstance(self.coupe, Coupe) and self.coupe.ourlet < .40)}


VETEMENTS = (
    Vetement("mboa_grand_boubou", "traditional_boubou", "H",
             "Grand boubou ample en bazin damassé, avec col en V et broderies dorées.",
             GANDOURA, "bazin_damasse", "broderie_plastron_boubou", "broderie_bordure_boubou",
             ("mboa_pantalon_droit",)),
    Vetement("mboa_pantalon_droit", "traditional_boubou", "H",
             "Pantalon droit en bazin, légèrement ample et long jusqu'aux chevilles.",
             PANTALON, "bazin_damasse", ensemble=("mboa_grand_boubou",)),
    Vetement("mboa_kaba_ngondo", "traditional_pagne", "F",
             "Kaba ngondo très ample, avec empiècement de poitrine et fronces en wax.",
             KABA, "wax_kaba_01"),
    Vetement("mboa_sandja_pagne", "traditional_sandja", "H",
             "Pagne sawa noir porté à la taille, avec un pan frontal rabattu.",
             SANDJA, "sandja_pagne_noir", ensemble=("mboa_chemise_sandja",)),
    Vetement("mboa_chemise_sandja", "traditional_sandja", "H",
             "Chemise droite en coton blanc à manches longues, portée sur le sandja.",
             CHEMISE_SANDJA, "chemise_coton_blanc", ensemble=("mboa_sandja_pagne",)),
    Vetement("mboa_pantalon_sombre", "traditional_sandja", "H",
             "Pantalon droit sombre partagé avec les tuniques et chemises.",
             PANTALON, "sandja_pagne_noir", partage=True),
    Vetement("mboa_toghu_tunique", "traditional_toghu", "H",
             "Tunique ample en velours noir brodé, avec galons aux ouvertures.",
             TOGHU_TUNIQUE, "toghu_velours_noir", bordure="toghu_bordure",
             ensemble=("mboa_pantalon_sombre",), galon_col=True),
    Vetement("mboa_toghu_kaba", "traditional_toghu", "F",
             "Robe ample en velours brodé, à manches trois-quarts et ourlet brodé.",
             TOGHU_KABA, "toghu_velours_noir", bordure="toghu_bordure", galon_col=True),
    Vetement("mboa_obom_robe", "traditional_obom_ceremonie", "F",
             "Robe de cérémonie Fang-Beti à col carré et manches en cloche.",
             OBOM_ROBE, "imprime_leopard", bordure="obom_bordure_cauris",
             tissu_empiecement="obom_ecorce", galon_col=True),
    Vetement("mboa_obom_tunique", "traditional_obom_ceremonie", "H",
             "Tunique cérémonielle imprimée à col en V, empiècements d'obom et cauris.",
             OBOM_TUNIQUE, "imprime_leopard", bordure="obom_bordure_cauris",
             ensemble=("mboa_pantalon_sombre",), tissu_empiecement="obom_ecorce", galon_col=True),
    Vetement("mboa_ndop_demi_boubou", "traditional_ndop_moderne", "H",
             "Demi-boubou droit en imprimé indigo et blanc, à manches courtes.",
             NDOP_TUNIQUE, "ndop_moderne", ensemble=("mboa_pantalon_sombre",)),
    Vetement("mboa_ndop_robe", "traditional_ndop_moderne", "F",
             "Robe droite longue en imprimé moderne de style ndop.",
             NDOP_ROBE, "ndop_moderne"),
    Vetement("mboa_pagne_nord", "traditional_pagne_mayafi", "F",
             "Pagne long du Grand-Nord, en tissu à losanges et rayures.",
             PAGNE_NORD, "pagne_nord_01", ensemble=("mboa_haut_nord", "mboa_voile_mayafi")),
    Vetement("mboa_haut_nord", "traditional_pagne_mayafi", "F",
             "Haut souple aux épaules et aux bras couverts.",
             HAUT_NORD, "voile_leger", ensemble=("mboa_pagne_nord", "mboa_voile_mayafi")),
    Vetement("mboa_voile_mayafi", "traditional_pagne_mayafi", "F",
             "Mayafi léger, drapé du sommet de la tête jusque sur les épaules.",
             Mayafi(1.234), "voile_leger", ensemble=("mboa_pagne_nord", "mboa_haut_nord")),
    Vetement("mboa_wax_ensemble", "contemporary_wax", "F",
             "Haut ajusté et jupe longue assortie en wax à éventails.",
             WAX_FEMME, "wax_urbain_01"),
    Vetement("mboa_chemise_wax", "contemporary_wax", "H",
             "Chemise en wax à manches courtes et col officier.",
             WAX_HOMME, "wax_urbain_02", ensemble=("mboa_pantalon_sombre",)),
    Vetement("mboa_boubou_bamoun", "traditional_bamoun", "H",
             "Grand boubou bamoun en tiè-yàa, avec bandes noires et bordures rouges.",
             GANDOURA, "tie_yaa_bamoun", ensemble=("mboa_pantalon_sombre",), galon_col=True),
)


def service(nom: str, classe: str) -> Any:
    return getattr(importlib.import_module(f"{MPFB}.services.{nom}"), classe)


def activer_mpfb(etat: str) -> Path:
    """Isole les écritures automatiques de MPFB pendant le traitement en arrière-plan."""
    if bpy.app.version[:2] != (4, 2):
        raise RuntimeError("Ce script exige Blender 4.2.")
    sys.dont_write_bytecode = True
    modules = bpy.context.preferences.addons
    if MPFB not in modules:
        # MPFB lit ses valeurs par défaut dès l'import des services.
        modules.new().module = MPFB
    resource_path = bpy.utils.resource_path
    extension_path = bpy.utils.extension_path_user
    donnees_utilisateur = Path(extension_path(MPFB)) / "data"
    with (
        patch.object(bpy.utils, "resource_path",
                     lambda type_, *args, **kwargs: etat if type_ == "USER"
                     else resource_path(type_, *args, **kwargs)),
        patch.object(bpy.utils, "extension_path_user",
                     lambda nom, *args, **kwargs: str(Path(etat) / "mpfb") if nom == MPFB
                     else extension_path(nom, *args, **kwargs)),
    ):
        if addon_utils.enable(MPFB, default_set=False, refresh_handled=True) is None:
            raise RuntimeError("Impossible d'activer l'extension MPFB 2.")
    emplacement = service("locationservice", "LocationService")
    emplacement._user_cache = str(ETAT / "cache")
    Path(emplacement.get_user_cache()).mkdir(parents=True, exist_ok=True)
    return donnees_utilisateur


def selectionner(*objets: bpy.types.Object) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for objet in objets:
        objet.select_set(True)
    bpy.context.view_layer.objects.active = objets[-1]


def cache_makeclothes(corps: bpy.types.Object) -> None:
    emplacement = service("locationservice", "LocationService")
    cache = Path(emplacement.get_user_cache("basemesh_xref"))
    if not any(cache.glob("*.npy")):
        selectionner(corps)
        if bpy.ops.mpfb.basemesh_xref() != {"FINISHED"}:
            raise RuntimeError("MakeClothes n'a pas créé son cache de correspondances.")


@dataclass
class Patron:
    largeur: float
    hauteur: float
    zone: str
    x: int = 0
    y: int = 0


class Maillage:
    def __init__(self) -> None:
        self.bm = bmesh.new()
        self.groupes: dict[str, list] = {}
        self.patrons: list[Patron] = []
        self.faces: list[tuple[Any, Patron, dict]] = []
        self.manches: list = []

    def sommet(self, point: Vector, groupe: str) -> Any:
        sommet = self.bm.verts.new(point)
        self.groupes.setdefault(groupe, []).append(sommet)
        return sommet

    def face(self, sommets: list, patron: Patron, uv: list[tuple[float, float]]) -> None:
        self.faces.append((self.bm.faces.new(sommets), patron, dict(zip(sommets, uv, strict=True))))

    def terminer(self, identifiant: str, densite: float) -> bpy.types.Object:
        calque = self.bm.loops.layers.uv.new("Tissu")
        for face, patron, uv in self.faces:
            for boucle in face.loops:
                u, v = uv[boucle.vert]
                boucle[calque].uv = ((patron.x + u * densite) / TAILLE_ATLAS,
                                     1 - (patron.y + v * densite) / TAILLE_ATLAS)
        bmesh.ops.recalc_face_normals(self.bm, faces=list(self.bm.faces))
        self.bm.verts.index_update()
        groupes = {nom: [sommet.index for sommet in sommets]
                   for nom, sommets in self.groupes.items()}
        manches = [sommet.index for sommet in self.manches]
        maillage = bpy.data.meshes.new(identifiant)
        self.bm.to_mesh(maillage)
        self.bm.free()
        objet = bpy.data.objects.new(identifiant, maillage)
        bpy.context.collection.objects.link(objet)
        for nom, indices in groupes.items():
            objet.vertex_groups.new(name=nom).add(indices, 1, "REPLACE")
        if manches:
            roles = maillage.attributes.new("manche", "BOOLEAN", "POINT")
            donnees = np.zeros(len(maillage.vertices), dtype=bool)
            donnees[manches] = True
            roles.data.foreach_set("value", donnees)
        maillage.polygons.foreach_set("use_smooth", np.ones(len(maillage.polygons), dtype=bool))
        return objet


def longueur(points: list[Vector]) -> list[float]:
    distances = [0.0]
    for gauche, droite in pairwise(points):
        distances.append(distances[-1] + (droite - gauche).length)
    return distances


def tracer_corps(coupe: Coupe) -> Maillage:
    """Crée un corps par sections et raccorde les manches aux emmanchures."""
    dessin = Maillage()
    n = 32
    haut = 1.408
    # Le col est ouvert en haut. Le premier niveau sous l'emmanchure passe au helper-skirt.
    sections = [
        (haut + .007, .099, .110), (1.396, .156, .117), (1.362, .220, .133),
        (1.283, .221, .150), (1.198, .220, .161), (1.121, .219, .169),
        (1.041, .225, .171), (.935, coupe.taille_largeur, coupe.profondeur),
    ]
    if coupe.supports_anatomiques:
        sections[6] = (1.041, max(.225, coupe.taille_largeur - .012),
                       max(.171, coupe.profondeur - .020))
    nombre = max(1, round((.868 - coupe.ourlet) / .045) + 1)
    for z in np.linspace(max(.868, coupe.ourlet), coupe.ourlet, nombre):
        bas = (.935 - z) / (.935 - coupe.ourlet)
        largeur = coupe.taille_largeur * (1 - bas) + coupe.bas_largeur * bas
        sections.append((z, largeur, coupe.profondeur + .012 * bas))
    anneaux = []
    coordonnees = []
    for i, (z, rayon, profondeur) in enumerate(sections):
        cercle = []
        for j in range(n):
            angle = tau * j / n
            avant = max(0, -cos(angle))
            col = 0.0
            if i < 3:
                creux = {"v": .109, "carre": .092, "rond": .052}[coupe.col]
                dessin_col = min(1, avant * 2) if coupe.col == "carre" else avant ** 4
                col = creux * dessin_col * (1 - i / 3)
            if i == 0 and coupe.col_montant:
                col -= .021
            plis = (.006 + coupe.fronces) * min(1, i / 8) * cos(10 * angle + 1.4 * z)
            if coupe.empiecement and z >= 1.187:
                plis *= .2
            taille = coupe.ajustement * max(0., 1 - abs(z - 1.03) / .16)
            x, y = sin(angle), cos(angle)
            if i == 0 and coupe.col == "carre":
                x, y = (np.sign(x) * abs(x) ** .64, np.sign(y) * abs(y) ** .64)
            cercle.append(Vector(((rayon + plis - taille) * x,
                                  -.026 + (profondeur + plis - taille) * y, z - col)))
        coordonnees.append(cercle)
        groupe = "helper-skirt" if coupe.ourlet < .68 and z < .94 else "body"
        anneaux.append([dessin.sommet(p, groupe) for p in cercle])

    abscisses = [longueur(p + p[:1]) for p in coordonnees]
    hauteurs = [0.]
    for gauche, droite in pairwise(coordonnees):
        distances = [(v - u).length for u, v in zip(gauche, droite, strict=True)]
        hauteurs.append(hauteurs[-1] + sum(distances) / n)
    largeur = max(u[-1] for u in abscisses)
    patron = Patron(largeur, hauteurs[-1], "empiecement" if coupe.empiecement else "corps")
    dessin.patrons.append(patron)
    for i in range(len(anneaux) - 1):
        for j in range(n):
            if 2 <= i < 5 and (5 <= j < 11 or 21 <= j < 27):
                continue
            a, b = anneaux[i], anneaux[i + 1]
            k = (j + 1) % n
            debut_a = (largeur - abscisses[i][-1]) / 2
            debut_b = (largeur - abscisses[i + 1][-1]) / 2
            dessin.face([a[j], b[j], b[k], a[k]], patron,
                        [(debut_a + abscisses[i][j], hauteurs[i]),
                         (debut_b + abscisses[i + 1][j], hauteurs[i + 1]),
                         (debut_b + abscisses[i + 1][j + 1], hauteurs[i + 1]),
                         (debut_a + abscisses[i][j + 1], hauteurs[i])])
    for debut, cote in ((5, 1), (21, -1)):
        fin = debut + 6
        chemin = ([(2, j) for j in range(debut, fin)]
                  + [(i, fin) for i in range(2, 5)]
                  + [(5, j) for j in range(fin, debut, -1)]
                  + [(i, debut) for i in range(5, 2, -1)])
        emmanchure = [anneaux[i][j] for i, j in chemin]
        tracer_manche(dessin, coupe, emmanchure, cote)
    # Les sommets des panneaux retirés pour les emmanchures ne font partie d'aucune face.
    libres = [v for v in dessin.groupes["body"] if not v.link_faces]
    dessin.groupes["body"] = [v for v in dessin.groupes["body"] if v.link_faces]
    bmesh.ops.delete(dessin.bm, geom=libres, context="VERTS")
    return dessin


def tracer_manche(dessin: Maillage, coupe: Coupe, entree: list, cote: int) -> None:
    milieu = sum((p.co for p in entree), Vector((0, 0, 0))) / len(entree)
    # Centres des sections du bras MPFB du haut de l'épaule jusqu'au poignet.
    abscisses = [.19, .24, .29, .33, .36, .39, .425]
    profondeurs = [.002, -.010, -.015, -.032, -.050, -.091, -.140]
    hauteurs = [1.300, 1.251, 1.180, 1.145, 1.127, 1.084, 1.038]

    def axe_bras(x: float) -> Vector:
        return Vector((cote * x, np.interp(x, abscisses, profondeurs),
                       np.interp(x, abscisses, hauteurs)))

    depart = axe_bras(abs(milieu.x))
    arrivee = axe_bras(coupe.manche_x)
    y_centre = arrivee.y
    centre = Vector((cote * coupe.manche_x, y_centre, coupe.manche_z))
    rayon = coupe.ampleur_manche
    sortie = []
    for sommet in entree:
        angle = atan2((sommet.co.z - milieu.z) / .115, (sommet.co.y - milieu.y) / .070)
        vertical = sin(angle) * rayon
        sortie.append(centre + Vector((cote * .64 * vertical, .90 * rayon * cos(angle),
                                        .77 * vertical)))
    distances = longueur(sortie + sortie[:1])
    manche = max(.085, sum((p.co - q).length for p, q in zip(entree, sortie, strict=True))
                 / len(entree))
    patron = Patron(distances[-1], manche, "manche")
    dessin.patrons.append(patron)
    courant = entree
    for s in range(1, 6):
        t = s / 5
        x = abs(milieu.x) * (1 - t) + coupe.manche_x * t
        courbure = axe_bras(x) - depart.lerp(arrivee, t)
        boucle = [dessin.sommet(p.co.lerp(q, t) + courbure, "body")
                  for p, q in zip(entree, sortie, strict=True)]
        dessin.manches.extend(boucle)
        for j in range(len(boucle)):
            k = (j + 1) % len(boucle)
            dessin.face([courant[j], boucle[j], boucle[k], courant[k]], patron,
                        [(distances[j], manche * (s - 1) / 5), (distances[j], manche * t),
                         (distances[j + 1], manche * t), (distances[j + 1], manche * (s - 1) / 5)])
        courant = boucle


def tracer_pagne(coupe: Pagne, dessin: Maillage | None = None) -> Maillage:
    """Forme le coupon en cylindre et dessine le pan rabattu par un relief continu."""
    dessin = dessin or Maillage()
    n = 40
    niveaux = [coupe.taille, coupe.taille - .025, *np.linspace(
        coupe.taille - .075, coupe.ourlet, 21,
    )]
    anneaux = []
    abscisses = []
    for z in niveaux:
        t = (coupe.taille - z) / (coupe.taille - coupe.ourlet)
        points = []
        for j in range(n):
            angle = tau * j / n
            plis = .006 * cos(7 * angle + 1.2 * t) * t
            if coupe.rabat:
                # Le pli oblique rejoint la taille du côté gauche et s'éteint vers l'ourlet.
                ecart = (angle - pi * (1.22 - .14 * t) + pi) % tau - pi
                plis += (.018 * max(0, 1 - abs(ecart) / .24)
                         + .009 * max(0, 1 - abs(ecart + .14) / .18)) * (1 - .5 * t)
            rayon = .204 + (coupe.largeur - .204) * min(1, 1.38 * t)
            profondeur = coupe.profondeur + .037 * t
            points.append(Vector(((rayon + plis) * sin(angle),
                                  -.023 + (profondeur + plis) * cos(angle), z)))
        anneaux.append([dessin.sommet(p, "helper-skirt") for p in points])
        abscisses.append(longueur(points + points[:1]))
    largeur = max(s[-1] for s in abscisses)
    patron = Patron(largeur, coupe.taille - coupe.ourlet, "pagne")
    dessin.patrons.append(patron)
    for i in range(len(niveaux) - 1):
        va, vb = coupe.taille - niveaux[i], coupe.taille - niveaux[i + 1]
        sa, sb = abscisses[i], abscisses[i + 1]
        xa, xb = (largeur - sa[-1]) * .5, (largeur - sb[-1]) * .5
        a, b = anneaux[i], anneaux[i + 1]
        for j in range(n):
            k = (j + 1) % n
            dessin.face([a[j], b[j], b[k], a[k]], patron,
                        [(xa + sa[j], va), (xb + sb[j], vb),
                         (xb + sb[j + 1], vb), (xa + sa[j + 1], va)])
    return dessin


def tracer_voile(coupe: Mayafi) -> Maillage:
    """Drape un panneau continu autour de la tête sans couvrir le visage."""
    dessin = Maillage()
    n = 32
    sections = [
        (1.731, .018, .036, -.053, 2.66), (1.702, .064, .088, -.052, 2.70),
        (1.640, .110, .147, -.055, 2.63), (1.556, .126, .151, -.051, 2.24),
        (1.479, .131, .149, -.039, 1.87), (1.425, .166, .155, -.022, 1.79),
        (1.372, .216, .176, -.013, 1.65), (1.314, .253, .199, -.010, 1.57),
        (1.271, .268, .216, -.012, 1.48), (coupe.ourlet, .272, .229, -.009, 1.40),
    ]
    anneaux, abscisses = [], []
    for i, (z, rx, ry, cy, ouverture) in enumerate(sections):
        points = []
        for j in range(n + 1):
            a = -ouverture + 2 * ouverture * j / n
            plis = .009 * min(1, i / 4) * cos(10 * a + i * .28)
            hauteur = z + max(0., i - 3) * .018 * abs(sin(a))
            points.append(Vector(((rx + plis) * sin(a), cy + (ry + plis) * cos(a), hauteur)))
        anneaux.append([dessin.sommet(p, "body") for p in points])
        abscisses.append(longueur(points))
    largeur = max(s[-1] for s in abscisses)
    patron = Patron(largeur, sections[0][0] - coupe.ourlet, "voile")
    dessin.patrons.append(patron)
    for i in range(len(sections) - 1):
        va, vb = (sections[0][0] - sections[j][0] for j in (i, i + 1))
        a, b = anneaux[i], anneaux[i + 1]
        sa, sb = abscisses[i], abscisses[i + 1]
        xa, xb = (largeur - sa[-1]) / 2, (largeur - sb[-1]) / 2
        for j in range(n):
            dessin.face([a[j], b[j], b[j + 1], a[j + 1]], patron,
                        [(xa + sa[j], va), (xb + sb[j], vb),
                         (xb + sb[j + 1], vb), (xa + sa[j + 1], va)])
    return dessin


def tracer_pantalon(vetement: Vetement) -> tuple:
    """Construit deux jambes qui se rejoignent par une couture commune sous le bassin."""
    bas, haut, aisance = vetement.coupe
    bm = bmesh.new()
    n = 24
    angles = [tau * j / n for j in range(n)]
    jonction = []
    dernieres = []
    sections = [
        (bas, .222, -.009, .059, .074), (bas + .038, .213, -.003, .057, .071),
        (.232, .208, .002, .055, .066), (.31, .189, .008, .061, .062),
        (.40, .171, -.020, .064, .084), (.50, .152, -.031, .065, .086),
        (.59, .140, -.033, .072, .101), (.668, .125, -.032, .082, .114),
        (.719, .124, -.026, .087, .122),
    ]

    def raccorder(dessous: list, dessus: list) -> None:
        for i in range(len(dessous)):
            j = (i + 1) % len(dessous)
            bm.faces.new([dessous[i], dessous[j], dessus[j], dessus[i]])

    for cote in (1, -1):
        precedent = []
        for z, centre, profondeur, rx, ry in sections:
            marge = max(aisance, .030 - max(0., z - .31) * .08)
            rayon_x = min(centre - .016, rx + marge)
            anneau = [
                bm.verts.new((cote * (centre + rayon_x * sin(a)),
                              profondeur - (ry + marge) * cos(a),
                              z + min(0, sin(a)) * max(0, z - .63) * .56))
                for a in angles
            ]
            if precedent:
                raccorder(precedent, anneau)
            precedent = anneau
        if not jonction:
            # Le bord intérieur partagé descend pour ménager l'entrejambe.
            jonction = [
                bm.verts.new((0, -.021 - .143 * cos(angles[j]),
                              .802 + .101 * sin(angles[j])))
                for j in range(n // 2, n)
            ]
            jonction.append(bm.verts.new((0, -.164, .802)))
        externe = [jonction[-1]]
        externe.extend(bm.verts.new((cote * .227 * sin(a), -.021 - .143 * cos(a), .802))
                       for a in angles[1:n // 2])
        anneau = [*externe, *jonction[:-1]]
        raccorder(precedent, anneau)
        dernieres.append([*externe, jonction[0]])

    bassin = [*dernieres[0], *reversed(dernieres[1][1:-1])]
    for z, rx, ry in ((.858, .224, .151), (.917, .218, .151), (haut, .211, .148)):
        anneau = [bm.verts.new((rx * sin(a), -.026 - ry * cos(a), z)) for a in angles]
        raccorder(bassin, anneau)
        bassin = anneau
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(vetement.id)
    bm.to_mesh(mesh)
    bm.free()
    objet = bpy.data.objects.new(vetement.id, mesh)
    bpy.context.collection.objects.link(objet)
    objet.vertex_groups.new(name="helper-tights").add(list(range(len(mesh.vertices))), 1, "REPLACE")
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    selectionner(objet)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.014)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = mesh.uv_layers.active.data
    surface_uv = 0.
    for p in mesh.polygons:
        contour_uv = [uv[i].uv for i in p.loop_indices]
        surface_uv += abs(sum(a.cross(b) for a, b in pairwise(contour_uv + contour_uv[:1]))) * .5
    largeur = (sum(p.area for p in mesh.polygons) / surface_uv) ** .5
    return objet, [Patron(largeur, largeur, "pantalon")], TAILLE_ATLAS / largeur


def placer_patrons(patrons: list[Patron]) -> float:
    """Dispose le corps en haut et les manches en dessous, à la même densité physique."""
    corps, *manches = patrons
    marge = 4
    largeur = max(corps.largeur, sum(p.largeur for p in manches))
    hauteur = corps.hauteur + max((p.hauteur for p in manches), default=0)
    densite = min((TAILLE_ATLAS - 6 * marge) / largeur, (TAILLE_ATLAS - 6 * marge) / hauteur)
    corps.x = corps.y = marge
    x = marge
    for patron in manches:
        patron.x, patron.y = x, round(corps.hauteur * densite) + 3 * marge
        x += round(patron.largeur * densite) + 2 * marge
    return densite


@dataclass(frozen=True)
class Textile:
    diffuse: np.ndarray
    masque: np.ndarray
    largeur: float
    hauteur: float
    rugosite: float
    brillance: float

    def lire(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        # Les coordonnées sont exprimées en mètres avant la répétition de la tuile.
        h, w = self.diffuse.shape[:2]
        i = np.floor(x * (w / self.largeur)).astype(np.int32) % w
        j = np.floor(y * (h / self.hauteur)).astype(np.int32) % h
        return self.diffuse[j, i], self.masque[j, i]


def lire_png(chemin: Path) -> np.ndarray:
    """Relit les PNG 8 bits à lignes sans filtre du générateur de textures."""
    png = chemin.read_bytes()
    largeur, hauteur, profondeur, mode = struct.unpack_from(">IIBB", png, 16)
    if profondeur != 8 or mode not in (2, 6):
        raise ValueError(f"Texture RGB ou RGBA 8 bits attendue : {chemin}")
    canaux = 4 if mode == 6 else 3
    position, blocs = 8, []
    while position < len(png):
        taille, nom = struct.unpack_from(">I4s", png, position)
        if nom == b"IDAT":
            blocs.append(png[position + 8:position + 8 + taille])
        position += 12 + taille
    raster = np.frombuffer(zlib.decompress(b"".join(blocs)), dtype=np.uint8)
    lignes = raster.reshape(hauteur, 1 + largeur * canaux)
    if np.any(lignes[:, 0]):
        raise ValueError(f"Filtre PNG inattendu dans la texture de phase 2 : {chemin}")
    return lignes[:, 1:].reshape(hauteur, largeur, canaux)


def charger_textiles() -> dict[str, Textile]:
    manifeste = json.loads((TEXTURES / "textures.json").read_text(encoding="utf-8"))
    return {
        entree["id"]: Textile(
            lire_png(TEXTURES / entree["fichiers"]["diffuse"]),
            lire_png(TEXTURES / entree["fichiers"]["masque"]),
            *(cm / 100 for cm in entree["taille_reelle_cm"]),
            entree["rugosite_suggeree"], entree["brillance_suggeree"],
        ) for entree in manifeste
    }


def appliquer_ornement(
    diffuse: np.ndarray, masque: np.ndarray, textile: Textile, x: np.ndarray, y: np.ndarray,
    zone: np.ndarray,
) -> None:
    motif, teinte = textile.lire(x, y)
    alpha = motif[:, :, 3:4].astype(np.int32)
    source = teinte.astype(np.int32) - (255 - alpha) * np.array([0, 0, 1])
    diffuse[zone] = ((diffuse * (255 - alpha) + motif[:, :, :3] * alpha + 127) // 255)[zone]
    masque[zone] = np.clip((masque * (255 - alpha) + 127) // 255 + source, 0, 255)[zone]


def composer_atlas(
    vetement: Vetement, patrons: list[Patron], densite: float, textiles: dict[str, Textile],
    dossier: Path,
) -> Path:
    # L'import local réutilise l'encodeur PNG testé en phase 2.
    from scripts.textures_builder import encoder_png

    tissu = textiles[vetement.tissu]
    diffuse = np.zeros((TAILLE_ATLAS, TAILLE_ATLAS, 3), dtype=np.uint8)
    masque = diffuse.copy()
    masque[:, :, 2] = 255
    for patron in patrons:
        marge = 2 if patron.zone != "pantalon" else 0
        x0, y0 = patron.x - marge, patron.y - marge
        x1 = min(TAILLE_ATLAS, patron.x + round(patron.largeur * densite) + marge)
        y1 = min(TAILLE_ATLAS, patron.y + round(patron.hauteur * densite) + marge)
        y, x = np.ogrid[y0:y1, x0:x1]
        x, y = (x + .5 - patron.x) / densite, (y + .5 - patron.y) / densite
        d, m = tissu.lire(x, y)
        yh = patron.hauteur - y
        zone_corps = patron.zone in ("corps", "empiecement")
        if patron.zone == "empiecement":
            # Un filet d'ombre matérialise la couture du plastron avant les fronces.
            sous = y[:, 0] - .285
            ombre = np.clip(1 - abs(sous) / .006, 0, 1) * .23
            d[:] = np.rint(d * (1 - ombre[:, None, None])).astype(np.uint8)
        if isinstance(vetement.coupe, Coupe) and vetement.coupe.col_montant and zone_corps:
            axe = abs(x - patron.largeur / 2)
            patte = (axe < .013) & (y > .042)
            boutons = (axe < .006) & (abs((y - .04) % .082 - .041) < .004)
            coefficient = np.where(patte, np.where(boutons, .79, .92), 1.)
            d[:] = np.rint(d * coefficient[:, :, None]).astype(np.uint8)
        if vetement.tissu == "tie_yaa_bamoun":
            d, m = tissu.lire(x, .10 + (y % .20))
            zone = np.broadcast_to((0 <= yh) & (yh < .095), d.shape[:2])
            d_bord, m_bord = tissu.lire(x, yh)
            d[zone], m[zone] = d_bord[zone], m_bord[zone]
            if zone_corps:
                zone = np.broadcast_to((0 <= y) & (y < .095), d.shape[:2])
                d_bord, m_bord = tissu.lire(x, y)
                d[zone], m[zone] = d_bord[zone], m_bord[zone]
        if vetement.tissu_empiecement:
            empi = textiles[vetement.tissu_empiecement]
            position = y if zone_corps else yh
            zone = np.broadcast_to((0 <= position) & (position < .106), d.shape[:2])
            d_bord, m_bord = empi.lire(x, position)
            d[zone], m[zone] = d_bord[zone], m_bord[zone]
        if vetement.bordure:
            galon = textiles[vetement.bordure]
            if patron.zone == "manche" or not vetement.tissu_empiecement:
                zone = np.broadcast_to((0 <= yh) & (yh < galon.hauteur), d.shape[:2])
                appliquer_ornement(d, m, galon, x, yh, zone)
            if zone_corps and vetement.galon_col:
                zone = np.broadcast_to((0 <= y) & (y < galon.hauteur), d.shape[:2])
                appliquer_ornement(d, m, galon, x, y, zone)
        if vetement.plastron and zone_corps:
            plastron = textiles[vetement.plastron]
            x_plastron = x - (patron.largeur - plastron.largeur) / 2
            y_plastron = y - .015
            zone = ((0 <= x_plastron) & (x_plastron < plastron.largeur)
                    & (0 <= y_plastron) & (y_plastron < plastron.hauteur))
            appliquer_ornement(d, m, plastron, x_plastron, y_plastron, zone)
        diffuse[y0:y1, x0:x1], masque[y0:y1, x0:x1] = d, m
    for usage, pixels in (("diffuse", diffuse), ("masque", masque)):
        fichier = dossier / f"{vetement.id}_{usage}.png"
        fichier.write_bytes(encoder_png(TAILLE_ATLAS, TAILLE_ATLAS, 3, pixels.tobytes()))
    image = dossier / f"{vetement.id}_diffuse.png"
    if image.stat().st_size <= LIMITE_FICHIER:
        return image
    jpg = image.with_suffix(".jpg")
    atlas = bpy.data.images.load(str(image))
    parametres = bpy.context.scene.render.image_settings
    parametres.file_format = "JPEG"
    parametres.quality = 90
    atlas.save_render(str(jpg))
    bpy.data.images.remove(atlas)
    image.unlink()
    return jpg


def creer_materiau(objet: bpy.types.Object, image: Path, textile: Textile) -> None:
    panneau = importlib.import_module(f"{MPFB}.ui.create_assets.makeskin.makeskinpanel")
    panneau.MAKESKIN_PROPERTIES.set_value("resolution", "NONE", entity_reference=bpy.context.scene)
    selectionner(objet)
    if bpy.ops.mpfb.create_makeskin_material() != {"FINISHED"}:
        raise RuntimeError(f"Création du matériau MakeSkin impossible : {objet.name}")
    materiau = objet.active_material
    materiau.node_tree.nodes["diffuseTexture"].image = bpy.data.images.load(str(image))
    bsdf = next(n for n in materiau.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = textile.rugosite
    bsdf.inputs["Sheen Weight"].default_value = textile.brillance


def supprimer_peau(corps: bpy.types.Object, objet: bpy.types.Object, voile: bool) -> str:
    """Calcule le masque des zones couvertes, avec une marge aux ouvertures."""
    nom = "Peau couverte"
    proprietes = importlib.import_module(f"{MPFB}.ui.create_assets.makeclothes")
    proprietes.MakeClothesObjectProperties.set_value("delete_group", nom, entity_reference=objet)
    peau = corps.vertex_groups["body"].index
    bm = bmesh.new()
    bm.from_mesh(objet.data)
    bord = [e for e in bm.edges if e.is_boundary]
    points = KDTree(5 * len(bord))
    for i, e in enumerate(bord):
        for j in range(5):
            points.insert(e.verts[0].co.lerp(e.verts[1].co, j / 4), 5 * i + j)
    points.balance()
    bmesh.ops.holes_fill(bm, edges=bord)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    volume = BVHTree.FromBMesh(bm)
    bm.free()

    def couverte(point: Vector) -> bool:
        if voile and (point.z < 1.46 or point.y < -.033 and point.z < 1.63):
            return False
        if points.find(point)[2] < .038:
            return False
        surface, normale, _, _ = volume.find_nearest(point)
        return surface is not None and (point - surface).dot(normale) < -.012

    cle = corps.shape_key_add(name="Peau", from_mix=True)
    indices = [v.index for v in corps.data.vertices if any(g.group == peau for g in v.groups)
               and couverte(cle.data[v.index].co)]
    corps.shape_key_remove(cle)
    groupe = corps.vertex_groups.new(name=nom)
    if indices:
        groupe.add(indices, 1., "REPLACE")
    return groupe.name


def supports_du_corps(corps: bpy.types.Object, points: list[Vector]) -> dict:
    """Sépare les surfaces voisines du buste et des bras pendant l'ajustement."""
    peau = corps.vertex_groups["body"].index
    indices = {v.index for v in corps.data.vertices if any(g.group == peau for g in v.groups)}
    corps.data.calc_loop_triangles()
    triangles = [tuple(t.vertices) for t in corps.data.loop_triangles
                 if all(i in indices for i in t.vertices)]

    def torse(point: Vector) -> bool:
        largeur = .197 + .40 * max(0., point.z - 1.26)
        return abs(point.x) < largeur and .86 < point.z < 1.47

    def bras(point: Vector, cote: int) -> bool:
        return point.x * cote > .195 and .93 < point.z < 1.38

    predicates = {"buste": torse, "gauche": lambda p: bras(p, 1),
                  "droit": lambda p: bras(p, -1)}
    resultat = {}
    for nom, filtre in predicates.items():
        candidats = {i for i in indices if filtre(points[i])}
        tri = [t for t in triangles if all(i in candidats for i in t)]
        resultat[nom] = (BVHTree.FromPolygons(points, tri, all_triangles=True), tri)
    return resultat


def support_du_pan(corps: bpy.types.Object, points: list[Vector]) -> tuple:
    indice = corps.vertex_groups["helper-skirt"].index
    candidats = {v.index for v in corps.data.vertices if any(g.group == indice for g in v.groups)}
    corps.data.calc_loop_triangles()
    triangles = [tuple(t.vertices) for t in corps.data.loop_triangles
                 if all(i in candidats for i in t.vertices)]
    return BVHTree.FromPolygons(points, triangles, all_triangles=True), triangles


def poids_triangle(
    p: Vector, sommets: tuple[int, int, int], points: list[Vector]
) -> list[float]:
    a, b, c = (points[i] for i in sommets)
    ab, ac, ap = b - a, c - a, p - a
    m = ab.dot(ab)
    n = ab.dot(ac)
    q = ac.dot(ac)
    determinant = m * q - n * n
    if determinant <= 1e-14:
        return [.34, .33, .33]
    u = (q * ap.dot(ab) - n * ap.dot(ac)) / determinant
    v = (m * ap.dot(ac) - n * ap.dot(ab)) / determinant
    return [1 - u - v, u, v]


def stabiliser_correspondances(
    corps: bpy.types.Object, objet: bpy.types.Object, mhclo: Any, echelle: dict,
    coupe: Coupe | Pagne | Ensemble | Mayafi | tuple[float, float, float],
) -> None:
    """Borne les poids d'extrapolation aux triangles et rétablit les marges à l'échelle source."""
    cle = corps.shape_key_add(name="Mesure des correspondances", from_mix=True)
    points = [p.co.copy() for p in cle.data]
    corps.shape_key_remove(cle)
    facteur = .1
    for i, axe in enumerate("xyz"):
        longueur_axe = abs(points[echelle[f"{axe}max"]][i] - points[echelle[f"{axe}min"]][i])
        echelle[f"{axe}_scale"] = longueur_axe / facteur
    roles = objet.data.attributes.get("manche")
    haut = coupe.haut if isinstance(coupe, Ensemble) else coupe
    supports = (
        supports_du_corps(corps, points)
        if roles and isinstance(haut, Coupe) and haut.supports_anatomiques else {}
    )
    groupe_corps = objet.vertex_groups.get("body")
    groupe_pan = objet.vertex_groups.get("helper-skirt")
    appliquer_rayons = not isinstance(coupe, Coupe) or coupe.pan_radial
    pan = support_du_pan(corps, points) if groupe_pan and appliquer_rayons else None
    pan_court = isinstance(coupe, Coupe) and .40 <= coupe.ourlet < .68
    for sommet in objet.data.vertices:
        match = mhclo.verts[sommet.index]
        groupe = sommet.groups[0].group
        if supports and groupe == groupe_corps.index:
            zone = ("gauche" if sommet.co.x > 0 else "droit"
                    ) if roles.data[sommet.index].value else "buste"
            arbre, triangles = supports[zone]
            voisin, _, proche, _ = arbre.find_nearest(sommet.co)
            if proche is not None:
                match["verts"] = triangles[proche]
                match["weights"] = poids_triangle(voisin, match["verts"], points)
        if pan and groupe == groupe_pan.index:
            arbre, triangles = pan
            z = sommet.co.z
            hauteur = (z + .935) / 2 if pan_court else z
            axe = Vector((0., -.025, hauteur))
            rayon = Vector((sommet.co.x, sommet.co.y + .025, 0.))
            voisin, _, proche, _ = arbre.ray_cast(axe, rayon)
            if proche is not None:
                match["verts"] = triangles[proche]
                match["weights"] = poids_triangle(voisin, match["verts"], points)
        poids = [max(.0002, w) for w in match["weights"]]
        total = sum(poids)
        poids = [w / total for w in poids]
        origine = sum((points[i] * w for i, w in zip(match["verts"], poids, strict=True)),
                      Vector((0, 0, 0)))
        x, y, z = (sommet.co - origine) / facteur
        match["weights"] = poids
        match["offsets"] = (x, z, -y)


def exporter(vetement: Vetement, corps: bpy.types.Object, textiles: dict[str, Textile]) -> None:
    coupe = vetement.coupe
    dessin = None
    if isinstance(coupe, Coupe):
        dessin = tracer_corps(coupe)
    elif isinstance(coupe, Pagne):
        dessin = tracer_pagne(coupe)
    elif isinstance(coupe, Ensemble):
        dessin = tracer_pagne(coupe.jupe, tracer_corps(coupe.haut))
    elif isinstance(coupe, Mayafi):
        dessin = tracer_voile(coupe)
    if dessin is not None:
        patrons = dessin.patrons
        densite = placer_patrons(patrons)
        objet = dessin.terminer(vetement.id, densite)
    else:
        objet, patrons, densite = tracer_pantalon(vetement)
    identite = importlib.import_module(f"{MPFB}.entities.objectproperties").GeneralObjectProperties
    uid = str(uuid5(NAMESPACE_URL, f"avatar-3d-enspy/{vetement.id}"))
    identite.set_value("object_type", "Clothes", entity_reference=objet)
    identite.set_value("uuid", uid, entity_reference=objet)
    mc = service("clothesservice", "ClothesService")
    controle = mc.mesh_is_valid_as_clothes(objet, corps)
    if not controle["all_checks_ok"]:
        raise RuntimeError(f"{objet.name} : {controle}")
    groupe = supprimer_peau(corps, objet, isinstance(coupe, Mayafi))
    provenance = {"name": vetement.id, "description": vetement.description, "author": AUTEUR,
                  "license": "CC0", "uuid": uid}
    mhclo = mc.create_mhclo_from_clothes_matching(
        corps, objet, properties_dict=provenance, delete_group=groupe, allow_exact=False
    )
    echelle = mc.get_reference_scale(corps)
    stabiliser_correspondances(corps, objet, mhclo, echelle, coupe)
    with TemporaryDirectory(dir=ETAT) as tmp:
        dossier = Path(tmp)
        image = composer_atlas(vetement, patrons, densite, textiles, dossier)
        creer_materiau(objet, image, textiles[vetement.tissu])
        makeskin = importlib.import_module(
            f"{MPFB}.entities.material.makeskinmaterial"
        ).MakeSkinMaterial()
        makeskin.populate_from_object(objet)
        if not makeskin.get_value("diffuseTexture"):
            raise RuntimeError(f"Texture diffuse absente du matériau de {vetement.id}.")
        makeskin._settings.update(name=vetement.id, author=AUTEUR, litsphereTexture=None)
        mhclo.material = f"{vetement.id}.mhmat"
        makeskin.export_to_disk(str(dossier / mhclo.material))
        mhclo.write_mhclo(str(dossier / f"{vetement.id}.mhclo"), also_export_mhmat=True,
                         reference_scale=echelle)
        destination = SORTIE / "clothes" / vetement.id
        fichiers = list(dossier.iterdir())
        if any(f.stat().st_size > LIMITE_FICHIER for f in fichiers):
            raise ValueError(f"{vetement.id} produit un fichier dépassant 3 Mo.")
        destination.mkdir(parents=True, exist_ok=True)
        for fichier in fichiers:
            fichier.replace(destination / fichier.name)
    corps.vertex_groups.remove(corps.vertex_groups[groupe])
    bpy.data.objects.remove(objet, do_unlink=True)
    print(f"{vetement.id} : maillage MakeClothes valide, {len(mhclo.verts)} sommets et "
          f"{len(mhclo.delverts or ())} sommets masqués.", flush=True)


def catalogue() -> None:
    manifeste = {v.id: v.manifeste() for v in VETEMENTS
                 if (SORTIE / "clothes" / v.id / f"{v.id}.mhclo").is_file()}
    with TemporaryDirectory(dir=ETAT) as temporaire:
        fichier = Path(temporaire) / "vetements.json"
        fichier.write_text(json.dumps(manifeste, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
        fichier.replace(SORTIE / fichier.name)
    (SORTIE / "LICENCE.md").write_text(
        "# Licence des vêtements\n\n"
        "Les vêtements sont des créations originales générées par "
        "`scripts/clothes_builder.py`.\n"
        "Les maillages, matériaux et textures sont placés sous "
        "[CC0 1.0 universel](https://creativecommons.org/publicdomain/zero/1.0/deed.fr).\n",
        encoding="utf-8",
    )
    if sum(p.stat().st_size for p in SORTIE.rglob("*") if p.is_file()) > LIMITE_TOTAL:
        raise ValueError("Les vêtements occupent plus de 40 Mo.")


def main() -> None:
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("--only", choices=[v.id for v in VETEMENTS])
    options = arguments.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    sys.path.insert(0, str(RACINE))
    ETAT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=ETAT) as etat:
        activer_mpfb(etat)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete()
        corps = service("humanservice", "HumanService").create_human()
        cache_makeclothes(corps)
        textiles = charger_textiles()
        for vetement in VETEMENTS:
            if options.only in (None, vetement.id):
                exporter(vetement, corps, textiles)
        catalogue()


if __name__ == "__main__":
    main()

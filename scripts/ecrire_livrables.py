"""Assemble les documents livrables en PDF a partir des sources HTML et des mesures.

Usage (apres scripts/build_livrables.py, qui produit les mesures et les images) :
    python scripts/ecrire_livrables.py

Chaque source docs/livrables/sources/NN_nom.html peut contenir des marqueurs {{CLE}}
remplaces par des valeurs calculees depuis docs/livrables/mesures.json. Le PDF est imprime
par Microsoft Edge en mode sans fenetre, deja present sur les postes Windows.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
LIVRABLES = RACINE / "docs" / "livrables"
SOURCES = LIVRABLES / "sources"
EDGE = (
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)

LIBELLES_TENUES = {
    "contemporary_casual": "Contemporaine",
    "contemporary_urban": "Urbaine",
    "contemporary_sport": "Sport",
    "traditional_boubou": "Grand boubou",
    "traditional_pagne": "Kaba ngondo",
    "traditional_sandja": "Sandja",
    "traditional_toghu": "Toghu",
    "traditional_obom_ceremonie": "Obom",
    "traditional_ndop_moderne": "Ndop",
    "traditional_pagne_mayafi": "Pagne et mayafi",
    "contemporary_wax": "Wax",
    "traditional_bamoun": "Boubou bamoun",
}
LIBELLES_COIFFURES = {
    "shaved": "Crâne rasé",
    "afro_short": "Afro court",
    "afro_long": "Afro long",
    "braids_short": "Tresses courtes",
    "braids_long": "Tresses longues",
    "locks_short": "Locks courtes",
    "locks_long": "Locks longues",
    "short_fade": "Coupe courte",
}
LIBELLES_GENRES = {"feminine": "F", "masculine": "H", "neutral": "N"}


def nombre(valeur: float, decimales: int = 0) -> str:
    """Format francais : espace fine pour les milliers, virgule decimale."""
    texte = f"{valeur:,.{decimales}f}"
    return texte.replace(",", "\u202f").replace(".", ",")


def nom_court(preset: dict) -> str:
    return preset["nom"].replace("_", " ")


def grille_presets(presets: list[dict]) -> str:
    cases = []
    for p in presets:
        cases.append(
            f'<figure><img src="../images/presets/{p["fichier"]}.png" alt="">'
            f"<figcaption>{html.escape(nom_court(p))}<br>"
            f'{LIBELLES_GENRES[p["genre"]]}, {p["age"]} ans</figcaption></figure>'
        )
    return '<div class="grille">' + "".join(cases) + "</div>"


def table_presets(presets: list[dict]) -> str:
    lignes = [
        ("<table><tr><th>Preset</th><th class='n'>Âge</th><th>Genre</th><th class='n'>Mélanine</th>"
        "<th>Coiffure</th><th>Tenue</th><th class='n'>Corpulence</th><th class='n'>Taille (m)</th></tr>")
    ]
    for p in presets:
        lignes.append(
            f"<tr><td>{html.escape(nom_court(p))}</td><td class='n'>{p['age']}</td>"
            f"<td>{LIBELLES_GENRES[p['genre']]}</td><td class='n'>{nombre(p['melanine'], 2)}</td>"
            f"<td>{LIBELLES_COIFFURES[p['coiffure']]}</td><td>{LIBELLES_TENUES[p['tenue']]}</td>"
            f"<td class='n'>{nombre(p['corpulence'], 2)}</td>"
            f"<td class='n'>{nombre(p['hauteur_m'], 2)}</td></tr>"
        )
    return "".join(lignes) + "</table>"


def table_mesures(presets: list[dict]) -> str:
    lignes = [
        ("<table><tr><th>Preset</th><th class='n'>Génération (s)</th><th class='n'>Faces</th>"
        "<th class='n'>Quads</th><th class='n'>N-gones</th><th class='n'>Triangles équivalents</th></tr>")
    ]
    for p in presets:
        lignes.append(
            f"<tr><td>{html.escape(nom_court(p))}</td><td class='n'>{nombre(p['generation_s'], 2)}</td>"
            f"<td class='n'>{nombre(p['faces'])}</td><td class='n'>{nombre(p['part_quads'] * 100, 1)} %</td>"
            f"<td class='n'>{p['ngones']}</td><td class='n'>{nombre(p['triangles_equivalents'])}</td></tr>"
        )
    return "".join(lignes) + "</table>"


def table_exports(exports: dict[str, dict], presets: list[dict]) -> str:
    noms = {p["fichier"]: nom_court(p) for p in presets}
    lignes = [
        ("<table><tr><th>Personnage</th><th class='n'>FBX (Mo)</th><th class='n'>Os</th>"
        "<th class='n'>Animations FBX</th><th class='n'>Textures FBX</th><th class='n'>GLB (Mo)</th>"
        "<th class='n'>Animations GLB</th><th class='n'>Objets OBJ</th><th class='n'>Export (s)</th></tr>")
    ]
    for fichier, e in exports.items():
        lignes.append(
            f"<tr><td>{html.escape(noms.get(fichier, fichier))}</td>"
            f"<td class='n'>{nombre(e['fbx']['mo'], 1)}</td><td class='n'>{e['fbx']['os']}</td>"
            f"<td class='n'>{e['fbx']['animations']}</td><td class='n'>{e['fbx']['images']}</td>"
            f"<td class='n'>{nombre(e['glb']['mo'], 1)}</td><td class='n'>{e['glb']['animations']}</td>"
            f"<td class='n'>{e['obj']['objets']}</td><td class='n'>{nombre(e['duree_export_s'], 1)}</td></tr>"
        )
    return "".join(lignes) + "</table>"


def valeurs(mesures: dict) -> dict[str, str]:
    presets = mesures["presets"]
    exports = mesures["exports"]

    def bornes(cle: str, decimales: int = 0) -> tuple[str, str]:
        serie = [p[cle] for p in presets]
        return nombre(min(serie), decimales), nombre(max(serie), decimales)

    gen_min, gen_max = bornes("generation_s", 1)
    tri_min, tri_max = bornes("triangles_equivalents")
    haut_min, haut_max = bornes("hauteur_m", 2)
    age_min, age_max = bornes("age")
    mel_min, mel_max = bornes("melanine", 2)
    quads = min(p["part_quads"] for p in presets) * 100
    export_max = max(e["duree_export_s"] for e in exports.values())
    return {
        "BLENDER": mesures["blender"],
        "NB_PRESETS": str(len(presets)),
        "NB_FEMININS": str(sum(p["genre"] == "feminine" for p in presets)),
        "NB_MASCULINS": str(sum(p["genre"] == "masculine" for p in presets)),
        "NB_COIFFURES": str(len({p["coiffure"] for p in presets})),
        "NB_TENUES": str(len({p["tenue"] for p in presets})),
        "GEN_MIN": gen_min,
        "GEN_MAX": gen_max,
        "TRI_MIN": tri_min,
        "TRI_MAX": tri_max,
        "HAUTEUR_MIN": haut_min,
        "HAUTEUR_MAX": haut_max,
        "AGE_MIN": age_min,
        "AGE_MAX": age_max,
        "MELANINE_MIN": mel_min,
        "MELANINE_MAX": mel_max,
        "QUADS_MIN": nombre(quads, 1),
        "NGONES_MAX": str(max(p["ngones"] for p in presets)),
        "EXPORT_MAX": nombre(export_max, 1),
        "TOTAL_MAX": nombre(max(p["generation_s"] for p in presets) + export_max, 0),
        "NB_DEMO": str(len(exports)),
        "GRILLE_PRESETS": grille_presets(presets),
        "TABLE_PRESETS": table_presets(presets),
        "TABLE_MESURES": table_mesures(presets),
        "TABLE_EXPORTS": table_exports(exports, presets),
    }


def remplir(source: str, table: dict[str, str]) -> str:
    def remplacer(m: re.Match) -> str:
        cle = m.group(1)
        if cle not in table:
            raise KeyError(f"Marqueur inconnu : {{{{{cle}}}}}")
        return table[cle]

    return re.sub(r"\{\{([A-Z_]+)\}\}", remplacer, source)


def imprimer(page_html: Path, pdf: Path) -> None:
    edge = next((chemin for chemin in EDGE if chemin.exists()), None)
    if edge is None:
        raise RuntimeError("Microsoft Edge est introuvable : impossible d'imprimer en PDF.")
    subprocess.run(
        [str(edge), "--headless", "--disable-gpu", "--no-pdf-header-footer",
         "--print-to-pdf-no-header", f"--print-to-pdf={pdf}", page_html.as_uri()],
        check=True, capture_output=True, timeout=120,
    )
    if not pdf.exists():
        raise RuntimeError(f"Edge n'a pas produit {pdf.name}.")


def main() -> int:
    mesures = json.loads((LIVRABLES / "mesures.json").read_text(encoding="utf-8"))
    table = valeurs(mesures)
    construit = LIVRABLES / "_construit"
    construit.mkdir(exist_ok=True)
    shutil.copy(SOURCES / "style.css", construit / "style.css")
    for source in sorted(SOURCES.glob("[0-9][0-9]_*.html")):
        page = construit / source.name
        # Les chemins d'images restent valides : _construit est au meme niveau que sources.
        page.write_text(remplir(source.read_text(encoding="utf-8"), table), encoding="utf-8")
        pdf = LIVRABLES / f"{source.stem}.pdf"
        imprimer(page, pdf)
        print(f"{pdf.relative_to(RACINE)} ({pdf.stat().st_size // 1024} Ko)")
    shutil.rmtree(construit)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Exécute le notebook d'entraînement tomate-maïs sur une machine sans Colab.

Pourquoi ce script existe
-------------------------
Le modèle embarqué (`assets/models/tomate_mais/`) est entraîné par
`ml/notebooks/doctagri_tomate_mais_notebook.ipynb`, qui reste la SOURCE DE
VÉRITÉ de l'entraînement. Ce script ne recopie pas ce notebook et ne le
modifie pas : il lit le `.ipynb`, puis exécute ses cellules de code DANS
L'ORDRE, dans un même espace de noms, exactement comme « Tout exécuter ».
Une correction du notebook s'applique donc d'elle-même au prochain lancement.

La seule différence avec Colab est l'injection de réglages juste après la
cellule des réglages (celle qui commence par `CULTURES = [`) : dossier de
travail, archive des photos de terrain, quotas et nombre d'époques. Chaque
valeur injectée est journalisée à côté de la valeur du notebook.

Ce que le script ajoute autour du notebook
------------------------------------------
- `matplotlib` en mode `Agg` : chaque `plt.show()` enregistre la figure dans
  `DOSSIER_TRAVAIL/figures/` puis la ferme ;
- l'heure de début et de fin de chaque cellule, et sa durée ;
- `--construire-zip-terrain` : fabrique l'archive des photos de champ hors
  périmètre à partir d'un ou plusieurs dossiers rangés en sous-dossiers par
  culture (même disposition que `12_build_autre_corpus.py` :
  `Autre___hors_perimetre/<culture>/<photo>`). Le notebook l'extrait dans
  `DOSSIER_TRAVAIL/autre_terrain` et prend le nom du DERNIER dossier de chaque
  photo comme groupe de culture ; le manioc est retrouvé par le sous-dossier
  `manioc`. Une photo posée directement dans un dossier donné prend le nom de
  ce dossier comme groupe. Un groupe dont le nom évoque la tomate ou le maïs
  (`tomat`, `mais`, `maize`, `corn`...) est écarté par le notebook ;
- une extraction périmée de `autre_terrain` est supprimée quand l'archive a
  changé : le notebook n'extrait que si le dossier n'existe pas encore ;
- deux garde-fous stricts, qui n'assouplissent rien : le dossier de travail
  ne doit pas contenir le marqueur `autre_terrain` ni un segment `manioc`
  (toutes les photos PlantVillage seraient sinon comptées comme photos de
  terrain), et avec `EXIGER_TERRAIN` l'exécution s'arrête si l'archive
  n'apporte aucune photo à la classe « autre ».

Ce que ce script ne fait pas
----------------------------
Il ne copie rien dans `assets/models/`. Un modèle obtenu ici s'embarque
comme un modèle sorti de Colab : lire `rapport.md`, puis suivre la partie 11
du notebook. Une exécution réussie ne dit rien du refus du manioc au champ.

Usage
-----
    python ml/pipeline/15_entrainer_local.py --dossier-travail /chemin/travail \\
        --construire-zip-terrain ml/datasets/public_terrain/autre \\
        --zip-terrain /chemin/travail/terrain_hors_perimetre.zip

    # Essai rapide
    python ml/pipeline/15_entrainer_local.py --dossier-travail /chemin/essai \\
        --zip-terrain /chemin/terrain.zip --max-par-classe 30 \\
        --max-autre-par-classe 8 --epoques-phase1 1 --epoques-phase2 1

    # Télécharger seulement PlantVillage (s'arrête après la cellule 5)
    python ml/pipeline/15_entrainer_local.py --dossier-travail /chemin/travail \\
        --sans-exiger-terrain --arreter-apres 5

Exige TensorFlow, Keras, scikit-learn, Pillow et matplotlib, comme le notebook.
"""

from __future__ import annotations

import argparse
import builtins
import datetime
import hashlib
import json
import linecache
import os
import shutil
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "ml" / "notebooks" / "doctagri_tomate_mais_notebook.ipynb"
DEBUT_REGLAGES = "CULTURES = ["
PREFIXE_ARCHIVE = "Autre___hors_perimetre"
EXT_IMAGES = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
FICHIERS_EXPORT = ("model.tflite", "class_names.json", "config.json", "rapport.md", "repartition.json")
TAMPON_TERRAIN = ".autre_terrain_sha256"


def maintenant() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def journal(message: str) -> None:
    print(f"[15_entrainer_local {maintenant()}] {message}", flush=True)


def sha256_fichier(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def construire_zip_terrain(dossiers: list[Path], destination: Path) -> None:
    """Range les photos de chaque dossier sous `Autre___hors_perimetre/<chemin relatif>`.

    Le groupe de culture est le dossier qui contient la photo. Une photo posée
    directement dans un dossier donné prend le nom de ce dossier comme groupe :
    `--construire-zip-terrain .../manioc` garde donc le groupe « manioc ».
    """
    membres: dict[str, Path] = {}
    par_groupe: dict[str, int] = {}
    a_la_racine = 0
    for rang, dossier in enumerate(dossiers):
        if not dossier.is_dir():
            raise SystemExit(f"Dossier de photos de terrain introuvable : {dossier}")
        for chemin in sorted(dossier.rglob("*")):
            if not chemin.is_file() or chemin.name.startswith(".") or chemin.suffix.lower() not in EXT_IMAGES:
                continue
            relatif = chemin.relative_to(dossier).as_posix()
            if "/" not in relatif:
                a_la_racine += 1
                relatif = f"{dossier.name}/{relatif}"
            nom = f"{PREFIXE_ARCHIVE}/{relatif}"
            if nom in membres:
                parent, _, fichier = relatif.rpartition("/")
                nom = f"{PREFIXE_ARCHIVE}/{parent}/s{rang}_{fichier}"
            membres[nom] = chemin
            groupe = relatif.rpartition("/")[0].rpartition("/")[2]
            par_groupe[groupe] = par_groupe.get(groupe, 0) + 1
    if not membres:
        raise SystemExit(f"Aucune photo ({', '.join(EXT_IMAGES)}) dans {', '.join(map(str, dossiers))}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    provisoire = destination.with_name(destination.name + ".partiel")
    # Photos déjà compressées : les recompresser ne gagne rien et coûte du temps.
    with zipfile.ZipFile(provisoire, "w", zipfile.ZIP_STORED) as archive:
        for nom, chemin in membres.items():
            archive.write(chemin, nom)
    provisoire.replace(destination)
    journal(f"Archive de terrain écrite : {destination} ({len(membres)} photos, "
            f"{destination.stat().st_size / 1e6:.0f} Mo)")
    for groupe, n in sorted(par_groupe.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"    {groupe:<40} {n:>6}")
    if a_la_racine:
        journal(f"{a_la_racine} photos posées directement dans un dossier donné : "
                "leur groupe de culture est le nom de ce dossier.")
    if "manioc" not in par_groupe:
        journal("ATTENTION : aucun sous-dossier « manioc » : le notebook ne mesurera pas le refus du manioc.")


def lire_cellules(notebook: Path) -> list[tuple[int, str]]:
    cellules = json.loads(notebook.read_text(encoding="utf-8"))["cells"]
    code = []
    for i, cellule in enumerate(cellules):
        if cellule.get("cell_type") != "code":
            continue
        source = cellule["source"]
        source = "".join(source) if isinstance(source, list) else source
        magiques = [ligne for ligne in source.splitlines() if ligne.lstrip().startswith(("!", "%"))]
        if magiques:
            raise SystemExit(f"Cellule {i} : commande IPython non exécutable hors Colab : {magiques[0]!r}")
        code.append((i, source))
    return code


def preparer_matplotlib(dossier_figures: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    compteur = {"n": 0}

    def show(*_args, **_kwargs):
        dossier_figures.mkdir(parents=True, exist_ok=True)
        for numero in plt.get_fignums():
            compteur["n"] += 1
            chemin = dossier_figures / f"figure_{compteur['n']:02d}.png"
            plt.figure(numero).savefig(chemin, dpi=90)
            journal(f"figure enregistrée : {chemin}")
        plt.close("all")

    plt.show = show


def reglages_a_injecter(args: argparse.Namespace, dossier_travail: Path) -> dict:
    reglages = {"DOSSIER_TRAVAIL": str(dossier_travail)}
    reglages["ZIP_PHOTOS_TOGO"] = str(Path(args.zip_photos_togo).resolve()) if args.zip_photos_togo \
        else str(dossier_travail / "photos_togo.zip")
    if args.zip_terrain:
        reglages["ZIP_AUTRE_TERRAIN"] = str(Path(args.zip_terrain).resolve())
    else:
        # Jamais le chemin Colab /content/... : absent ici, et sans réglage
        # explicite on ne veut pas dépendre d'un fichier laissé là par hasard.
        reglages["ZIP_AUTRE_TERRAIN"] = str(dossier_travail / "absent_terrain_hors_perimetre.zip")
    if args.exiger_terrain is not None:
        reglages["EXIGER_TERRAIN"] = args.exiger_terrain
    if args.dossier_photos:
        reglages["DOSSIER_PHOTOS"] = str(Path(args.dossier_photos).resolve())
    for nom, valeur in [("MAX_PAR_CLASSE", args.max_par_classe),
                        ("MAX_AUTRE_PAR_CLASSE", args.max_autre_par_classe),
                        ("EPOQUES_PHASE1", args.epoques_phase1),
                        ("EPOQUES_PHASE2", args.epoques_phase2)]:
        if valeur is not None:
            reglages[nom] = valeur
    return reglages


def verifier_reglages(ns: dict) -> None:
    travail = ns["DOSSIER_TRAVAIL"].replace("\\", "/").rstrip("/") + "/"
    if ns["MARQUEUR_TERRAIN"] in travail:
        raise SystemExit(f"DOSSIER_TRAVAIL contient « {ns['MARQUEUR_TERRAIN']} » : toutes les photos "
                         "seraient comptées comme photos de terrain. Choisir un autre dossier.")
    if f"/{ns['SLUG_MANIOC']}/" in travail:
        raise SystemExit(f"DOSSIER_TRAVAIL contient un dossier « {ns['SLUG_MANIOC']} » : toutes les "
                         "photos seraient comptées comme du manioc. Choisir un autre dossier.")


def purger_extraction_perimee(ns: dict) -> None:
    """Le notebook n'extrait l'archive que si `autre_terrain` n'existe pas : une
    ancienne extraction serait réutilisée en silence avec une nouvelle archive."""
    dossier = Path(ns["DOSSIER_TRAVAIL"]) / "autre_terrain"
    tampon = Path(ns["DOSSIER_TRAVAIL"]) / TAMPON_TERRAIN
    zip_terrain = Path(ns["ZIP_AUTRE_TERRAIN"])
    if not zip_terrain.exists():
        if dossier.exists():
            journal(f"{zip_terrain} absent : le notebook ignorera {dossier}.")
        return
    empreinte = sha256_fichier(zip_terrain)
    ns["_empreinte_zip_terrain_15"] = empreinte
    if dossier.exists() and (not tampon.exists() or tampon.read_text().strip() != empreinte):
        journal(f"Extraction de terrain périmée ou d'origine inconnue, supprimée : {dossier}")
        shutil.rmtree(dossier)


def resumer_terrain(ns: dict) -> None:
    journal(f"Classe « autre » : {ns['autre_labo']} photos de laboratoire, "
            f"{ns['autre_terrain']} photos de terrain")
    ecartes = ns.get("groupes_ecartes")
    if ecartes:
        journal(f"Groupes de terrain écartés par le notebook (nom proche de tomate ou maïs) : {dict(ecartes)}")
    if "_empreinte_zip_terrain_15" in ns and "dossier_terrain" in ns:
        (Path(ns["DOSSIER_TRAVAIL"]) / TAMPON_TERRAIN).write_text(ns["_empreinte_zip_terrain_15"])
    if ns["EXIGER_TERRAIN"] and not ns["autre_terrain"]:
        raise SystemExit("EXIGER_TERRAIN : l'archive de terrain n'a apporté aucune photo à la classe "
                         "« autre ». Vérifier son contenu et les groupes écartés ci-dessus.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--notebook", default=str(NOTEBOOK), help="notebook à exécuter (défaut : %(default)s)")
    parser.add_argument("--dossier-travail", required=True,
                        help="DOSSIER_TRAVAIL : photos, extraction, export (hors dépôt ou sous ml/datasets/)")
    parser.add_argument("--zip-terrain", help="ZIP_AUTRE_TERRAIN : archive des photos de champ hors périmètre")
    parser.add_argument("--construire-zip-terrain", nargs="+", metavar="DOSSIER",
                        help="construit --zip-terrain à partir de ces dossiers (sous-dossiers par culture)")
    parser.add_argument("--exiger-terrain", dest="exiger_terrain", action="store_true", default=None,
                        help="EXIGER_TERRAIN = True (valeur du notebook si rien n'est donné)")
    parser.add_argument("--sans-exiger-terrain", dest="exiger_terrain", action="store_false",
                        help="EXIGER_TERRAIN = False : essai seulement, modèle à ne pas embarquer")
    parser.add_argument("--max-par-classe", type=int, help="MAX_PAR_CLASSE")
    parser.add_argument("--max-autre-par-classe", type=int, help="MAX_AUTRE_PAR_CLASSE")
    parser.add_argument("--epoques-phase1", type=int, help="EPOQUES_PHASE1")
    parser.add_argument("--epoques-phase2", type=int, help="EPOQUES_PHASE2")
    parser.add_argument("--zip-photos-togo",
                        help="ZIP_PHOTOS_TOGO (partie 9) ; défaut : DOSSIER_TRAVAIL/photos_togo.zip, souvent absent")
    parser.add_argument("--dossier-photos", help="DOSSIER_PHOTOS : un dossier raw/color de PlantVillage déjà présent")
    parser.add_argument("--arreter-apres", type=int, metavar="N",
                        help="s'arrête après la cellule N du notebook (ex. 5 : téléchargement seulement)")
    args = parser.parse_args()

    sys.stdout.reconfigure(line_buffering=True)
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    dossier_travail = Path(args.dossier_travail).resolve()
    if args.construire_zip_terrain:
        if not args.zip_terrain:
            parser.error("--construire-zip-terrain exige --zip-terrain (chemin de l'archive à écrire)")
        construire_zip_terrain([Path(d).resolve() for d in args.construire_zip_terrain], Path(args.zip_terrain))

    notebook = Path(args.notebook).resolve()
    cellules = lire_cellules(notebook)
    reglages = [i for i, source in cellules if source.lstrip().startswith(DEBUT_REGLAGES)]
    if len(reglages) != 1:
        raise SystemExit(f"Cellule des réglages (« {DEBUT_REGLAGES} ») introuvable ou multiple dans {notebook}")
    i_reglages = reglages[0]
    injection = reglages_a_injecter(args, dossier_travail)
    preparer_matplotlib(dossier_travail / "figures")

    journal(f"Notebook : {notebook} ({len(cellules)} cellules de code)")
    journal(f"Python {sys.version.split()[0]}, {os.cpu_count()} processeurs")
    ns: dict = {"__name__": "__main__", "__builtins__": builtins}
    debut_total = time.time()
    terrain_resume = False
    for i, source in cellules:
        premiere = source.strip().splitlines()[0][:70] if source.strip() else ""
        journal(f"cellule {i} : début — {premiere}")
        debut = time.time()
        nom_cellule = f"{notebook.name}#cellule{i}"
        # Source visible par `inspect` : sans elle AutoGraph ne peut pas
        # convertir les lambdas de `jeu()` et les exécute telles quelles.
        linecache.cache[nom_cellule] = (len(source), None, source.splitlines(True), nom_cellule)
        exec(compile(source, nom_cellule, "exec"), ns)
        journal(f"cellule {i} : fin en {time.time() - debut:.1f} s")
        if i == i_reglages:
            for nom, valeur in injection.items():
                journal(f"réglage injecté : {nom} = {valeur!r} (notebook : {ns.get(nom)!r})")
                ns[nom] = valeur
            verifier_reglages(ns)
            purger_extraction_perimee(ns)
        if not terrain_resume and "autre_terrain" in ns and "CLASSES" in ns:
            resumer_terrain(ns)
            terrain_resume = True
        if args.arreter_apres is not None and i >= args.arreter_apres:
            journal(f"Arrêt demandé après la cellule {i}.")
            break
    journal(f"Durée totale : {(time.time() - debut_total) / 60:.1f} min")

    if "DOSSIER_EXPORT" in ns:
        export = Path(ns["DOSSIER_EXPORT"])
        journal(f"Export : {export}")
        for nom in FICHIERS_EXPORT:
            chemin = export / nom
            journal(f"    {nom:<18} {f'{chemin.stat().st_size / 1e6:.2f} Mo' if chemin.exists() else 'ABSENT'}")
        if "archive" in ns:
            journal(f"Archive : {ns['archive']}")
        manquants = [nom for nom in FICHIERS_EXPORT if not (export / nom).exists()]
        if manquants:
            journal(f"Fichiers d'export manquants : {manquants}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

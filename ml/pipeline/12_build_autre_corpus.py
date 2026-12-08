#!/usr/bin/env python3
"""Assemble le corpus de la classe « autre » pour le réentraînement.

Pourquoi cette classe existe
----------------------------
Le modèle `tomate_mais` est à monde fermé : ses 14 classes sont toutes
`Corn___*` ou `Tomato___*` et le softmax répartit obligatoirement 100 %
entre elles. Sur une feuille de manioc il répond donc une maladie du maïs
avec une confiance élevée. Aucun seuil de confiance, de marge ou
d'entropie ne peut corriger cela : ces mesures décrivent l'incertitude
À L'INTÉRIEUR des 14 classes, pas le fait que la plante n'en relève pas.

La seule correction qui ne repose ni sur une heuristique externe ni sur
une question posée à l'agriculteur est de donner au modèle une classe
pour dire « ce n'est ni une tomate ni un maïs ».

Ce que ce script fait
---------------------
Il rassemble la partie TERRAIN du corpus « autre » : les photos prises au
Togo dont `field_labels.csv` indique qu'elles ne relèvent pas du catalogue
de l'application. Ce sont elles qui apportent le domaine réel (sol,
litière, lumière du champ) que PlantVillage ne contient pas.

La partie LABORATOIRE du corpus — les 25 classes PlantVillage qui ne sont
ni tomate ni maïs, plus `Background_without_leaves` — n'est pas assemblée
ici : elle est construite dans le notebook d'entraînement, là où le jeu
PlantVillage complet est disponible. Voir
`ml/notebooks/doctagri_tomate_mais_notebook.ipynb`.

Usage
-----
    py -3.12 ml/pipeline/12_build_autre_corpus.py
    py -3.12 ml/pipeline/12_build_autre_corpus.py --zip

Sans `--zip` le script écrit seulement le manifeste et n'affiche le
décompte : rien n'est copié. `--zip` produit l'archive à téléverser dans
le notebook.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LABELS_CSV = ROOT / "data" / "field_labels.csv"
PHOTOS_DIR = ROOT / "data" / "field_photos"
OUT_DIR = ROOT / "ml" / "datasets" / "autre_terrain"
MANIFEST = OUT_DIR / "manifest.json"
ARCHIVE = ROOT / "ml" / "datasets" / "autre_terrain.zip"

# La colonne `in_app_catalog` de field_labels.csv N'EST PAS utilisée pour
# décider du périmètre, et c'est délibéré : elle date de l'époque où
# l'application embarquait un modèle manioc. Elle marque encore `oui` pour
# 15 photos de manioc, alors que le manioc est aujourd'hui hors périmètre.
# S'y fier exclurait du corpus « autre » exactement les photos qui
# produisent le faux diagnostic que cette classe doit corriger.
#
# Le périmètre est donc dérivé de la culture observée, face au périmètre
# réel du modèle actif : tomate et maïs, rien d'autre.

# Cultures du périmètre : elles ne vont PAS dans la classe « autre ».
IN_SCOPE_CROPS = {
    "Mais",
}

# Cultures dont l'étiquette n'est pas tranchée. Elles ne vont NI dans le
# périmètre NI dans « autre » : une photo dont la culture est incertaine
# apprendrait au modèle à rejeter des cas qu'il devrait peut-être accepter.
# Les faire trancher par un agronome est la façon de les récupérer.
AMBIGUOUS_CROPS = {
    "Piment/Tomate (plantule",
    "Mais (jeune) / graminee (a confirmer)",
}


def classify(crop: str) -> str:
    """Retourne 'perimetre', 'ambigu' ou 'autre' pour une culture observée."""
    crop = crop.strip()
    if crop in IN_SCOPE_CROPS:
        return "perimetre"
    if crop in AMBIGUOUS_CROPS:
        return "ambigu"
    return "autre"


def load_rows() -> list[dict[str, str]]:
    if not LABELS_CSV.exists():
        sys.exit(f"Fichier d'étiquettes introuvable : {LABELS_CSV}")
    with LABELS_CSV.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def select(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], Counter]:
    """Retourne les lignes de la classe « autre » et le décompte des écartées."""
    kept: list[dict[str, str]] = []
    skipped: Counter = Counter()
    for row in rows:
        verdict = classify(row.get("crop") or "?")
        if verdict == "autre":
            kept.append(row)
        else:
            skipped[verdict] += 1
    return kept, skipped


def resolve_photo(name: str) -> Path | None:
    candidate = PHOTOS_DIR / name
    if candidate.is_file():
        return candidate
    # Tolérance sur la casse de l'extension.
    for alt in PHOTOS_DIR.glob(f"{Path(name).stem}.*"):
        if alt.is_file():
            return alt
    return None


def export_images(
    resolved: list[tuple[Path, dict[str, str]]],
    images_dir: Path,
    max_size: int,
) -> int:
    """Copie les images, en les redimensionnant si `max_size` > 0.

    Les photos de terrain sortent des téléphones en pleine résolution : la
    centaine pèse plus de 200 Mo, ce qui rend le téléversement vers le
    notebook d'entraînement pénible pour rien. Le modèle est entraîné en
    224x224 : réduire le côté le plus long à 640 px conserve une marge
    confortable pour le recadrage et l'augmentation, tout en divisant le
    volume par plus de dix.

    L'orientation EXIF est appliquée ici, exactement comme le fait
    l'application avant l'inférence : sans cela le corpus contiendrait des
    images couchées que l'app ne verra jamais.
    """
    if max_size <= 0:
        for path, _ in resolved:
            shutil.copy2(path, images_dir / path.name)
        return len(resolved)

    from PIL import Image, ImageOps

    count = 0
    for path, _ in resolved:
        with Image.open(path) as image:
            image = ImageOps.exif_transpose(image)
            image = image.convert("RGB")
            image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            image.save(
                images_dir / f"{path.stem}.jpg", "JPEG", quality=90, optimize=True
            )
        count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--zip",
        action="store_true",
        help="copier les images et produire autre_terrain.zip",
    )
    parser.add_argument(
        "--max-size",
        type=int,
        default=640,
        help=(
            "cote le plus long apres redimensionnement (defaut 640 ; 0 pour "
            "conserver la resolution d'origine)"
        ),
    )
    args = parser.parse_args()

    rows = load_rows()
    kept, skipped = select(rows)

    by_crop = Counter((r.get("crop") or "?").strip() for r in kept)
    missing: list[str] = []
    resolved: list[tuple[Path, dict[str, str]]] = []
    for row in kept:
        name = (row.get("image") or "").strip()
        path = resolve_photo(name)
        if path is None:
            missing.append(name)
        else:
            resolved.append((path, row))

    print(f"Photos étiquetées        : {len(rows)}")
    print(f"Retenues classe « autre » : {len(kept)}")
    print(f"Écartées                 : {sum(skipped.values())} {dict(skipped)}")
    print(f"Fichiers introuvables    : {len(missing)}")
    print()
    print("Répartition par culture :")
    for crop, count in by_crop.most_common():
        print(f"  {crop:46s} {count}")

    if missing:
        print()
        print("ATTENTION — images absentes de data/field_photos :")
        for name in missing:
            print(f"  {name}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "classe": "Autre___hors_perimetre",
        "source": "data/field_photos + data/field_labels.csv",
        "critere": "culture observee hors tomate/mais ; colonne in_app_catalog ignoree car perimee (elle marque encore le manioc comme supporte)",
        "total": len(resolved),
        "par_culture": dict(by_crop),
        "images": [row.get("image", "") for _, row in resolved],
        "manquantes": missing,
    }
    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print()
    print(f"Manifeste écrit : {MANIFEST.relative_to(ROOT)}")

    if not args.zip:
        print("Aucune image copiée (ajouter --zip pour produire l'archive).")
        return 0

    images_dir = OUT_DIR / "Autre___hors_perimetre"
    if images_dir.exists():
        shutil.rmtree(images_dir)
    images_dir.mkdir(parents=True)
    written = export_images(resolved, images_dir, args.max_size)

    with zipfile.ZipFile(ARCHIVE, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(images_dir.iterdir()):
            archive.write(path, f"Autre___hors_perimetre/{path.name}")
        archive.write(MANIFEST, "manifest.json")

    size_mo = ARCHIVE.stat().st_size / (1024 * 1024)
    print(f"Archive écrite  : {ARCHIVE.relative_to(ROOT)} ({size_mo:.1f} Mo)")
    print(f"Images copiées  : {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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
Togo dont la culture observée ne relève pas du périmètre de l'application.
Ce sont elles qui apportent le domaine réel (sol, litière, lumière du
champ) que PlantVillage ne contient pas.

Les images sont rangées en SOUS-DOSSIERS PAR GROUPE DE CULTURE :

    Autre___hors_perimetre/manioc/IMG_xxx.jpg
    Autre___hors_perimetre/laitue/IMG_yyy.jpg

Ce rangement n'est pas cosmétique. Le critère de résolution de la dette
ML-02 est « le taux de rejet mesuré sur les photos de manioc du Togo ».
Avec un export à plat, rien dans le nom de fichier ne dit quelle culture a
été photographiée, et ce taux n'est pas calculable après l'entraînement.
Le notebook retrouve le manioc par le nom du sous-dossier.

La partie LABORATOIRE du corpus — les classes PlantVillage qui ne sont ni
tomate ni maïs — n'est pas assemblée ici : elle est construite dans le
notebook d'entraînement, là où le jeu PlantVillage complet est disponible.
Voir `ml/notebooks/doctagri_tomate_mais_notebook.ipynb`.

Usage
-----
    py -3.12 ml/pipeline/12_build_autre_corpus.py
    py -3.12 ml/pipeline/12_build_autre_corpus.py --zip

Sans `--zip` le script écrit seulement le manifeste et affiche le
décompte : rien n'est copié. `--zip` produit l'archive à téléverser dans
le notebook.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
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

CLASSE = "Autre___hors_perimetre"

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

# Groupe de mesure du manioc, tel que le notebook le cherche.
GROUPE_MANIOC = "manioc"
GROUPE_MANIOC_INCERTAIN = "manioc-incertain"


def slug(texte: str) -> str:
    """Nom de dossier sûr : minuscules, un tiret pour tout le reste.

    Les cultures de `field_labels.csv` ont été saisies à la main et
    contiennent des barres obliques, des parenthèses non fermées et des
    espaces (`"Oignon / ciboule"`, `"Ornemental/aromatique (Plectranthus"`).
    Utilisées telles quelles comme noms de dossier, elles créeraient une
    arborescence involontaire ou casseraient l'archive.
    """
    return re.sub(r"[^a-z0-9]+", "-", texte.strip().lower()).strip("-") or "inconnu"


def groupe_culture(crop: str) -> str:
    """Groupe de mesure dérivé de la culture observée.

    `field_labels.csv` écrit le manioc de cinq façons : `Manioc`,
    `Manioc (jeune plant)`, `Manioc (jeune)`, `Manioc (jeune) / Cleome
    (a confirmer)` et `Mixte (laitue + manioc)`. Un slug par libellé
    produirait cinq dossiers de une à douze photos, et « le taux de rejet
    sur le manioc » n'aurait plus de référent.

    Les deux derniers libellés ne sont pas du manioc pur : l'un hésite avec
    une autre plante, l'autre montre deux cultures dans le cadre. Ils vont
    dans un groupe séparé. Les compter avec le manioc pur fausserait la
    mesure dans un sens qu'on ne saurait pas estimer — et sur un effectif
    aussi petit, deux photos déplacent le résultat de plus de dix points.
    """
    c = crop.strip().lower()
    if c.startswith("manioc") and "confirmer" not in c:
        return GROUPE_MANIOC
    if "manioc" in c:
        return GROUPE_MANIOC_INCERTAIN
    if c.startswith("aucune"):
        # « Aucune (hors-sujet: animal) », « ... mollusque/ravageur », « ... debris ».
        # Aucune plante dans le cadre : c'est un cas de rejet légitime, et
        # il mérite son propre groupe pour ne pas être lu comme une culture.
        return "sans-plante"
    return slug(crop)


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
) -> list[dict[str, str]]:
    """Range les images par groupe de culture, en les redimensionnant.

    Les photos de terrain sortent des téléphones en pleine résolution : la
    centaine pèse plus de 200 Mo, ce qui rend le téléversement vers le
    notebook d'entraînement pénible pour rien. Le modèle est entraîné en
    224x224 : réduire le côté le plus long à 640 px conserve une marge
    confortable pour le recadrage et l'augmentation, tout en divisant le
    volume par plus de dix. `max_size = 0` conserve l'original.

    L'orientation EXIF est appliquée ici, exactement comme le fait
    l'application avant l'inférence : sans cela le corpus contiendrait des
    images couchées que l'app ne verra jamais.

    Retourne les entrées du manifeste, une par image réellement écrite.
    """
    entries: list[dict[str, str]] = []
    image_module = None
    ops_module = None
    if max_size > 0:
        from PIL import Image, ImageOps

        image_module, ops_module = Image, ImageOps

    for path, row in resolved:
        crop = (row.get("crop") or "?").strip()
        groupe = groupe_culture(crop)
        dossier = images_dir / groupe
        dossier.mkdir(parents=True, exist_ok=True)

        if max_size <= 0:
            cible = dossier / path.name
            shutil.copy2(path, cible)
        else:
            cible = dossier / f"{path.stem}.jpg"
            with image_module.open(path) as image:
                image = ops_module.exif_transpose(image)
                image = image.convert("RGB")
                image.thumbnail(
                    (max_size, max_size), image_module.Resampling.LANCZOS
                )
                image.save(cible, "JPEG", quality=90, optimize=True)

        entries.append(
            {
                "fichier": f"{CLASSE}/{groupe}/{cible.name}",
                "source": path.name,
                "culture": crop,
                "groupe": groupe,
            }
        )
    return entries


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
    by_group = Counter(groupe_culture(r.get("crop") or "?") for r in kept)
    missing: list[str] = []
    resolved: list[tuple[Path, dict[str, str]]] = []
    for row in kept:
        name = (row.get("image") or "").strip()
        path = resolve_photo(name)
        if path is None:
            missing.append(name)
        else:
            resolved.append((path, row))

    print(f"Photos étiquetées         : {len(rows)}")
    print(f"Retenues classe « autre » : {len(kept)}")
    print(f"Écartées                  : {sum(skipped.values())} {dict(skipped)}")
    print(f"Fichiers introuvables     : {len(missing)}")
    print()
    print("Groupes de culture (noms des sous-dossiers) :")
    for groupe, count in by_group.most_common():
        print(f"  {groupe:<24} {count:>3}")
    print()
    print("Libellés d'origine :")
    for crop, count in by_crop.most_common():
        print(f"  {crop:<46} {count:>3}  -> {groupe_culture(crop)}")

    if by_group.get(GROUPE_MANIOC, 0) == 0:
        print()
        print(
            "ATTENTION — aucune photo dans le groupe « manioc ». Le critère de "
            "résolution de ML-02 ne sera pas mesurable."
        )

    if missing:
        print()
        print("ATTENTION — images absentes de data/field_photos :")
        for name in missing:
            print(f"  {name}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if not args.zip:
        manifest = {
            "classe": CLASSE,
            "source": "data/field_photos + data/field_labels.csv",
            "critere": (
                "culture observee hors tomate/mais ; colonne in_app_catalog "
                "ignoree car perimee (elle marque encore le manioc comme supporte)"
            ),
            "rangement": "un sous-dossier par groupe de culture",
            "groupe_manioc": GROUPE_MANIOC,
            "total": len(resolved),
            "par_groupe": dict(by_group),
            "par_culture": dict(by_crop),
            "images": [],
            "manquantes": missing,
        }
        MANIFEST.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print()
        print(f"Manifeste écrit : {MANIFEST.relative_to(ROOT)}")
        print("Aucune image copiée (ajouter --zip pour produire l'archive).")
        return 0

    images_dir = OUT_DIR / CLASSE
    if images_dir.exists():
        shutil.rmtree(images_dir)
    images_dir.mkdir(parents=True)
    entries = export_images(resolved, images_dir, args.max_size)

    manifest = {
        "classe": CLASSE,
        "source": "data/field_photos + data/field_labels.csv",
        "critere": (
            "culture observee hors tomate/mais ; colonne in_app_catalog "
            "ignoree car perimee (elle marque encore le manioc comme supporte)"
        ),
        "rangement": "un sous-dossier par groupe de culture",
        "groupe_manioc": GROUPE_MANIOC,
        "total": len(entries),
        "par_groupe": dict(Counter(e["groupe"] for e in entries)),
        "par_culture": dict(by_crop),
        "images": entries,
        "manquantes": missing,
    }
    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print()
    print(f"Manifeste écrit : {MANIFEST.relative_to(ROOT)}")

    with zipfile.ZipFile(ARCHIVE, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(images_dir.rglob("*")):
            if path.is_file():
                archive.write(path, f"{CLASSE}/{path.relative_to(images_dir)}")
        archive.write(MANIFEST, "manifest.json")

    size_mo = ARCHIVE.stat().st_size / (1024 * 1024)
    print(f"Archive écrite  : {ARCHIVE.relative_to(ROOT)} ({size_mo:.1f} Mo)")
    print(f"Images copiées  : {len(entries)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Prépare un dossier de photos de terrain non étiquetées pour l'étiquetage.

Pourquoi ce script existe
-------------------------
La mesure du 10 décembre 2026 (ML-02) montre que la classe de rejet apprise
sur des feuilles de laboratoire ne refuse que 40 % des photos du Togo hors
périmètre. Il faut des photos de terrain, en nombre, et étiquetées au moins
par culture. Les photos brutes pèsent plusieurs centaines de Mo, mélangent
JPEG et HEIC, et sont rangées par lieu de collecte plutôt que par culture.

Ce que fait le script
---------------------
Sans option, il ne fait que décrire : nombre de photos par dossier, formats,
fichiers illisibles. Rien n'est écrit.

Avec `--zip`, il produit une archive légère :

- chaque photo est orientée selon son EXIF (comme l'application), convertie
  en JPEG et réduite à 640 px sur son plus grand côté ;
- l'arborescence d'origine est conservée : le nom du dossier (lieu, culture)
  est souvent la seule information disponible sur la photo ;
- les doublons exacts (même contenu, même après renommage par WhatsApp) ne
  sont gardés qu'une fois ;
- `manifeste.csv` relie chaque image réduite à son fichier d'origine et à son
  empreinte SHA-1, pour retrouver l'original et éviter qu'une même photo
  serve à la fois à l'entraînement et à la mesure.

Les fichiers HEIC demandent `pillow-heif` (`py -3.12 -m pip install pillow-heif`) ;
sans lui ils sont comptés et signalés, pas convertis.

Usage
-----
    py -3.12 ml/pipeline/14_preparer_photos_terrain.py "C:/chemin/Photos_Terrain"
    py -3.12 ml/pipeline/14_preparer_photos_terrain.py "C:/chemin/Photos_Terrain" --zip

L'archive est écrite dans `ml/datasets/` (ignoré par git) : elle ne part pas
dans le dépôt.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SORTIE = ROOT / "ml" / "datasets" / "photos_terrain_640.zip"
EXT_IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp"}
EXT_HEIC = {".heic", ".heif"}


def heic_disponible() -> bool:
    try:
        from pillow_heif import register_heif_opener
    except ImportError:
        return False
    register_heif_opener()
    return True


def lister(racine: Path) -> list[Path]:
    return sorted(p for p in racine.rglob("*")
                  if p.is_file() and p.suffix.lower() in EXT_IMAGES and not p.name.startswith("."))


def reduire(chemin: Path, taille: int) -> bytes:
    from PIL import Image, ImageOps

    with Image.open(chemin) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((taille, taille), Image.Resampling.LANCZOS)
        tampon = io.BytesIO()
        image.save(tampon, "JPEG", quality=88, optimize=True)
        return tampon.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dossier", help="racine du dossier de photos (entre guillemets s'il contient des espaces)")
    parser.add_argument("--zip", action="store_true", help="produire l'archive réduite")
    parser.add_argument("--taille", type=int, default=640, help="plus grand côté en pixels (défaut 640)")
    parser.add_argument("--sortie", default=str(SORTIE))
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    racine = Path(args.dossier)
    if not racine.is_dir():
        sys.exit(f"Dossier introuvable : {racine}")

    photos = lister(racine)
    par_dossier: dict[str, Counter] = defaultdict(Counter)
    for p in photos:
        par_dossier[str(p.parent.relative_to(racine)) or "."][p.suffix.lower()] += 1

    print(f"{len(photos)} photos dans {len(par_dossier)} dossier(s) sous {racine}")
    for dossier, formats in sorted(par_dossier.items()):
        detail = ", ".join(f"{n} {ext}" for ext, n in formats.most_common())
        print(f"  {sum(formats.values()):>5}  {dossier}   ({detail})")

    heic = [p for p in photos if p.suffix.lower() in EXT_HEIC]
    lire_heic = heic_disponible()
    if heic and not lire_heic:
        print(f"\n[!] {len(heic)} fichiers HEIC ne pourront pas être convertis sans pillow-heif :")
        print("    py -3.12 -m pip install pillow-heif")

    if not args.zip:
        print("\nAucun fichier écrit. Ajoutez --zip pour produire l'archive réduite.")
        return 0

    sortie = Path(args.sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    vus: dict[str, str] = {}
    lignes, echecs, doublons = [], [], 0
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_STORED) as archive:
        for i, p in enumerate(photos, 1):
            if p.suffix.lower() in EXT_HEIC and not lire_heic:
                echecs.append((p, "HEIC sans pillow-heif"))
                continue
            empreinte = hashlib.sha1(p.read_bytes()).hexdigest()
            relatif = p.relative_to(racine)
            if empreinte in vus:
                doublons += 1
                lignes.append({"image": "", "origine": str(relatif).replace("\\", "/"),
                               "dossier": str(relatif.parent).replace("\\", "/"),
                               "sha1": empreinte, "doublon_de": vus[empreinte]})
                continue
            try:
                contenu = reduire(p, args.taille)
            except Exception as exc:  # fichier corrompu ou format non pris en charge
                echecs.append((p, type(exc).__name__))
                continue
            nom = (relatif.parent / f"{relatif.stem}.jpg").as_posix()
            if nom in {l["image"] for l in lignes}:
                nom = (relatif.parent / f"{relatif.stem}_{empreinte[:6]}.jpg").as_posix()
            archive.writestr(f"photos/{nom}", contenu)
            vus[empreinte] = nom
            lignes.append({"image": nom, "origine": str(relatif).replace("\\", "/"),
                           "dossier": str(relatif.parent).replace("\\", "/"),
                           "sha1": empreinte, "doublon_de": ""})
            if i % 50 == 0:
                print(f"  {i}/{len(photos)}…")
        tampon = io.StringIO()
        writer = csv.DictWriter(tampon, fieldnames=["image", "origine", "dossier", "sha1", "doublon_de"])
        writer.writeheader()
        writer.writerows(lignes)
        archive.writestr("manifeste.csv", tampon.getvalue())

    gardees = sum(1 for l in lignes if l["image"])
    print(f"\nArchive : {sortie} ({sortie.stat().st_size / 1e6:.1f} Mo)")
    print(f"  {gardees} photos réduites, {doublons} doublons exacts écartés, {len(echecs)} échecs")
    for p, raison in echecs[:20]:
        print(f"    {p.relative_to(racine)} : {raison}")
    if len(echecs) > 20:
        print(f"    … et {len(echecs) - 20} autres")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

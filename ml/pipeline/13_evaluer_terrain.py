#!/usr/bin/env python3
"""Mesure un modèle sur les photos de terrain du Togo, culture par culture.

Pourquoi ce script existe
-------------------------
Le critère de ML-02 est le refus du manioc photographié au Togo, et ML-05
étend ce but à toute culture autre que la tomate et le maïs. Le notebook ne
peut mesurer cela que sur les deux ou trois photos de terrain tombées dans
son jeu de test. Ce script mesure TOUTES les photos de terrain que le modèle
n'a pas vues à l'entraînement, avec exactement le prétraitement et les règles
de l'application (`app_inference.py`, `diagnose.py`).

Il mesure aussi l'erreur inverse, que la classe de rejet rend possible : un
vrai maïs ou une vraie tomate photographiés au champ, refusés comme « culture
non reconnue ».

Photos vues à l'entraînement
----------------------------
Une photo de terrain qui a servi à l'entraînement ne dit rien du modèle. Si le
dossier du modèle contient `repartition.json` (produit par le notebook), les
photos de terrain qui y figurent en entraînement ou en validation sont
écartées automatiquement, et leur nombre est affiché. Sans ce fichier, le
script le signale : le résultat peut alors être optimiste.

Chaque libellé de culture passe par `taxonomie_cultures.py` : les photos de
statut « ambigu » ne sont pas comptées.

Usage
-----
    py -3.12 ml/pipeline/13_evaluer_terrain.py
    py -3.12 ml/pipeline/13_evaluer_terrain.py --modele C:/chemin/vers/tomate_mais
    py -3.12 ml/pipeline/13_evaluer_terrain.py --csv resultats_terrain.csv

Les règles de décision sont celles de `diagnose.py`, elles-mêmes vérifiées
contre `regles_application` du `config.json` du modèle.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ICI = Path(__file__).resolve().parent
ROOT = ICI.parents[1]
sys.path.insert(0, str(ICI))

from app_inference import TFLiteModel  # noqa: E402
from taxonomie_cultures import classer  # noqa: E402

_spec = importlib.util.spec_from_file_location("diagnose", ICI / "diagnose.py")
diagnose = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(diagnose)

CLASSE_REJET = diagnose.CLASSE_REJET
PREFIXE = {"Mais": "Corn", "Tomate": "Tomato"}
MARQUEUR_TERRAIN = "autre_terrain"


def intervalle(succes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalle de confiance à 95 % (Wilson) pour une proportion."""
    if n == 0:
        return float("nan"), float("nan")
    p = succes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    marge = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - marge, centre + marge


def photos_vues(dossier_modele: Path) -> set[str] | None:
    """Noms (sans extension) des photos de terrain vues à l'entraînement.

    `repartition.json` est à côté du modèle dans un export du notebook ; pour
    le modèle embarqué il est rangé dans `ml/models/<nom>/`, hors de l'APK.
    """
    candidats = [dossier_modele / "repartition.json",
                 ROOT / "ml" / "models" / dossier_modele.name / "repartition.json"]
    chemin = next((c for c in candidats if c.exists()), None)
    if chemin is None:
        return None
    print(f"Découpage d'entraînement lu dans : {chemin}")
    repartition = json.loads(chemin.read_text(encoding="utf-8"))
    vues = set()
    for partie in ("entrainement", "validation"):
        for c in repartition.get(partie, []):
            c = c.replace("\\", "/")
            if MARQUEUR_TERRAIN in c:
                vues.add(Path(c).stem)
    return vues


def resultat(culture, probs, labels) -> str:
    """Issue d'une photo, du point de vue de l'agriculteur."""
    v = diagnose.verdict(probs, labels)
    top = v["top1_label"]
    affiche = v["decision"][0] == "CORRESPONDANCE FORTE"
    if top == CLASSE_REJET:
        return "refus nomme"
    if not affiche:
        return "abstention"
    if culture.statut == "perimetre":
        return "bonne culture" if top.startswith(PREFIXE[culture.nom] + "___") else "mauvaise culture"
    return "faux diagnostic"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--modele", default=str(ROOT / "assets" / "models" / "tomate_mais"),
                        help="dossier contenant model.tflite, class_names.json, config.json")
    parser.add_argument("--etiquettes", default=str(ROOT / "data" / "field_labels.csv"))
    parser.add_argument("--photos", default=str(ROOT / "data" / "field_photos"))
    parser.add_argument("--csv", help="écrire le détail photo par photo dans ce fichier")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    dossier = Path(args.modele)
    etiquettes, photos = Path(args.etiquettes), Path(args.photos)
    for chemin in (dossier / "model.tflite", dossier / "class_names.json", etiquettes, photos):
        if not chemin.exists():
            sys.exit(f"Introuvable : {chemin}")

    diagnose._check_thresholds_against_config(str(dossier / "config.json"))
    modele = TFLiteModel(str(dossier / "model.tflite"), str(dossier / "class_names.json"))
    labels = modele.labels
    if CLASSE_REJET not in labels:
        print(f"[!] Ce modèle n'a pas de classe {CLASSE_REJET} : il ne peut refuser qu'en s'abstenant.")

    vues = photos_vues(dossier)
    if vues is None:
        print("[!] Pas de repartition.json à côté du modèle : impossible d'écarter les photos de terrain")
        print("    vues à l'entraînement. Si l'archive autre_terrain.zip a servi, le résultat est optimiste.")
        vues = set()

    with etiquettes.open(encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))

    issues: dict[tuple[str, str], Counter] = defaultdict(Counter)
    ecartees = Counter()
    faux = Counter()
    detail = []
    for ligne in lignes:
        culture = classer(ligne.get("crop") or "")
        nom = (ligne.get("image") or "").strip()
        if culture.statut == "ambigu":
            ecartees["ambigu"] += 1
            continue
        if Path(nom).stem in vues:
            ecartees["vue a l'entrainement"] += 1
            continue
        chemin = photos / nom
        if not chemin.is_file():
            candidats = list(photos.glob(f"{Path(nom).stem}.*"))
            if not candidats:
                ecartees["fichier introuvable"] += 1
                continue
            chemin = candidats[0]
        probs = modele.infer(str(chemin))
        issue = resultat(culture, probs, labels)
        cle = (culture.statut, culture.groupe if culture.statut == "autre" else culture.nom)
        issues[cle][issue] += 1
        k = int(np.argmax(probs))
        if issue in ("faux diagnostic", "mauvaise culture"):
            faux[f"{cle[1]} -> {labels[k]}"] += 1
        detail.append({"image": nom, "libelle": ligne.get("crop", ""), "culture": culture.nom,
                       "statut": culture.statut, "groupe": culture.groupe, "issue": issue,
                       "prediction": labels[k], "confiance": round(float(probs[k]), 3)})

    print()
    print(f"Modèle : {dossier}")
    print(f"Photos mesurées : {len(detail)} ; écartées : {dict(ecartees) or 0}")

    print()
    print("HORS PÉRIMÈTRE — le bon comportement est de refuser")
    print(f"  {'groupe':<26} {'photos':>6} {'refus nommé':>12} {'abstention':>11} {'FAUX DIAGNOSTIC':>16}")
    tot = Counter()
    for (statut, groupe), c in sorted(issues.items()):
        if statut != "autre":
            continue
        n = sum(c.values())
        tot.update(c)
        print(f"  {groupe:<26} {n:>6} {c['refus nomme']:>12} {c['abstention']:>11} {c['faux diagnostic']:>16}")
    n_hors = sum(tot.values())
    if n_hors:
        refus = tot["refus nomme"] + tot["abstention"]
        b, h = intervalle(refus, n_hors)
        print(f"  {'total':<26} {n_hors:>6} {tot['refus nomme']:>12} {tot['abstention']:>11} {tot['faux diagnostic']:>16}")
        print(f"  Refus : {refus}/{n_hors} ({refus / n_hors:.0%}, intervalle à 95 % : {b:.0%} à {h:.0%})")
    man = issues.get(("autre", "manioc"), Counter())
    n_man = sum(man.values())
    if n_man:
        r = man["refus nomme"] + man["abstention"]
        b, h = intervalle(r, n_man)
        print(f"  MANIOC (critère ML-02) : {r}/{n_man} refusées ({b:.0%} à {h:.0%})")
    else:
        print("  MANIOC (critère ML-02) : aucune photo mesurée.")

    print()
    print("DANS LE PÉRIMÈTRE — le bon comportement est de diagnostiquer la bonne culture")
    print(f"  {'culture':<26} {'photos':>6} {'bonne culture':>14} {'REFUS À TORT':>13} {'abstention':>11} {'mauvaise culture':>17}")
    for (statut, nom), c in sorted(issues.items()):
        if statut != "perimetre":
            continue
        n = sum(c.values())
        print(f"  {nom:<26} {n:>6} {c['bonne culture']:>14} {c['refus nomme']:>13} {c['abstention']:>11} {c['mauvaise culture']:>17}")
    print("  (La maladie elle-même n'est pas vérifiée ici : seulement la culture.)")

    if faux:
        print()
        print("Ce qui est annoncé à tort :")
        for e, n in faux.most_common(12):
            print(f"  {n:>3} x {e}")

    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(detail[0].keys()) if detail else ["image"])
            w.writeheader()
            w.writerows(detail)
        print()
        print(f"Détail écrit : {args.csv}")

    print()
    print("Rappel : ces photos sont peu nombreuses et ne viennent que de quelques champs.")
    print("Le verdict qui engage reste l'essai au champ, sur le téléphone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

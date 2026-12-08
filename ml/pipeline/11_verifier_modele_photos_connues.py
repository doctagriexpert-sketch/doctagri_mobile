#!/usr/bin/env python3
"""
11_verifier_modele_photos_connues.py
Vérifie le modèle de l'application sur des photos dont on connaît la bonne réponse.

Par Uriel Nguefack Yefou | YULCOM Technologies, revue P07 du 24 novembre 2026.

Le script utilise app_inference.py (même préparation des images et mêmes règles de décision
que l'application) et répond à trois questions :
  1. Le modèle trouve-t-il la bonne maladie plus souvent que le hasard ?
  2. Quelle confiance donne-t-il, même quand il a raison ?
  3. Combien de fois l'application afficherait-elle un diagnostic, et avec quelle exactitude ?

À lancer depuis ml/pipeline :

  # Option A : télécharge 4 photos par classe depuis le dépôt GitHub de PlantVillage (git nécessaire)
  python 11_verifier_modele_photos_connues.py --telecharger 4

  # Option B : un dossier avec un sous-dossier par classe (par exemple le dossier « valid »
  # du jeu Kaggle, ou le dossier « color » de PlantVillage)
  python 11_verifier_modele_photos_connues.py --images_dir /chemin/vers/le/dossier --par_classe 20

Les photos téléchargées vont dans ml/datasets/plantvillage_echantillon : ne les mettez pas dans Git.

Modèle par défaut : `assets/models/tomate_mais/`, le seul embarqué depuis le
8 décembre 2026. Il ne connaît que 14 classes (tomate et maïs) : les
sous-dossiers PlantVillage des autres cultures sont donc listés comme ignorés,
ce qui est le comportement attendu et non une erreur. Les chemins
`assets/models/plantvillage/model_int8.tflite` et `assets/models/labels.txt`
des versions précédentes ont été retirés du dépôt (docs/technical-debt.md,
ML-03).

Ce que ce script ne mesure pas : il ne présente au modèle que des photos de
classes qu'il connaît. Il ne dit donc rien du défaut ML-02 — la réponse
obligatoire du modèle sur une plante hors périmètre. Pour cela, lui donner un
dossier de cultures absentes du modèle et regarder combien de diagnostics il
affiche quand même.
"""

import argparse
import os
import random
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app_inference import IMAGE_EXTS, TFLiteModel, normalized_entropy  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MODELE = ROOT / "assets" / "models" / "tomate_mais" / "model.tflite"
LABELS = ROOT / "assets" / "models" / "tomate_mais" / "class_names.json"
ECHANTILLON = ROOT / "ml" / "datasets" / "plantvillage_echantillon"
DEPOT_PLANTVILLAGE = "https://github.com/spMohanty/PlantVillage-Dataset"

# Règles de l'application : les trois seuils de diagnosis_repository_impl.dart
# (shouldRequestValidation), également consignés dans
# assets/models/tomate_mais/config.json sous `regles_application`.
# MARGE_MIN valait 0,25 dans les versions précédentes de ce fichier alors que
# l'application utilise 0,1 : le script sous-estimait donc le nombre de
# diagnostics réellement affichés.
CONFIANCE_MIN = 0.50
ENTROPIE_MAX = 0.60
MARGE_MIN = 0.10
# La barrière « fond sans feuille » a été retirée : elle exigeait une classe
# `Background_without_leaves` absente du modèle actif, et l'application ne
# l'applique plus (docs/technical-debt.md, table rase du 8 décembre 2026).


def normaliser(nom: str) -> str:
    """« Corn_(maize)___Common_rust_ » et « Corn___Common_rust » donnent le même nom."""
    nom = re.sub(r"\([^)]*\)", "", nom)
    return re.sub(r"[^a-z0-9]+", "_", nom.lower()).strip("_")


def telecharger(par_classe: int) -> Path:
    """Récupère quelques photos par classe du dépôt PlantVillage, sans tout télécharger."""
    depot = ECHANTILLON / "depot"
    if not (depot / ".git").exists():
        ECHANTILLON.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "--depth", "1",
                        DEPOT_PLANTVILLAGE, str(depot)], check=True)
    fichiers = subprocess.run(["git", "-C", str(depot), "ls-tree", "-r", "--name-only", "HEAD"],
                              check=True, capture_output=True, text=True).stdout.splitlines()
    par_dossier = defaultdict(list)
    for f in fichiers:
        parties = f.split("/")
        if len(parties) == 4 and parties[:2] == ["raw", "color"]:
            par_dossier[parties[2]].append(f)
    hasard = random.Random(0)
    choix = [f for d in sorted(par_dossier) for f in hasard.sample(par_dossier[d], min(par_classe, len(par_dossier[d])))]
    subprocess.run(["git", "-C", str(depot), "sparse-checkout", "set", "--no-cone", "--stdin"],
                   input="".join("/" + f + "\n" for f in choix), text=True, check=True)
    subprocess.run(["git", "-C", str(depot), "checkout", "-q", "HEAD"], check=True)
    print(f"[+] {len(choix)} photos PlantVillage ({len(par_dossier)} classes) dans {depot / 'raw' / 'color'}")
    return depot / "raw" / "color"


def main():
    parser = argparse.ArgumentParser(description="Vérifie le modèle sur des photos dont on connaît la réponse.")
    parser.add_argument("--images_dir", help="Dossier avec un sous-dossier par classe")
    parser.add_argument("--telecharger", type=int, metavar="N", help="Télécharge N photos par classe depuis PlantVillage")
    parser.add_argument("--par_classe", type=int, default=20, help="Nombre maximal de photos par classe")
    parser.add_argument("--modele", default=str(MODELE))
    parser.add_argument("--labels", default=str(LABELS))
    args = parser.parse_args()

    if args.telecharger:
        dossier = telecharger(args.telecharger)
    elif args.images_dir:
        dossier = Path(args.images_dir)
    else:
        parser.error("indiquez --images_dir ou --telecharger")

    modele = TFLiteModel(args.modele, args.labels)
    index_par_nom = {normaliser(l): i for i, l in enumerate(modele.labels)}
    print(f"[+] Modèle : {Path(args.modele).name}, {len(modele.labels)} classes, entrée {modele.input_size} px")

    photos, ignores = [], []
    for sous in sorted(p for p in dossier.iterdir() if p.is_dir()):
        attendu = index_par_nom.get(normaliser(sous.name))
        if attendu is None:
            ignores.append(sous.name)
            continue
        images = sorted(p for p in sous.iterdir() if p.suffix.lower() in IMAGE_EXTS)
        photos += [(p, attendu) for p in images[: args.par_classe]]
    if ignores:
        print(f"[!] Dossiers sans classe correspondante dans le modèle (ignorés) : {', '.join(ignores)}")
    if not photos:
        sys.exit("Aucune photo à tester.")

    justes, confiances, affichees, affichees_justes = 0, [], 0, 0
    classes_vues = {a for _, a in photos}
    for chemin, attendu in photos:
        p = modele.infer(str(chemin))
        ordre = np.argsort(-p)
        top1, top2 = int(ordre[0]), int(ordre[1])
        confiance, marge = float(p[top1]), float(p[top1] - p[top2])
        confiances.append(confiance)
        justes += top1 == attendu
        affiche = (confiance >= CONFIANCE_MIN and normalized_entropy(p) <= ENTROPIE_MAX
                   and marge >= MARGE_MIN)
        affichees += affiche
        affichees_justes += affiche and top1 == attendu

    n = len(photos)
    print()
    print(f"Photos testées : {n} ({len(classes_vues)} classes)")
    print(f"Bonne classe en premier : {justes}/{n} ({justes / n:.0%}). "
          f"Au hasard, on aurait environ {1 / len(classes_vues):.0%}.")
    print(f"Confiance du modèle : moyenne {np.mean(confiances):.2f}, maximum {np.max(confiances):.2f}")
    print(f"Diagnostics que l'application afficherait : {affichees}/{n}", end="")
    print(f", dont {affichees_justes} justes" if affichees else "")
    print()
    if justes / n < 0.5 and affichees == 0:
        print("Conclusion : le modèle ne reconnaît pas ces photos et ne répond sur aucune. Un « je ne sais pas »")
        print("sur le terrain ne prouve donc pas que les protections marchent.")
    elif justes / n < 0.5:
        print("Conclusion : le modèle ne reconnaît pas ces photos. Il ne doit pas être utilisé dans l'application.")
    else:
        print("Conclusion : le modèle reconnaît ces photos. Le résultat sur le terrain peut être interprété.")


if __name__ == "__main__":
    main()

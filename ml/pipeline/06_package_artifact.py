#!/usr/bin/env python3
"""
06_package_artifact.py
Package final artifact with metadata and signature.
Copies model to assets/models/ and creates registry entry.

--------------------------------------------------------------------------
CHAÎNE HISTORIQUE — NON REJOUABLE EN L'ÉTAT (constaté le 8 décembre 2026)

Les étapes 01 à 06 sont la chaîne de quantification INT8 qui a produit
l'ancien modèle manioc. Elle ne peut plus être rejouée depuis le dépôt :

  - `plant_disease_model.keras` (~395 Mo), son point de départ, est exclu
    par .gitignore et n'est pas hébergé ;
  - `assets/models/labels.txt`, son espace de labels, a été retiré du
    dépôt le 8 décembre 2026 (docs/technical-debt.md, ML-03) ;
  - son produit, `assets/models/model.tflite`, a été retiré aussi.

Le seul modèle embarqué aujourd'hui, `assets/models/tomate_mais/`, ne
vient PAS de cette chaîne : il est entraîné et exporté par
`ml/notebooks/doctagri_tomate_mais_notebook.ipynb` dans Google Colab, en
**float32 normalisé ImageNet**, et non en INT8. Les cibles chiffrées
citées dans ces scripts (< 3 Mo, > 92 %, < 50 ms) sont celles de l'ancien
modèle, pas des mesures du modèle actif — celles-ci sont dans
`assets/models/tomate_mais/config.json` et `rapport.md`.

Pour rejouer cette chaîne il faudrait : les poids `.keras` d'origine, un
fichier de labels dans leur ordre d'entraînement, et un jeu de test
étiqueté. Les scripts eux-mêmes restent génériques — ils prennent tous
leurs chemins en argument — donc utilisables sur un autre modèle.
--------------------------------------------------------------------------
"""

import os
import json
import hashlib
import shutil
from datetime import datetime


def package_artifact(
    model_path: str,
    labels_file: str,
    output_dir: str,
    assets_models_dir: str,
    version: str,
    accuracy: float,
    mean: list = None,
    std: list = None,
) -> str:
    print(f"[6/6] Packaging artifact...")
    print(f"  Model    : {model_path}")
    print(f"  Version  : {version}")
    print(f"  Accuracy : {accuracy}")
    print(f"  Assets   : {assets_models_dir}")

    _refuser_ancienne_disposition(assets_models_dir)

    if mean is None:
        mean = [123.675, 116.28, 103.53]
    if std is None:
        std = [58.395, 57.12, 57.375]

    with open(model_path, "rb") as f:
        model_bytes = f.read()
    sha256 = hashlib.sha256(model_bytes).hexdigest()

    dest_path = os.path.join(assets_models_dir, "model.tflite")
    os.makedirs(assets_models_dir, exist_ok=True)
    shutil.copy2(model_path, dest_path)

    with open(labels_file) as f:
        labels = [l.strip() for l in f if l.strip()]

    registry_entry = {
        "version": version,
        "filename": "model.tflite",
        "sha256": sha256,
        "accuracy": accuracy,
        "mean": mean,
        "std": std,
        "input_shape": [1, 224, 224, 3],
        "num_classes": len(labels),
        "labels": labels,
        "released_at": datetime.now().isoformat(),
        "min_app_version": "1.0.0",
    }

    registry_file = os.path.join(output_dir, "registry.json")
    # output_dir n'était pas créé : le script échouait sur FileNotFoundError
    # juste avant d'écrire le registre, après avoir déjà copié le modèle.
    os.makedirs(output_dir, exist_ok=True)
    registry = []
    if os.path.exists(registry_file):
        with open(registry_file) as f:
            registry = json.load(f)

    registry = [e for e in registry if e["version"] != version]
    registry.append(registry_entry)

    with open(registry_file, "w") as f:
        json.dump(registry, f, indent=2)

    print(f"  SUCCESS: {dest_path}")
    print(f"  SHA256  : {sha256[:16]}...")
    print(f"  Registry: {registry_file}")

    return registry_file



def _refuser_ancienne_disposition(assets_models_dir: str) -> None:
    """Empêche de recréer la disposition d'assets retirée le 8 décembre 2026.

    Cette fonction écrit `<assets_models_dir>/model.tflite` et un
    `registry.json`. C'est exactement ce que la table rase a retiré du dépôt
    (docs/technical-debt.md, ML-03) : un modèle à la racine de `assets/models/`
    et un registre que plus aucun code Dart ne lit. Écrire là ré-introduirait
    silencieusement le défaut.

    La convention actuelle est un dossier par modèle,
    `assets/models/<id>/{model.tflite, class_names.json, config.json,
    rapport.md}`, produit par le notebook Colab. Ce script ne sait pas écrire
    `config.json` ; il ne doit donc pas publier dans `assets/models/`.
    """
    chemin = os.path.abspath(assets_models_dir)
    if os.path.basename(chemin) == "models" and os.path.basename(
        os.path.dirname(chemin)
    ) == "assets":
        raise SystemExit(
            "REFUS : ce script écrirait "
            f"{os.path.join(assets_models_dir, 'model.tflite')} et un "
            "registry.json, la disposition retirée du dépôt le 8 décembre 2026 "
            "(docs/technical-debt.md, ML-03).\n"
            "La convention actuelle est un dossier par modèle, "
            "assets/models/<id>/ avec model.tflite, class_names.json, "
            "config.json et rapport.md, produit par "
            "ml/notebooks/doctagri_tomate_mais_notebook.ipynb.\n"
            "Pour empaqueter malgré tout un modèle hors de assets/, passer un "
            "--assets_models_dir qui n'est pas assets/models (par exemple "
            "ml/models/<id>)."
        )


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_path", required=True)
    parser.add_argument("--labels_file", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--assets_models_dir", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--accuracy", type=float, required=True)
    args = parser.parse_args()
    package_artifact(
        args.model_path,
        args.labels_file,
        args.output_dir,
        args.assets_models_dir,
        args.version,
        args.accuracy,
    )

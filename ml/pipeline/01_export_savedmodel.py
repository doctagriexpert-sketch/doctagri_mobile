#!/usr/bin/env python3
"""
01_export_savedmodel.py
Export Keras model to TensorFlow SavedModel format.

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
import sys

TF_VERSION = "2.15.0"
KERAS_VERSION = "2.15.0"


def export_savedmodel(model_path: str, output_dir: str) -> str:
    print(f"[1/6] Exporting to SavedModel format...")
    print(f"  Input : {model_path}")
    print(f"  Output: {output_dir}")
    print(f"  TensorFlow : {TF_VERSION}")
    print(f"  Keras      : {KERAS_VERSION}")

    try:
        import tensorflow as tf
        print(f"  Loaded TensorFlow: {tf.__version__}")
    except ImportError:
        print("ERROR: TensorFlow not installed. Run: pip install tensorflow==2.15.0")
        sys.exit(1)

    model = tf.keras.models.load_model(model_path, compile=False)
    model.export(output_dir)
    print(f"  SUCCESS: Exported to {output_dir}")
    return output_dir


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_path", required=True)
    parser.add_argument("--output_dir", required=True)
    args = parser.parse_args()
    export_savedmodel(args.model_path, args.output_dir)

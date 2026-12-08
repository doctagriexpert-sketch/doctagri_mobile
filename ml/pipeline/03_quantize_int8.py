#!/usr/bin/env python3
"""
03_quantize_int8.py
Quantize Float32 model to INT8 using representative dataset.
Target: < 3 MB, accuracy loss < 2%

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
import numpy as np


def quantize_int8(
    savedmodel_dir: str,
    representative_dataset_file: str,
    output_dir: str,
    model_name: str = "model_int8",
) -> str:
    print(f"[3/6] Quantizing to INT8...")
    print(f"  SavedModel  : {savedmodel_dir}")
    print(f"  Calib data  : {representative_dataset_file}")
    print(f"  Output dir  : {output_dir}")

    import tensorflow as tf

    dataset = np.load(representative_dataset_file)
    def representative_dataset_gen():
        for i in range(len(dataset)):
            yield [dataset[i].astype(np.float32)]

    converter = tf.lite.TFLiteConverter.from_saved_model(savedmodel_dir)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    converter.representative_dataset = representative_dataset_gen
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    converter.inference_input_type = tf.uint8
    converter.inference_output_type = tf.uint8

    tflite_model = converter.convert()
    output_file = os.path.join(output_dir, f"{model_name}.tflite")
    with open(output_file, "wb") as f:
        f.write(tflite_model)

    size_mb = os.path.getsize(output_file) / (1024 * 1024)
    print(f"  SUCCESS: {output_file} ({size_mb:.2f} MB)")

    if size_mb > 3.0:
        print(f"WARNING: Model size {size_mb:.2f} MB exceeds 3 MB target")

    return output_file


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--savedmodel_dir", required=True)
    parser.add_argument("--representative_dataset_file", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--model_name", default="model_int8")
    args = parser.parse_args()
    quantize_int8(
        args.savedmodel_dir,
        args.representative_dataset_file,
        args.output_dir,
        args.model_name,
    )

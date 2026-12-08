#!/usr/bin/env python3
"""
02_build_representative_dataset.py
Build a representative dataset for INT8 calibration.
Requires 500-1000 real leaf disease images.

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
from PIL import Image


def build_representative_dataset(
    source_dir: str,
    output_file: str,
    num_samples: int = 500,
    target_size: tuple = (224, 224),
) -> str:
    print(f"[2/6] Building representative dataset...")
    print(f"  Source dir : {source_dir}")
    print(f"  Output     : {output_file}")
    print(f"  Num samples: {num_samples}")
    print(f"  Target size: {target_size}")

    image_files = []
    for ext in ["*.jpg", "*.jpeg", "*.png", "*.webp"]:
        import glob
        image_files.extend(glob.glob(os.path.join(source_dir, "**", ext), recursive=True))

    if len(image_files) < num_samples:
        print(f"WARNING: Found {len(image_files)} images, need {num_samples}")
        print("  Using available images with repetition if needed")

    images = []
    for i in range(num_samples):
        img_path = image_files[i % len(image_files)]
        img = Image.open(img_path).convert("RGB").resize(target_size, Image.BILINEAR)
        img_array = np.array(img, dtype=np.uint8)
        images.append(img_array)

    dataset = np.stack(images)
    np.save(output_file, dataset)
    print(f"  SUCCESS: Saved {dataset.shape} to {output_file}")
    return output_file


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--source_dir", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--num_samples", type=int, default=500)
    args = parser.parse_args()
    build_representative_dataset(args.source_dir, args.output_file, args.num_samples)

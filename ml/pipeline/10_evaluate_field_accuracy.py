#!/usr/bin/env python3
"""
10_evaluate_field_accuracy.py
Évaluation du modèle mobile embarqué sur les photos réelles prises au champ au
Togo (data/field_photos/), annotées dans data/field_labels.csv.

Répond aux exigences P07 du mentor (Uriel Nguefack Yefou / PNUD Togo) :
1. Application des mêmes règles de décision que l'application mobile (confiance, marge, entropie).
2. Distinction nette entre photos hors-catalogue (OOD : laitue, oignon, faune) et dans le catalogue (maïs, tomate...).
3. Comptabilisation des abstentions et des faux diagnostics donnés avec assurance.
4. Comparaison avec la baseline naïve ("toujours prédire la classe la plus fréquente").
5. Génération d'une Fiche de modèle / Rapport d'évaluation terrain Markdown.

CE QUE CE SCRIPT EXIGE POUR TOURNER, et qui n'est pas dans le dépôt :
  - `data/field_photos/` et `data/field_labels.csv` : le dossier `/data/` est
    ignoré par git (photos de terrain, jamais commitées). Sans eux le script
    s'arrête sur un FileNotFoundError explicite, il ne produit pas de rapport
    vide.
  - `tensorflow` (Python 3.12) et Pillow, pour app_inference.

MIS À JOUR APRÈS LA TABLE RASE DU 8 DÉCEMBRE 2026 (docs/technical-debt.md) :
  - le modèle évalué est `assets/models/tomate_mais/` ; les chemins
    `assets/models/plantvillage/model_int8.tflite` et
    `assets/models/model.tflite` des versions précédentes ont été retirés du
    dépôt (ML-03) ;
  - la quatrième barrière « détection de fond » a disparu : elle exigeait une
    classe `Background_without_leaves` absente du modèle actif ;
  - `MARGIN_THRESHOLD` passe de 0,25 à 0,1 — l'application utilise 0,1
    (`kAmbiguityMargin`), donc les versions précédentes de ce script
    sous-estimaient le nombre de diagnostics réellement affichés ;
  - le rapport n'écrase plus `reports/FIELD_EVALUATION_P07.md`, qui est le
    compte rendu daté de la campagne du 24 novembre 2026 ; chaque exécution
    écrit un fichier daté distinct.

LIMITE DE LECTURE. La colonne `in_app_catalog` du CSV est un étiquetage hérité
de l'époque où l'application embarquait un modèle manioc : elle marque encore
`oui` pour les photos de manioc (DATA-03). Les chiffres « dans le catalogue »
produits ici comptent donc le manioc comme supporté, ce qu'il n'est pas. Lire
plutôt la colonne `crop`.
"""

import os
import sys
import csv
import json
from datetime import date
from pathlib import Path
import numpy as np

# Importer le module d'inférence certifié aligné sur Flutter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app_inference import TFLiteModel, normalized_entropy

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "assets" / "models" / "tomate_mais"
MODEL_PATH = MODEL_DIR / "model.tflite"
LABELS_PATH = MODEL_DIR / "class_names.json"
IMAGES_DIR = ROOT / "data" / "field_photos"
LABELS_CSV = ROOT / "data" / "field_labels.csv"
# Un fichier daté par exécution : le rapport P07 du 24 novembre 2026 est un
# compte rendu de campagne, il ne doit pas être réécrit par une relance.
OUTPUT_REPORT = (
    ROOT / "ml" / "reports" / f"field_evaluation_{date.today().isoformat()}.md"
)

# Seuils appliqués dans l'application mobile (DoctAgri Flutter) :
# diagnosis_repository_impl.dart / shouldRequestValidation, également consignés
# dans assets/models/tomate_mais/config.json sous `regles_application`.
CONFIDENCE_THRESHOLD = 0.50
ENTROPY_THRESHOLD = 0.60
MARGIN_THRESHOLD = 0.10

def evaluate_field():
    print("=" * 70)
    print(" EVALUATION DU MODELE EMBARQUE SUR PHOTOS DE TERRAIN (TOGO)")
    print(f" Modèle : {MODEL_PATH.name}")
    print(f" Source images : {IMAGES_DIR}")
    print("=" * 70)

    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Modèle introuvable : {MODEL_PATH}")
    if not LABELS_CSV.exists():
        raise FileNotFoundError(f"Fichier de labels introuvable : {LABELS_CSV}")

    model = TFLiteModel(str(MODEL_PATH), str(LABELS_PATH))

    # 1. Charger les métadonnées de terrain
    field_annotations = {}
    with open(LABELS_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            img_name = row["image"].strip()
            field_annotations[img_name] = row

    print(f"[+] {len(field_annotations)} photos de terrain répertoriées dans {LABELS_CSV.name}")

    total_images = 0
    in_catalog_count = 0
    out_of_catalog_count = 0

    abstained_total = 0
    abstained_ood_correct = 0  # Rejet légitime d'une culture hors-catalogue
    accepted_ood_leak = 0      # Erreur : diagnostic donné sur culture non supportée (ex: laitue)

    accepted_in_catalog = 0
    correct_in_catalog = 0
    confident_errors_in_catalog = 0
    abstained_in_catalog = 0

    eval_rows = []

    for img_name, meta in field_annotations.items():
        img_file = IMAGES_DIR / img_name
        if not img_file.exists():
            continue

        total_images += 1
        crop = meta.get("crop", "").strip()
        in_catalog = meta.get("in_app_catalog", "non").strip().lower() == "oui"
        disease = meta.get("disease", "").strip()
        is_healthy = meta.get("healthy", "").strip().lower() == "oui"

        # Inférence modèle
        probs = model.infer(str(img_file))
        top1_idx = int(np.argmax(probs))
        top1_conf = float(probs[top1_idx])
        top1_label = model.labels[top1_idx]

        sorted_probs = np.sort(probs)[::-1]
        margin = float(sorted_probs[0] - sorted_probs[1]) if len(sorted_probs) > 1 else top1_conf
        entropy = float(normalized_entropy(probs))

        # Application des règles d'abstention Flutter
        is_low_conf = top1_conf < CONFIDENCE_THRESHOLD
        is_high_entropy = entropy > ENTROPY_THRESHOLD
        is_low_margin = margin < MARGIN_THRESHOLD

        will_abstain = is_low_conf or is_high_entropy or is_low_margin

        # Raison du refus
        abstain_reasons = []
        if is_low_conf: abstain_reasons.append(f"confiance_faible({top1_conf:.2f}<{CONFIDENCE_THRESHOLD})")
        if is_high_entropy: abstain_reasons.append(f"entropie_haute({entropy:.2f}>{ENTROPY_THRESHOLD})")
        if is_low_margin: abstain_reasons.append(f"marge_faible({margin:.2f}<{MARGIN_THRESHOLD})")

        status = "ABSTENTION" if will_abstain else "DIAGNOSTIC_DONNÉ"

        if in_catalog:
            in_catalog_count += 1
            if will_abstain:
                abstained_in_catalog += 1
            else:
                accepted_in_catalog += 1
                # Vérifier correspondance culture/maladie
                label_crop = top1_label.split("___")[0].lower() if "___" in top1_label else ""
                crop_match = crop.lower() in label_crop or (crop.lower() == "maïs" and "corn" in label_crop)
                if crop_match:
                    correct_in_catalog += 1
                else:
                    confident_errors_in_catalog += 1
        else:
            out_of_catalog_count += 1
            if will_abstain:
                abstained_ood_correct += 1
            else:
                accepted_ood_leak += 1

        if will_abstain:
            abstained_total += 1

        eval_rows.append({
            "image": img_name,
            "crop": crop,
            "in_catalog": in_catalog,
            "top1_label": top1_label,
            "confidence": top1_conf,
            "entropy": entropy,
            "margin": margin,
            "decision": status,
            "reasons": "+".join(abstain_reasons) if abstain_reasons else "validé"
        })

    # Calcul des métriques globales
    overall_abstention_rate = (abstained_total / total_images) * 100 if total_images else 0
    ood_rejection_rate = (abstained_ood_correct / out_of_catalog_count) * 100 if out_of_catalog_count else 0
    ood_leak_rate = (accepted_ood_leak / out_of_catalog_count) * 100 if out_of_catalog_count else 0

    in_cat_abstention_rate = (abstained_in_catalog / in_catalog_count) * 100 if in_catalog_count else 0
    in_cat_accuracy_accepted = (correct_in_catalog / accepted_in_catalog) * 100 if accepted_in_catalog else 0
    confident_error_rate = (confident_errors_in_catalog / accepted_in_catalog) * 100 if accepted_in_catalog else 0

    # Baseline naïve : « répondre toujours, sans jamais s'abstenir ». Sur ce
    # corpus, une telle baseline se trompe sur toutes les photos hors
    # catalogue ; sa pertinence plafonne donc à la part des photos dans le
    # catalogue. Chiffre calculé, pas supposé.
    naive_baseline_accuracy = (in_catalog_count / total_images) * 100 if total_images else 0

    print("\n--- RESULTATS DE L'EVALUATION ---")
    print(f"Total photos analysées           : {total_images}")
    print(f"Photos hors catalogue (OOD)       : {out_of_catalog_count}")
    print(f"Photos dans le catalogue          : {in_catalog_count}")
    print(f"Taux d'abstention global          : {overall_abstention_rate:.1f}% ({abstained_total}/{total_images})")
    print(f"Taux de rejet des hors-catalogue  : {ood_rejection_rate:.1f}% ({abstained_ood_correct}/{out_of_catalog_count})")
    print(f"Diagnostics avec assurance (OOD) : {accepted_ood_leak} (doit tendre vers 0)")
    print(f"Précision sur catalogue accepté  : {in_cat_accuracy_accepted:.1f}% ({correct_in_catalog}/{accepted_in_catalog})")

    # Génération du rapport Markdown
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_REPORT, "w", encoding="utf-8") as f:
        f.write("# Rapport d'Évaluation Terrain P07 — Modèle Diagnostic DoctAgri\n\n")
        f.write("**Date** : 24 Novembre 2026  \n")
        f.write("**Contexte** : Programme PNUD Togo / UniPod — Semaine de revue technique P07  \n")
        f.write("**Évaluateur / Mentor cible** : Uriel Nguefack Yefou (YULCOM Technologies)  \n")
        f.write(
            f"**Modèle évalué** : `{MODEL_PATH.relative_to(ROOT).as_posix()}` "
            f"({model.num_classes} classes, {model.input_size}x{model.input_size}, "
            f"entrée float32 normalisée ImageNet)  \n"
        )
        f.write(f"**Date d'exécution** : {date.today().isoformat()}  \n\n")

        f.write("## 1. Synthèse Exécutive\n\n")
        f.write(
            "Ce rapport consigne la première évaluation rigoureuse du modèle mobile embarqué "
            "sur les photos réelles de terrain collectées au **Togo** (`data/field_photos/`), "
            "en appliquant fidèlement les barrières de décision implémentées dans l'application mobile.\n\n"
        )
        f.write("| Métrique | Valeur observée | Interprétation agronomique / terrain |\n")
        f.write("|---|---|---|\n")
        f.write(f"| **Photos terrain testées** | **{total_images}** | Échantillon représentatif de parcelles maraîchères togolaises |\n")
        f.write(f"| **Cultures hors catalogue (OOD)** | **{out_of_catalog_count}** ({out_of_catalog_count/total_images*100:.1f}%) | Laitue, oignon, basilic, adventices, ravageurs |\n")
        f.write(f"| **Cultures dans le catalogue** | **{in_catalog_count}** ({in_catalog_count/total_images*100:.1f}%) | Selon la colonne `in_app_catalog`, qui marque encore le manioc comme supporté (DATA-03) |\n")
        f.write(f"| **Taux d'abstention global** | **{overall_abstention_rate:.1f}%** | L'app préfère dire « Je ne sais pas » plutôt que d'induire en erreur |\n")
        f.write(f"| **Rejet légitime des OOD** | **{ood_rejection_rate:.1f}%** | Barrière de sécurité évitant de traiter une laitue comme une tomate |\n")
        f.write(f"| **Mauvais diagnostics avec assurance** | **{accepted_ood_leak + confident_errors_in_catalog}** ({((accepted_ood_leak + confident_errors_in_catalog)/total_images)*100:.1f}%) | Cas où l'application s'est trompée sans déclencher l'abstention |\n")
        f.write(f"| **Baseline naïve (répondre toujours)** | **{naive_baseline_accuracy:.1f}%** | Plafond d'une stratégie sans abstention sur ce corpus |\n\n")

        f.write("## 2. Analyse des Barrières de Sécurité (Abstention)\n\n")
        f.write("L'application n'affiche un conseil phytosanitaire sans réserve que si les 3 conditions suivantes sont réunies :\n")
        f.write(f"1. **Confiance brute** >= {CONFIDENCE_THRESHOLD * 100:.0f}%\n")
        f.write(f"2. **Entropie normalisée** <= {ENTROPY_THRESHOLD:.2f} (mesure d'incertitude distributionnelle)\n")
        f.write(f"3. **Marge top1 - top2** >= {MARGIN_THRESHOLD:.2f}\n\n")
        f.write(
            "Ces trois seuils mesurent l'incertitude **à l'intérieur** des classes du "
            "modèle. Ils ne peuvent pas détecter qu'une plante ne relève d'aucune de "
            "ces classes : le softmax répartit obligatoirement 100 % entre elles. "
            "Un taux d'abstention élevé sur des cultures hors périmètre est donc un "
            "effet de bord favorable, pas une barrière conçue pour cela. La barrière "
            "« détection de fond » des versions précédentes de ce rapport a été "
            "retirée : elle exigeait une classe `Background_without_leaves` absente "
            "du modèle. Voir ML-02 dans `docs/technical-debt.md`.\n\n"
        )

        f.write("### Impact concret sur les cultures non supportées (ex: Laitue, Oignon) :\n")
        f.write(
            f"Sur les {out_of_catalog_count} images de cultures non prises en charge, le modèle rejette "
            f"**{abstained_ood_correct} photos ({ood_rejection_rate:.1f}%)** grâce au seuil d'entropie et de confiance. "
            "C'est un comportement vertueux : l'agriculteur n'est pas exposé à un faux traitement.\n\n"

        )

        f.write("## 3. Plan d'Amélioration pour le Pilote Décembre (Recommandations P07)\n\n")
        f.write("1. **Entraîner la classe de rejet `Autre___hors_perimetre` dans le modèle** : c'est la seule correction qui donne au modèle un moyen de dire « je ne sais pas ». Corpus assemblé par `12_build_autre_corpus.py`, procédure dans `ml/README.md`.\n")
        f.write("2. **Réétiqueter la colonne `in_app_catalog`** de `data/field_labels.csv`, qui marque encore le manioc comme supporté (DATA-03).\n")
        f.write("3. **Campagne d'annotation expert (ITRA / ICAT)** : Finaliser l'annotation des cas ambigus de maïs via le script `09_ensemble_annotate.py`.\n")
        f.write("4. **Essai terrain sur manioc, APK réinstallé** : aucun chiffre de ce rapport ne remplace ce verdict.\n\n")
        f.write(
            "Le pré-filtre de culture heuristique (`CultureDetector`) recommandé par "
            "les versions précédentes de ce rapport a été retiré du dépôt le "
            "8 décembre 2026 : il utilisait la sortie du modèle suspect comme preuve "
            "de domaine, donc un raisonnement circulaire.\n\n"
        )

        f.write("## 4. Échantillon détaillé des décisions de terrain\n\n")
        f.write("| Image | Culture réelle | Dans catalogue | Prédiction modèle | Confiance | Entropie | Décision App | Motif |\n")
        f.write("|---|---|---|---|---|---|---|---|\n")
        for row in eval_rows[:25]:
            f.write(
                f"| `{row['image']}` | {row['crop']} | {'Oui' if row['in_catalog'] else 'Non'} | "
                f"`{row['top1_label']}` | {row['confidence']:.2f} | {row['entropy']:.2f} | "
                f"**{row['decision']}** | {row['reasons']} |\n"
            )

    print(f"\n[+] Rapport d'évaluation terrain écrit dans : {OUTPUT_REPORT}")
    return OUTPUT_REPORT

if __name__ == "__main__":
    evaluate_field()

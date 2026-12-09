#!/usr/bin/env python3
"""
diagnose.py
Rejoue le VERDICT de l'app Flutter sur une image, en local, sans device.

Réutilise app_inference.TFLiteModel (source unique alignée sur l'app) pour
l'inférence, puis applique le MÊME arbre de décision que
lib/features/diagnosis/data/repositories/diagnosis_repository_impl.dart.

Depuis la table rase du 8 décembre 2026 (voir docs/technical-debt.md), cet
arbre tient en une seule branche — un modèle, un résultat :

  1. Diagnostic
       + "validation recommandée" si  confiance < 0.5           (kConfidenceThreshold)
                                  OU  marge top1-top2 < 0.1     (kAmbiguityMargin)
                                  OU  entropie normalisée > 0.6 (kMaxEntropyForConfidentDiagnosis)

Ce qui a été retiré de ce script en même temps que du code Dart, et pourquoi :

  - rejet « fond sans feuille » (prob(Background) > 0.25 et top-1 ==
    `Background_without_leaves`) : exigeait une classe absente du modèle
    actif, donc code mort ;
  - filtre de culture (`kSupportedCultures` de `culture_detector.dart`) :
    toutes les classes du modèle actif sont déjà dans le périmètre, le filtre
    ne pouvait jamais déclencher.

ATTENTION — ce que ce script ne dit PAS. Le modèle embarqué ne connaît que la
tomate et le maïs. Sur n'importe quelle autre plante, son softmax répartit
quand même 100 % entre ses 14 classes : il annonce une maladie de tomate ou de
maïs. Un « DIAGNOSTIC FIABLE » affiché ici sur une feuille de manioc est donc
le défaut ML-02, pas un succès. Les trois seuils ci-dessus mesurent
l'incertitude À L'INTÉRIEUR des 14 classes, pas le fait que la plante n'en
relève pas.

Usage :
    py -3.12 ml/pipeline/diagnose.py chemin/vers/feuille_tomate.jpg

Dépendances : tensorflow (Python 3.12), Pillow, numpy.
"""

import argparse
import json
import os
import sys

import numpy as np

# app_inference.py vit dans le même dossier.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app_inference import TFLiteModel, normalized_entropy  # noqa: E402

# ── Constantes répliquées depuis le code Dart (source de vérité) ──
# diagnosis_repository_impl.dart
K_CONFIDENCE_THRESHOLD = 0.5
K_AMBIGUITY_MARGIN = 0.1
K_MAX_ENTROPY = 0.6

# Affichage FR (lisibilité uniquement, ne change pas la logique). Limité aux
# cultures que le modèle actif peut nommer : toute autre entrée ici serait une
# promesse que le modèle ne tient pas.
CULTURE_FR = {
    "Tomato": "Tomate",
    "Corn": "Maïs",
    "Autre": "Hors périmètre",
}

# Classe de rejet entraînée dans le modèle : quand elle sort en tête, aucune
# maladie n'est annoncée. La présenter comme une « correspondance forte »
# ferait lire un refus comme un diagnostic.
CLASSE_REJET = "Autre___hors_perimetre"

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODEL_DIR = os.path.join(REPO_ROOT, "assets", "models", "tomate_mais")
DEFAULT_MODEL = os.path.join(MODEL_DIR, "model.tflite")
DEFAULT_LABELS = os.path.join(MODEL_DIR, "class_names.json")
DEFAULT_CONFIG = os.path.join(MODEL_DIR, "config.json")


def extract_culture(label: str):
    """Préfixe de culture d'un label PlantVillage (`Corn___Common_rust` → `Corn`).

    Sert uniquement à l'affichage : aucune décision n'en dépend plus.
    """
    if "___" in label:
        prefix = label.split("___")[0].strip()
        return prefix or None
    return None


def verdict(probs: np.ndarray, labels: list) -> dict:
    order = np.argsort(probs)[::-1]
    top1_i, top2_i = int(order[0]), int(order[1])
    top1_label = labels[top1_i]
    top1_conf = float(probs[top1_i])
    margin = top1_conf - float(probs[top2_i])
    entropy = normalized_entropy(probs)

    # Arbre de décision (ordre identique à shouldRequestValidation).
    flags = []
    if top1_conf < K_CONFIDENCE_THRESHOLD:
        flags.append(f"confiance {top1_conf:.0%} < {K_CONFIDENCE_THRESHOLD:.0%}")
    if margin < K_AMBIGUITY_MARGIN:
        flags.append(f"marge {margin:.2f} < {K_AMBIGUITY_MARGIN}")
    if entropy > K_MAX_ENTROPY:
        flags.append(f"entropie {entropy:.2f} > {K_MAX_ENTROPY}")
    if top1_label == CLASSE_REJET:
        decision = ("REFUS — culture non reconnue",
                    "le modèle a choisi sa classe de rejet : aucune maladie annoncée"
                    + (f" ({' ; '.join(flags)})" if flags else ""))
    elif flags:
        decision = ("DIAGNOSTIC — validation recommandée", " ; ".join(flags))
    else:
        decision = ("CORRESPONDANCE FORTE", "les trois seuils internes sont au vert")

    return {
        "order": order,
        "top1_label": top1_label,
        "top1_conf": top1_conf,
        "margin": margin,
        "entropy": entropy,
        "decision": decision,
    }


def _check_thresholds_against_config(config_path: str) -> None:
    """Prévient si les seuils du modèle embarqué ne sont plus ceux codés ici.

    `config.json` est produit avec le modèle et porte `regles_application`. Un
    écart silencieux ferait mentir ce script sur le verdict de l'app.
    """
    if not os.path.exists(config_path):
        return
    try:
        with open(config_path, encoding="utf-8") as fh:
            rules = json.load(fh).get("regles_application", {})
    except (OSError, ValueError) as exc:
        print(f"[!] config.json illisible ({exc}) : seuils non vérifiés.")
        return
    attendus = {
        "kConfidenceThreshold": K_CONFIDENCE_THRESHOLD,
        "kAmbiguityMargin": K_AMBIGUITY_MARGIN,
        "kMaxEntropyForConfidentDiagnosis": K_MAX_ENTROPY,
    }
    for nom, ici in attendus.items():
        la_bas = rules.get(nom)
        if la_bas is not None and abs(float(la_bas) - ici) > 1e-9:
            print(
                f"[!] Seuil {nom} : {ici} dans ce script, {la_bas} dans "
                f"{os.path.basename(config_path)}. Le verdict affiché n'est "
                "plus celui de l'application."
            )


def main():
    parser = argparse.ArgumentParser(description="Rejoue le verdict de l'app DoctAgri sur une image.")
    parser.add_argument("image", help="Chemin de l'image à diagnostiquer")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--labels", default=DEFAULT_LABELS)
    parser.add_argument("--config", default=DEFAULT_CONFIG,
                        help="config.json du modèle, pour vérifier les seuils")
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--topk", type=int, default=5)
    args = parser.parse_args()

    # Console Windows (cp1252) : forcer l'UTF-8 pour éviter les crashs
    # d'encodage et afficher correctement les accents.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    if not os.path.exists(args.image):
        sys.exit(f"ERREUR: Image introuvable : {args.image}")
    if not os.path.exists(args.model):
        sys.exit(f"ERREUR: Modèle introuvable : {args.model}")

    _check_thresholds_against_config(args.config)

    model = TFLiteModel(args.model, args.labels, temperature=args.temperature)
    probs = model.infer(args.image)
    v = verdict(probs, model.labels)

    print()
    print(f"Image  : {args.image}")
    print(f"Modèle : {os.path.basename(args.model)} "
          f"({model.input_size}x{model.input_size}, {model.num_classes} classes)")
    print()
    print(f"Top-{args.topk} prédictions :")
    for rank, i in enumerate(v["order"][: args.topk], 1):
        lab = model.labels[int(i)]
        cult = extract_culture(lab)
        fr = CULTURE_FR.get(cult, cult or "?")
        print(f"  {rank}. {lab:<45} {probs[int(i)]:.1%}   [{fr}]")
    print()
    print(f"Signaux : confiance={v['top1_conf']:.1%}  "
          f"marge={v['margin']:.2f}  entropie={v['entropy']:.2f}")
    print()
    title, why = v["decision"]
    print(f"VERDICT APP : {title}")
    print(f"   ({why})")
    print()
    if CLASSE_REJET in model.labels:
        print("Rappel : le modèle ne diagnostique que la tomate et le maïs. Sa classe de")
        print("rejet ne refuse bien que ce qui ressemble à ses exemples : une plante ou")
        print("une photo d'un genre jamais vu peut encore recevoir une maladie — voir")
        print("ML-05 et ML-06 dans docs/technical-debt.md.")
    else:
        print("Rappel : le modèle ne connaît que la tomate et le maïs. Sur toute")
        print("autre plante il répond quand même l'une de ses classes — voir")
        print("ML-02 dans docs/technical-debt.md.")
    print()


if __name__ == "__main__":
    main()

---
name: doctagri-ml
description: Modifier ou évaluer le modèle, le prétraitement et les règles d'incertitude de DoctAgri avec vérification de parité Python et Flutter.
---

# Modifier le diagnostic IA

Lire `ml/README.md`, `assets/models/tomate_mais/config.json`, `lib/core/ml/`,
`lib/features/diagnosis/data/repositories/diagnosis_repository_impl.dart` et
`ml/pipeline/app_inference.py` avant de modifier les transformations.

- **Un seul modèle est embarqué** : `assets/models/tomate_mais/`, 15 classes :
  14 de tomate et de maïs, plus la classe de rejet `Autre___hors_perimetre`. Il n'y a plus de modèle manioc, plus de modèle à 39 classes,
  plus de registre, plus de fusion multi-modèles, plus de détecteur de culture
  et plus de rejet « fond sans feuille ». Table rase du 8 décembre 2026 :
  `docs/technical-debt.md`, section « Diagnostic hors-domaine ».
- Lire les types et dimensions réels des tenseurs dans le modèle : ne rien
  supposer. Le modèle actif attend du **float32 normalisé ImageNet**, pas de
  l'uint8 brut. Un prétraitement uint8 ne lève aucune erreur : il rend
  simplement le diagnostic faux.
- Sa sortie inclut déjà un softmax : la recalibrer par
  `temperatureScaleProbabilities`, jamais par un second softmax. Si le modèle
  change, renseigner `outputsProbabilities` ; `looksLikeProbabilities` est le
  filet, pas la règle.
- **Le refus vient de la classe de rejet, et il est partiel.** Quand
  `Autre___hors_perimetre` sort en tête, c'est un refus : l'application ne
  montre ni maladie, ni confiance, ni traitement (`DiagnosisResult.isOutOfScope`).
  Cette classe ne refuse bien que ce qui ressemble à ses exemples (ML-05) ; une
  image sans feuille reçoit encore une maladie (ML-06). Aucun seuil de
  confiance, de marge ou d'entropie ne corrige un défaut hors-domaine — ces
  trois seuils mesurent l'incertitude À L'INTÉRIEUR du périmètre. Ne pas
  proposer un réglage de seuil : enrichir la classe de rejet, puis mesurer avec
  `ml/pipeline/13_evaluer_terrain.py`.
- Avant d'embarquer un modèle, vérifier que chaque classe de `class_names.json`
  a sa fiche dans `assets/data/diseases_knowledge.json` et que toutes les fiches
  se chargent (`test/unit/features/diagnosis/rejection_class_test.dart`).
- Distinguer confiance du modèle et probabilité empirique de justesse. Un seuil
  non calibré doit rester décrit comme tel. `diagnostic_sur_autres_cultures` et
  `devine_avec_les_bords_seuls` du `rapport.md` sont à citer avec l'exactitude,
  jamais à taire.
- Tester ambiguïté, faible confiance et entropie haute sur les fonctions de
  production. Ne pas réécrire de tests pour un détecteur de culture ou un rejet
  de fond : ce code a été retiré volontairement.
- Si les transformations changent, vérifier la parité sur les mêmes images entre
  Python (`ml/pipeline/app_inference.py`, `ml/pipeline/diagnose.py`) et Flutter.
  Si le modèle ou un seuil change, enregistrer corpus, version, métriques par
  culture et coût d'abstention. Sans corpus étiqueté, annoncer la limite ; ne
  pas convertir une observation en promesse de précision.

Exécuter les tests de `test/unit/core/ml/` et `test/unit/features/diagnosis/`,
puis `python scripts/quality.py python`. Une compilation seule ne valide pas un
diagnostic, et aucun résultat de notebook ne remplace un essai sur manioc avec
l'APK réinstallé. Ne pas envoyer les photos de terrain à un fournisseur externe
pour étiquetage sans que cette utilisation soit autorisée.

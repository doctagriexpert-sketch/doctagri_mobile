# DoctAgri ML Pipeline

## Overview

Ce dossier contient les outils ML du projet. Deux ensembles cohabitent, et il
faut les distinguer avant de lancer quoi que ce soit.

**Le modèle embarqué aujourd'hui**, `assets/models/tomate_mais/`, est entraîné
et exporté par `ml/notebooks/doctagri_tomate_mais_notebook.ipynb` dans Google
Colab : **15 classes (14 de tomate et de maïs, plus la classe de rejet
`Autre___hors_perimetre`), entrée float32 normalisée ImageNet**. Sa source de vérité
est `assets/models/tomate_mais/config.json`. Il ne passe par aucune des étapes
01 à 06.

**Les étapes 01 à 06** sont la chaîne de quantification INT8 qui a produit
l'ancien modèle manioc. Elle n'est plus rejouable depuis le dépôt (voir
ci-dessous) et les cibles `make` correspondantes refusent de s'exécuter.

## Étapes 01 à 06 — chaîne historique, non rejouable en l'état

| Step | Script | Purpose |
|------|--------|---------|
| 1 | `01_export_savedmodel.py` | Export Keras model to TensorFlow SavedModel |
| 2 | `02_build_representative_dataset.py` | Build INT8 calibration dataset (500+ images) |
| 3 | `03_quantize_int8.py` | Quantize Float32 → Int8 with per-channel |
| 4 | `04_validate_accuracy.py` | Validate accuracy on hold-out test set |
| 5 | `05_benchmark_device.py` | Benchmark latency on reference devices |
| 6 | `06_package_artifact.py` | Package with metadata + SHA256 + registry |

Trois fichiers manquent et aucun n'est dans le dépôt :

- `plant_disease_model.keras` (~395 Mo), le point de départ, exclu par
  `.gitignore` et non hébergé ;
- `assets/models/labels.txt`, l'espace de labels, retiré du dépôt le
  8 décembre 2026 (`docs/technical-debt.md`, ML-03) ;
- un jeu de test étiqueté pour l'étape 4.

Les scripts eux-mêmes restent génériques — ils prennent tous leurs chemins en
argument — donc utilisables sur un autre modèle. `06_package_artifact.py`
refuse en revanche d'écrire dans `assets/models/` : il y recréerait
`model.tflite` à la racine et un `registry.json`, la disposition que la table
rase a retirée. La convention actuelle est un dossier par modèle,
`assets/models/<id>/` avec `model.tflite`, `class_names.json`, `config.json` et
`rapport.md`.

Les cibles chiffrées citées dans ces scripts (< 3 Mo, > 92 %, < 50 ms) sont
celles de l'ancien modèle. Les mesures du modèle actif sont dans
`assets/models/tomate_mais/config.json` et `rapport.md`.

### Analysis tools (no labels required)

| Script | Purpose |
|--------|---------|
| `07_field_domain_analysis.py` | Unsupervised lab→field domain-shift analysis: compares model output distributions (confidence/entropy/margin) on field vs lab images, quantifies the gap (KS distance), recommends abstention thresholds. No ground-truth labels needed. |
| `08_vlm_label.py` | VLM-assisted labeling of unlabeled field photos (Claude vision). Proposes crop + disease + severity + photo quality, grounded in the app's taxonomy (cultures dérivées des `config.json` des modèles embarqués + base de connaissances ; `assets/models/registry.json` a été retiré) ; outputs a resumable CSV a non-expert verifies. `--validate_dir` first measures VLM reliability against a labeled set (PlantVillage) before trusting it. Needs `pip install anthropic` + `ANTHROPIC_API_KEY`. |
| `09_ensemble_annotate.py` | Multi-model committee annotation (Ensemble Consensus) focused on Tomato & Maize. Combines `Tomate_Mais_TFLite` (`assets/models/tomate_mais/model.tflite`, 14 classes), 5 Hugging Face vision models (ViT Tomato, ResNet-50 Tomato, ResNet-18 PlantVillage, MobileNetV2 PlantVillage, ConvNeXt-Tiny PlantVillage), and optional VLM (`08_vlm_label.py`) — old `model_int8.tflite` and `Cassava_FP16` retired. Le votant Keras MobileNetV2 (`--use_keras`) exige deux fichiers absents du dépôt : les poids `.keras` et la liste **ordonnée** de ses 38 classes, à passer par `--keras_labels` ; cet ordre venait de `assets/models/plantvillage/class_names.json`, retiré, et n'est pas reconstructible ici. Governed by 3 safety barriers: unified canonical taxonomy, calibrated temperature scaling, and domain-shift/OOD rejection. Produces an actionable CSV triaged into `AUTO_APPROVED`, `NEEDS_HUMAN_REVIEW`, and `REJECTED_UNUSABLE`. |
| `10_evaluate_field_accuracy.py` | Évaluation du modèle mobile embarqué sur les photos de terrain réelles (Togo). Applique les **3** barrières d'abstention de l'application (confiance, entropie, marge) ; la quatrième, « fond sans feuille », a été retirée avec la classe `Background_without_leaves`. Écrit un rapport daté par exécution et ne surcharge plus [FIELD_EVALUATION_P07.md](reports/FIELD_EVALUATION_P07.md), qui est le compte rendu du 24 novembre 2026. Exige `data/field_photos/` et `data/field_labels.csv`, absents du dépôt (`/data/` est ignoré par git). |
| `11_verifier_modele_photos_connues.py` | Vérifie un modèle TFLite via `app_inference.py` sur des photos PlantVillage étiquetées (`--telecharger N` ou `--images_dir`) pour mesurer l'exactitude réelle, la confiance et le taux de diagnostics affichés par l'application. |

### Shared module — `app_inference.py`

`app_inference.py` is the **single source of truth** for pre/post-processing,
aligned with the Flutter app. Scripts 04 and 07 import it. Do NOT reimplement
preprocessing inline — that reopens the validation↔production drift bug.

## Usage

Les commandes ci-dessous portent sur le modèle embarqué actuel et sur les
outils d'analyse. Les étapes 01 à 06 ne figurent pas ici : elles ne sont pas
rejouables en l'état, voir la section précédente.

```bash
cd ml/pipeline

# Rejouer le verdict de l'application sur une image, sans telephone
python diagnose.py /chemin/vers/feuille.jpg

# Verifier le modele sur des photos dont on connait la reponse
python 11_verifier_modele_photos_connues.py --telecharger 4

# Mesurer le decalage labo -> terrain (aucune etiquette requise)
python 07_field_domain_analysis.py \
    --model_path ../../assets/models/tomate_mais/model.tflite \
    --labels_file ../../assets/models/tomate_mais/class_names.json \
    --field_dir ../../data/field_photos

# Annotation par comite des photos de terrain
make annotate-ensemble

# Evaluation du modele embarque sur les photos de terrain
make evaluate-field
```

Les trois dernières exigent `data/`, ignoré par git : sans ces fichiers les
scripts s'arrêtent avec un message qui nomme ce qui manque.

## Makefile Targets

```bash
make help              # Cibles disponibles et etat de chacune
make annotate-ensemble # Annotation par comite (09)
make evaluate-field    # Evaluation terrain (10)
```

Les cibles `export`, `quantize`, `validate`, `benchmark`, `package` et `all`
appartiennent à la chaîne INT8 historique : elles refusent de s'exécuter et
affichent la liste des fichiers manquants.

## Métadonnées du modèle embarqué

Source de vérité : `assets/models/tomate_mais/config.json`. Ne pas recopier ces
valeurs ailleurs — les lire dans le fichier.

| Champ | Valeur |
|-------|--------|
| Modèle de départ | MobileNetV3Large (ImageNet) |
| Forme d'entrée | [1, 224, 224, 3] |
| Type d'entrée | **float32**, pixels RGB normalisés ImageNet |
| Sortie | une probabilité par classe, softmax inclus |
| Version | `tomate-mais-2026-12-11-731e20fa`, embarquée le 11 décembre 2026 |
| Entraînement | `15_entrainer_local.py` (notebook exécuté tel quel, CPU, TensorFlow 2.22) ; classe de rejet : 2 280 photos PlantVillage + 7 460 photos de champ iNaturalist (CC0, CC-BY, CC-BY-SA, attribution dans `ml/models/tomate_mais/`) |
| Classes | 15 (4 maïs, 10 tomate, 1 classe de rejet) |
| Taille du `.tflite` | 6,1 Mo |
| Exactitude, tomate et maïs seuls | 96,9 % (2 487 photos ; 97,1 % pour le modèle du 10 décembre) |
| Diagnostic sur d'autres cultures | **0,112** — contre 0,128 le 10 décembre et 0,885 sans classe de rejet ; objectif < 0,10 non atteint |
| Photos de champ publiques jamais vues | 1 123 refusées sur 1 125 ; le modèle du 10 décembre en refuse 34 % (mêmes photos). Sources proches de l'entraînement : score optimiste |
| Devine avec les bords seuls | 0,699 |
| Photos du Togo hors périmètre | **75 refusées sur 75**, manioc 15 sur 15 (le modèle du 10 décembre : 40 %) |
| Photos du Togo de maïs | **0 sur 4 diagnostiquées : toutes refusées** |
| Feuilles de tomate et maïs en conditions réelles (851, PlantDoc) | bonne maladie 10 %, mauvaise maladie 16 %, refus 73 % (10 décembre : 24 %, 51 %, 20 %) — ML-07 |

Les deux dernières lignes sont les plus importantes à lire : l'exactitude de
96,8 % est mesurée sur des photos de laboratoire à fond uniforme, et le modèle
retrouve déjà la classe dans 68 % des cas en ne regardant que les bords de
l'image.

## Prétraitement — dépend du dtype d'ENTRÉE du modèle

:warning: Lire le dtype d'entrée dans le modèle ; ne pas le supposer. Le seul
modèle embarqué aujourd'hui, `assets/models/tomate_mais/model.tflite`, est en
**float32** : il attend des pixels normalisés ImageNet, exactement comme
`preprocessImage` dans `diagnosis_repository_impl.dart`. Les modèles cassava et
plantvillage, quantifiés en entier et attendant du uint8 brut 0-255, ont été
retirés du dépôt (voir `docs/technical-debt.md`, ML-03) : les instructions
« uint8 brut » des versions précédentes de ce fichier ne s'appliquent plus au
modèle actif.

```python
# Redimensionnement : bilinéaire, à la taille lue dans le modèle (jamais codée en dur)
# entrée float32 (tomate_mais) : pixel = (pixel - mean) / std
# entrée uint8 (modèles retirés) : pixels bruts 0-255, sans normalisation
mean = [123.675, 116.28, 103.53]
std  = [58.395, 57.12, 57.375]
```

## Sortie — le modèle sort des PROBABILITÉS, pas des logits

:warning: Le modèle embarqué inclut un softmax final : sa sortie somme déjà
à ~1. Lui appliquer `softmax` une seconde fois est un **double softmax** qui
écrase la confiance (99 % devient ~17 % sur les 14 classes du modèle actif,
~7 % sur 39 classes). Côté application,
`looksLikeProbabilities` détecte le cas et ne re-softmax pas ; côté Python,
`app_inference.to_probabilities` gère les deux cas.

```python
# sortie float32 (tomate_mais) : c'est DÉJÀ une probabilité
probs = raw / raw.sum()                   # renormaliser, PAS de softmax
# sortie quantifiée : déquantifier d'abord, puis renormaliser
prob = (raw_uint8 - zero_point) * scale
probs = prob / prob.sum()
confidence = probs[argmax]
```

## Provenance du modèle embarqué

Il n'y a plus de registre. `assets/models/registry.json` et
`ml/models/registry.json` ont été retirés : un seul modèle est embarqué, et ses
métadonnées vivent avec lui dans `assets/models/tomate_mais/config.json`
(version, sha256, forme d'entrée, seuils applicatifs) et `rapport.md`
(résultats de test par classe).

Le découpage exact entraînement / validation / test de cet entraînement est
conservé dans `ml/models/tomate_mais/repartition.json` : 17 056 chemins
PlantVillage, 11 937 / 2 560 / 2 559, classe de rejet comprise. Aucune photo du
Togo n'y figure : toutes peuvent mesurer ce modèle sans biais avec
`ml/pipeline/13_evaluer_terrain.py`. Ce fichier n'est volontairement PAS dans
`assets/` — l'application n'en a aucun besoin et `pubspec.yaml` embarque le
dossier entier dans l'APK. Réutiliser ce découpage lors d'un réentraînement est
la seule façon de comparer honnêtement les résultats aux 96,8 % de la baseline :
avec un découpage retiré au hasard, des photos de la même feuille passent d'un
côté à l'autre et le score monte sans que le modèle soit meilleur.

## Entraîner la classe de rejet dans Google Colab

Le modèle embarqué ne connaît que la tomate et le maïs. Sur toute autre
plante son softmax répartit quand même 100 % entre ses classes, donc il
annonce une maladie qu'il n'a aucun moyen d'avoir vue. La correction est une
classe `Autre___hors_perimetre` entraînée dans le modèle. Voir
`docs/technical-debt.md`, ML-02.

### 1. Produire l'archive des photos de terrain

```
py -3.12 ml/pipeline/12_build_autre_corpus.py --zip
```

Écrit `ml/datasets/autre_terrain.zip` (environ 7 Mo et 80 photos le
8 décembre 2026). Les images sont rangées en sous-dossiers par groupe de
culture : c'est ce rangement qui permet de mesurer le refus culture par
culture, manioc compris. Le dossier `ml/datasets/` est ignoré par git —
l'archive ne part pas dans le dépôt.

Les libellés de `data/field_labels.csv` sont ramenés à un nom canonique par
`ml/pipeline/taxonomie_cultures.py` : tout ce qui est du maïs s'appelle
`Mais`, tout ce qui est de la tomate `Tomate`, quelle que soit l'écriture
(`Maïs`, `Mais (jeune)`, `Mais_jeune`...). Seules les photos hors périmètre
entrent dans l'archive ; un libellé qui hésite entre la tomate ou le maïs et
une autre plante en est exclu jusqu'à ce qu'un agronome tranche. Le script
affiche la correspondance appliquée à chaque libellé et signale les cultures
absentes de la taxonomie. `--ecrire-csv` écrit en plus
`data/field_labels_normalise.csv`, copie de l'original avec les colonnes
`culture` et `statut_perimetre` ; l'original n'est jamais réécrit.

### Mesurer un modèle sur les photos du Togo

```
py -3.12 ml/pipeline/13_evaluer_terrain.py --modele chemin/vers/tomate_mais
```

Passe chaque photo de `data/field_photos` dans le modèle, avec le
prétraitement et les règles de l'application, et donne culture par culture :
les photos hors périmètre refusées ou diagnostiquées à tort (manioc compris,
critère de ML-02), et les vrais maïs et tomates diagnostiqués, refusés à tort
ou confondus. Les photos vues à l'entraînement sont écartées d'après le
`repartition.json` du modèle. À lancer avant d'embarquer un modèle.

### Préparer de nouvelles photos de terrain pour l'étiquetage

```
py -3.12 ml/pipeline/14_preparer_photos_terrain.py "C:/chemin/Photos_Terrain"
py -3.12 ml/pipeline/14_preparer_photos_terrain.py "C:/chemin/Photos_Terrain" --zip
```

Sans option, décrit le dossier (photos par sous-dossier, formats, HEIC).
Avec `--zip`, écrit `ml/datasets/photos_terrain_640.zip` : photos orientées
selon l'EXIF, réduites à 640 px, arborescence conservée, doublons exacts
écartés, `manifeste.csv` reliant chaque image à son original. C'est l'archive
à faire étiqueter par culture avant de l'ajouter à `field_labels.csv`.

### Entraîner sans Colab, sur une machine sans GPU

```
python ml/pipeline/15_entrainer_local.py --dossier-travail /chemin/travail \
  --construire-zip-terrain ml/datasets/public_terrain/autre \
  --zip-terrain /chemin/travail/terrain_hors_perimetre.zip
```

Exécute les cellules de code du notebook **telles quelles**, dans l'ordre, et
n'injecte que les réglages passés en arguments (journalisés à côté des valeurs
du notebook). Il ne remplace pas le notebook : il l'exécute. Garde-fous en plus :
dossier de travail qui contiendrait `autre_terrain` ou `/manioc/` refusé (toutes
les photos seraient comptées comme du terrain ou du manioc), extraction périmée
purgée si l'archive change. Sur 4 CPU, environ 1 h 30 avec les réglages du
notebook (mesure du 11 décembre 2026). Exige un TensorFlow installé ; le
`.tflite` dépend alors de cette version de TensorFlow, pas de celle de Colab.

### 2. Téléverser dans Colab

| Fichier | Chemin attendu dans Colab | Obligatoire |
|---|---|---|
| `ml/datasets/autre_terrain.zip` | `/content/autre_terrain.zip` | oui |
| vos photos du Togo étiquetées | `/content/photos_togo.zip` | non (partie 9) |

Sans l'archive de terrain, le notebook s'arrête dès la cellule des imports
(réglage `EXIGER_TERRAIN`) : la classe de rejet n'aurait que des photos de
laboratoire sur fond uniforme, et le modèle apprendrait à refuser le fond
plutôt que la plante.

### 3. Exécuter

Exécution > Modifier le type d'exécution > GPU, puis les cellules dans
l'ordre. La cellule 2 porte tous les réglages ; les deux qui concernent la
classe de rejet sont `MAX_AUTRE_PAR_CLASSE` (photos gardées par culture
PlantVillage hors périmètre) et `PART_TERRAIN_CIBLE` (poids des photos de
terrain dans la classe, 25 % par défaut).

### 4. Lire le rapport avant d'embarquer quoi que ce soit

Le notebook produit `rapport.md` et `config.json`. Trois chiffres décident :

- **`diagnostic_sur_autres_cultures`** — part des cultures jamais vues sur
  lesquelles le modèle annonce quand même une maladie de tomate ou de maïs.
  Le modèle sans classe de rejet était à **0,885**, celui du 10 décembre 2026
  à **0,128**, celui du 11 décembre 2026 à **0,112**. C'est la mesure qui dit si le défaut est
  corrigé ; en dessous de 0,10 le rejet tient sur ce test.
- **`rejet_manioc_togo`** — photos de manioc refusées sur celles tombées au
  test. Effectif minuscule, intervalle de confiance très large : une
  indication, pas une mesure. Un mauvais résultat ici est un signal d'alerte
  sérieux ; un bon résultat ne prouve rien.
- **`exactitude`** et le tableau par classe — vérifier qu'ajouter la classe
  de rejet n'a pas dégradé le diagnostic sur la tomate et le maïs. La
  référence est 96,8 %.

Ne pas lire `exactitude` seule : elle inclut désormais une classe facile à
reconnaître, ce qui la tire vers le haut sans rien dire du rejet.

Aucun de ces chiffres ne démontre le fonctionnement au champ. Ils sont
mesurés sur des photos de laboratoire à fond uniforme, et le même rapport
indique qu'en ne regardant que les bords de l'image on devine déjà la classe
dans 68 % des cas. Le seul verdict est un essai sur le téléphone, sur du
manioc, après réinstallation de l'APK.

### 5. Embarquer

Remplacer le contenu de `assets/models/tomate_mais/` par les fichiers de
l'export, reporter `kConfidenceThreshold` si le notebook en propose un autre,
et déposer `repartition.json` dans `ml/models/tomate_mais/` et non dans
`assets/` — `pubspec.yaml` embarque le dossier `assets/models/tomate_mais/`
entier dans l'APK.

## Notebooks d'entraînement & Stockage des poids bruts

### 1. Notebooks (`ml/notebooks/`)
- `ml/notebooks/doctagri_tomate_mais_notebook.ipynb` : **notebook du modèle embarqué actuel**. Entraîne et exporte `assets/models/tomate_mais/` (15 classes dont la classe de rejet `Autre___hors_perimetre`, float32). Procédure détaillée plus haut, section « Entraîner la classe de rejet dans Google Colab ».
- `ml/notebooks/plantvillage_training_colab.ipynb` : notebook historique (MobileNetV2, 38 classes PlantVillage). A servi de baseline d'apprentissage ; son modèle n'est pas embarqué.

### 2. Poids bruts Keras (`plant_disease_model.keras`)
- **Poids** : ~395 Mo (Keras SavedModel / format `.keras`), produits par le notebook historique.
- **Politique de stockage GitHub** : GitHub refuse les fichiers supérieurs à 100 Mo (`GH001`). Le fichier `*.keras` est donc exclu par le `.gitignore`.
- **État réel** : ce fichier n'est hébergé nulle part aujourd'hui. Les chaînes qui en dépendent — étapes 01 à 06, votant Keras de `09_ensemble_annotate.py` — ne sont donc pas rejouables. S'il est retrouvé, l'héberger sur Hugging Face Hub, Google Drive ou GitHub Releases, et conserver avec lui la liste **ordonnée** de ses 38 classes : sans cet ordre les probabilités sont associées aux mauvaises classes.

## Démarche de modélisation : deux modèles, un seul embarqué

1. **Phase expérimentale (laboratoire)** :
   - Architecture MobileNetV2, 38 classes PlantVillage, format `.keras`, 395 Mo, dans `ml/notebooks/plantvillage_training_colab.ipynb`.
   - **Objectif** : maîtriser la chaîne d'apprentissage (augmentation, pondération des classes, convergence) et établir une baseline.
   - Ce modèle n'a jamais été embarqué. L'ancienne version de ce paragraphe affirmait qu'il était quantifié en INT8 vers `assets/models/plantvillage/model_int8.tflite` : ce fichier a été retiré du dépôt le 8 décembre 2026 (`docs/technical-debt.md`, ML-03) et le modèle embarqué ne vient pas de là.

2. **Modèle embarqué (terrain)** :
   - Le déploiement au champ impose un diagnostic **100 % hors-ligne** sur des smartphones d'entrée de gamme, interface en français, éwé et kabyè.
   - Le modèle retenu est `assets/models/tomate_mais/` (`tomate-mais-2026-12-11-731e20fa`) : MobileNetV3Large réentraîné sur les 14 classes tomate et maïs de PlantVillage plus une classe de rejet nourrie de photos de laboratoire et de 7 460 photos de champ publiques, **float32 normalisé ImageNet**, 6,1 Mo. Il n'est pas quantifié.
   - **Ce qui est mesuré** : 96,9 % d'exactitude sur la tomate et le maïs ; faux diagnostic sur des cultures de laboratoire jamais vues 0,112 ; 1 123 photos de champ publiques jamais vues refusées sur 1 125. **Ce qui n'est pas mesuré** : les photos du Togo, manioc compris. `resultats_togo` vaut `null`, et `devine_avec_les_bords_seuls = 0,699`.
   - Les gains d'ingénierie annoncés précédemment (« 98,7 % de réduction », « moins de 100 ms sur CPU mobile ») comparaient le `.keras` de laboratoire à un modèle qui n'est plus dans le dépôt. Aucune mesure de latence sur appareil n'est consignée à ce jour.

3. **Comité d'annotation multi-modèles** :
   - `ml/pipeline/09_ensemble_annotate.py` fait voter le modèle embarqué, cinq modèles Hugging Face et, en option, un VLM, pour préparer l'annotation des photos de terrain. Le votant `.keras` y est prévu mais non rejouable (voir ci-dessus).



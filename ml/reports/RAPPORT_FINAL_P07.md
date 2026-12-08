# Rapport final de remédiation P07 — DoctAgri

**Date** : 2 décembre 2026  
**Objet** : Suite aux remarques de la séance de mentorat P07 (modèle ML, évaluation, application mobile et citations des fiches phytosanitaires)

> **Document historique — compte rendu daté du 2 décembre 2026.** Note ajoutée
> le 8 décembre 2026.
>
> Ce rapport décrit l'état du projet à sa date. Il mentionne volontairement des
> fichiers qui n'existent plus : `assets/models/plantvillage/model_int8.tflite`
> et `assets/models/registry.json` ont été retirés du dépôt le 8 décembre 2026
> (`docs/technical-debt.md`, ML-03), et le pipeline de diagnostic a été ramené
> à un chemin unique. Ces mentions sont conservées : les réécrire effacerait la
> trace de ce qui a été fait et pourquoi.
>
> Un point de ce rapport a été démenti depuis. Les essais terrain du
> 7 décembre sur feuilles de manioc ont donné « Helminthosporiose du maïs » à
> 77 % de confiance avec le badge « Résultat fiable » : le nouveau modèle, à
> monde fermé sur 14 classes, ne peut structurellement pas s'abstenir sur une
> plante hors périmètre. Voir ML-02.

---

## 1. Synthèse des actions réalisées

| Chantier | Statut | Éléments principaux |
|---|---|---|
| Script de vérification sur photos connues | Fait | Ajout de `ml/pipeline/11_verifier_modele_photos_connues.py` et exclusion de `ml/datasets/` dans `.gitignore` |
| Notebook d'entraînement Tomate & Maïs | Fait | Ajout de `ml/notebooks/doctagri_tomate_mais_notebook.ipynb` et exécution sur Colab (rapport et modèle exportés) |
| Nettoyage de l'ancien modèle et du rapport P07 | Fait | Retrait de `PlantVillage_INT8` (`model_int8.tflite`) de `ml/pipeline/09_ensemble_annotate.py` ; retrait du « Niveau 3/4 » dans `ml/reports/FIELD_EVALUATION_P07.md` et `ml/pipeline/10_evaluate_field_accuracy.py` |
| Intégration mobile du nouveau modèle | Fait | Installation de `assets/models/tomate_mais/` (`model.tflite`, `class_names.json`, `config.json`, `rapport.md`), mise à jour de `model_manager.dart`, `registry.json` et `pubspec.yaml` |
| Correctifs applicatifs & parité | Fait | Correction de l'orientation EXIF (`image_preprocessor.dart` et `app_inference.py`) et correction du crash `float32` (`List<dynamic>` vs `List<double>`) dans `diagnosis_repository_impl.dart` |
| Sources et audit des fiches de conseil | Fait | Audit en ligne des 45 fiches de `assets/data/diseases_knowledge.json`, ajout de citations vérifiées avec URLs, corrections agronomiques et retrait des clés `ee`/`kab` |

---

## 2. Diagnostic de l'ancien modèle vs nouveau modèle (`11_verifier_modele_photos_connues.py`)

### 2.1 Avant — Ancien modèle multi-cultures (`assets/models/plantvillage/model_int8.tflite`)

Test exécuté via `ml/pipeline/11_verifier_modele_photos_connues.py --telecharger 4` (39 classes, entrée 160 px) :

- **Photos testées** : `152` (`38` classes PlantVillage)
- **Bonne classe en premier** : `4/152` (`3%`, niveau du hasard ~3 %)
- **Confiance du modèle** : moyenne `0.06`, maximum `0.11`
- **Diagnostics que l'application afficherait** : `0/152`

Ce test confirme que le `100 %` d'abstention observé sur le terrain venait du fait que l'ancien modèle produisait des sorties proches du hasard.

### 2.2 Après — Nouveau modèle Tomate & Maïs (`assets/models/tomate_mais/model.tflite`)

Test exécuté via `11_verifier_modele_photos_connues.py --telecharger 4 --modele ../../assets/models/tomate_mais/model.tflite --labels ../../assets/models/tomate_mais/class_names.json` (14 classes, entrée 224 px `float32`) :

```text
[+] 152 photos PlantVillage (38 classes) dans D:\doctagri\ml\datasets\plantvillage_echantillon\depot\raw\color
[+] Modèle : model.tflite, 14 classes, entrée 224 px
[!] Dossiers sans classe correspondante dans le modèle (ignorés) : Apple___Apple_scab, Apple___Black_rot, Apple___Cedar_apple_rust, Apple___healthy, Blueberry___healthy, Cherry_(including_sour)___healthy, Cherry_(including_sour)___Powdery_mildew, Grape___Black_rot, Grape___Esca_(Black_Measles), Grape___healthy, Grape___Leaf_blight_(Isariopsis_Leaf_Spot), Orange___Haunglongbing_(Citrus_greening), Peach___Bacterial_spot, Peach___healthy, Pepper,_bell___Bacterial_spot, Pepper,_bell___healthy, Potato___Early_blight, Potato___healthy, Potato___Late_blight, Raspberry___healthy, Soybean___healthy, Squash___Powdery_mildew, Strawberry___healthy, Strawberry___Leaf_scorch

Photos testées : 56 (14 classes)
Bonne classe en premier : 55/56 (98%). Au hasard, on aurait environ 7%.
Confiance du modèle : moyenne 0.96, maximum 1.00
Diagnostics que l'application afficherait : 55/56, dont 54 justes

Conclusion : le modèle reconnaît ces photos. Le résultat sur le terrain peut être interprété.
```

---

## 3. Résultats du modèle exporté (`assets/models/tomate_mais/rapport.md`)

- **Version** : `tomate-mais-2026-12-01-e5e88883` (`MobileNetV3Large` pré-entraîné ImageNet)
- **Empreinte SHA-256 (`model.tflite`)** : `e5e888836c02491c5af0e7a6063779ccfcb3d0752c08f32ef4797a36d094d7a2` (`6 088 152` octets)
- **Données d'origine** : PlantVillage (`spMohanty/PlantVillage-Dataset`, dossier `raw/color`), `16 581` photos (`11 606` entraînement, `2 486` validation, `2 489` test ; `0` conflit retiré). Prédiction à partir des bords seuls : `68%` (classe majoritaire `9%`).
- **Exactitude globale sur le test** : `96.8%` sur `2 489` photos (intervalle à 95 % : `96.1%` à `97.4%`), F1 moyen des classes : `0.967`.
- **Règles d'abstention dans l'application** : `kConfidenceThreshold = 0.50`, `kAmbiguityMargin = 0.1`, `kMaxEntropyForConfidentDiagnosis = 0.6` → répond sur `99%` des photos de test avec `97.4%` d'exactitude quand il répond.
- **Autres cultures PlantVillage** : le modèle donne quand même un diagnostic dans `88%` des cas (`0.885` dans `config.json`).
- **Photos du Togo** : pas encore testé (`resultats_togo: null`).

| Classe | Photos de test | Rappel | Précision | F1 | Répondu | Juste si répondu |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cercosporiose du maïs | 77 | 97.4% | 87.2% | 0.920 | 99% | 99% |
| Rouille commune du maïs | 179 | 100.0% | 100.0% | 1.000 | 100% | 100% |
| Helminthosporiose du maïs | 147 | 93.9% | 98.6% | 0.962 | 99% | 95% |
| Maïs en bonne santé | 174 | 99.4% | 100.0% | 0.997 | 99% | 100% |
| Tache bactérienne de la tomate | 225 | 95.1% | 98.6% | 0.968 | 99% | 96% |
| Alternariose de la tomate | 150 | 88.0% | 98.5% | 0.930 | 95% | 90% |
| Mildiou de la tomate | 225 | 99.6% | 97.4% | 0.985 | 100% | 100% |
| Cladosporiose de la tomate | 143 | 98.6% | 97.9% | 0.983 | 99% | 99% |
| Septoriose de la tomate | 225 | 98.7% | 94.9% | 0.967 | 100% | 99% |
| Acariens (tétranyques) de la tomate | 225 | 94.2% | 96.4% | 0.953 | 98% | 95% |
| Tache cible de la tomate | 211 | 94.3% | 90.5% | 0.923 | 98% | 97% |
| TYLCV (jaunissement et frisolée) | 225 | 97.3% | 100.0% | 0.986 | 100% | 97% |
| Virus de la mosaïque (ToMV) | 56 | 98.2% | 100.0% | 0.991 | 100% | 98% |
| Tomate en bonne santé | 227 | 100.0% | 95.4% | 0.976 | 100% | 100% |

---

## 4. Modifications apportées au code et aux données

### 4.1 Pipeline ML et documentation

- `ml/pipeline/11_verifier_modele_photos_connues.py` : script ajouté tel que fourni.
- `ml/notebooks/doctagri_tomate_mais_notebook.ipynb` : notebook Colab ajouté.
- `ml/pipeline/09_ensemble_annotate.py` : suppression de `PlantVillage_INT8` (`model_int8.tflite`) et de `Cassava_FP16`, ajout de `Tomate_Mais_TFLite` (`assets/models/tomate_mais/model.tflite`) et recentrage du comité sur le périmètre Tomate & Maïs (`TARGET_CROPS`).
- `ml/reports/FIELD_EVALUATION_P07.md` et `ml/pipeline/10_evaluate_field_accuracy.py` : suppression de la mention `(Niveau de Preuve : Passage au Niveau 3/4)`.
- `ml/README.md` : documentation mise à jour pour `09_ensemble_annotate.py` et `11_verifier_modele_photos_connues.py`.
- `.gitignore` : ajout de `ml/datasets/`.

### 4.2 Application Flutter et intégration TFLite

- `assets/models/tomate_mais/` : ajout de `model.tflite`, `class_names.json`, `config.json` et `rapport.md`.
- `pubspec.yaml` : ajout de `- assets/models/tomate_mais/`, retrait de `- assets/models/plantvillage/` du bundle APK, version passée à `1.0.2+3`.
- `lib/core/ml/model_manager.dart` et `assets/models/registry.json` : profil `plantvillage` pointé vers `assets/models/tomate_mais/model.tflite` et `class_names.json` (`inputSize: 224`, `num_classes: 14`, `cultures: ['Tomate', 'Maïs']`, `outputsProbabilities: true`).
- `lib/core/ml/image_preprocessor.dart` et `ml/pipeline/app_inference.py` : prise en compte de l'orientation EXIF (`img.bakeOrientation(imageData)` côté Dart, `ImageOps.exif_transpose` côté Python).
- `lib/features/diagnosis/data/repositories/diagnosis_repository_impl.dart` : correction de l'erreur runtime `type 'List<dynamic>' is not a subtype of type 'List<double>'` rencontrée sur téléphone avec les sorties `float32` du nouveau modèle (introduction de `TensorBufferKind`, `tensorBufferKindFor`, `createOutputBuffer` et `readRawOutputValues` utilisant `Float32List` via `ByteBuffer`), avec test de régression dans `test/unit/features/diagnosis/output_buffer_test.dart`.

### 4.3 Base de connaissances (`assets/data/diseases_knowledge.json`)

- **Audit en ligne par 3 agents** : les 45 fiches ont été vérifiées contre des sources en ligne (`CABI PlantwisePlus Knowledge Bank`, `INRAE Ephytia`, `IITA / CGIAR`, `FAO`, `World Vegetable Center / AVRDC`, `CIP`, `UC IPM`, `Cornell University`, `NC State Extension`, `Penn State Extension`, `USDA-APHIS`).
- **Traçabilité des sources** : remplacement de l'ancien libellé générique `"Guide de protection phytosanitaire des cultures vivrières (ITRA / ICAT / FAO)"` sur `45/45` fiches par des références bibliographiques précises avec URLs vérifiées (et mention technique pour `Background_without_leaves`).
- **Corrections agronomiques majeures** :
  - *Tomate* : suppression des surdosages de bouillie bordelaise (`20–25 g/L` ramenés à `6–12,5 g/L` pour une formulation à `20 % Cu` en préventif uniquement), suppression de l'indication erronée de traitement curatif sur le mildiou, ajout des précautions `EPI` / `DAR`, correction du symptôme fruit sur `Tomato___Bacterial_spot` (pustules liégeuses), ajout des noms scientifiques manquants (`Passalora fulva`, `Septoria lycopersici`, `Corynespora cassiicola`), correction de la fréquence des pièges jaunes sur `TYLCV` (`2 à 5 pièges/ha` pour le suivi) et des mesures d'hygiène sur `ToMV` (savon / lait écrémé / TSP + eau de javel `1 %`).
  - *Maïs* : ajout de `Cercospora zeina` (espèce majoritaire en Afrique subsaharienne) sur la cercosporiose, mention de `Puccinia polysora` et des hôtes `Oxalis` spp. sur la rouille commune (retrait du seuil non confirmé de `15–20 %`), ajout des variétés résistantes en prévention sur l'helminthosporiose et précision de l'arrosage en culture irriguée sur `Corn___healthy`.
  - *Manioc* : correction géographique sur `CBSD` (absente d'Afrique de l'Ouest / Togo, menace de quarantaine), correction taxonomique et de lutte sur `CGM` (*Nepovirus* non transmis par insectes vecteurs → retrait du neem, du savon et des « variétés résistantes »), mise à jour de `CBB` (retrait de la bouillie bordelaise non confirmée) et retrait des dosages non confirmés sur `CMD`.
  - *Autres cultures* : suppression de la bouillie bordelaise sur `Orange___Haunglongbing_(Citrus_greening)`, `Grape___Esca_(Black_Measles)`, `Cherry___Powdery_mildew` et `Squash___Powdery_mildew`, suppression de `"Rotation"` sur les cultures pérennes, et remplissage des champs `symptoms` et `precautions`.
- **Traductions locales** : suppression des clés `ee` et `kab` dans `assets/data/diseases_knowledge.json` (`plain_explanation_i18n["fr"]` conservé).
- **Statut de validation** : `validation_status` reste `"en_attente_validation_agronome"` sur les `45` fiches dans l'attente d'une relecture formelle par un agronome local (ITRA / ICAT).

---

## 5. Vérifications exécutées

| Contrôle | Résultat | Périmètre et date |
|---|---|---|
| `11_verifier_modele_photos_connues.py` (ancien modèle) | `4/152` (`3%`), confiance max `0.11`, `0/152` affichés | 152 photos PlantVillage (38 classes), 1er déc. 2026 |
| `11_verifier_modele_photos_connues.py` (nouveau modèle) | `55/56` (`98%`), confiance moy. `0.96`, `55/56` affichés (`54` justes) | 56 photos PlantVillage (14 classes), 2 déc. 2026 |
| Cohérence `assets/data/diseases_knowledge.json` | `45` fiches, `14/14` classes tomate/maïs présentes, `0` placeholder restant, `0` clé `ee`/`kab` restante | Après dernière édition, 2 déc. 2026 |
| `python scripts/quality.py repository` | Réussi (`hooks/check.py --all`, `check_docs.py`, `9` tests unitaires) | Après dernière édition |
| `python scripts/quality.py python` | Réussi (syntaxe Python `scripts`, `hooks`, `ml/pipeline`) | Avant édition finale JSON (aucun `.py` modifié depuis) |
| `python scripts/quality.py flutter` | Réussi (`flutter analyze --no-pub` : 0 erreur ; `dart format` : 74 fichiers conformes ; `flutter test --no-pub` : `115` tests passés) | Après dernière édition de `diseases_knowledge.json`, 2 déc. 2026 |
| `09_ensemble_annotate.py` (comité Tomate & Maïs) | `94` photos traitées : `9` auto-validées (`9.6%`), `39` à réviser (`41.5%`), `46` rejetées hors périmètre/fond (`48.9%`) → `data/ensemble_annotations_tomate_mais.csv` | `Tomate_Mais_TFLite` + 5 HF + `VLM_Vision` sur `data/field_photos/`, 2 déc. 2026 |
| Build APK signé (`1.0.2+3`) | `build/app/outputs/flutter-apk/app-release.apk` (`69 175 849` octets, SHA-256 `7f93c5ab2cafc82012362811aea2dbf9ceef3a183a2407b0e8a6f1ea514c6aa8`, signature v2 historique vérifiée, `zipalign` OK) ; essai terrain confirmé sur téléphone | Compilé **avant** les dernières modifications de `diseases_knowledge.json` |
| Build APK signé (`1.0.3+4`) | `build/app/outputs/flutter-apk/app-release.apk` (copie `doctagri_1.0.3-build4.apk`, `69 185 133` octets, SHA-256 `139afac73dd52d6d6d1e52d5bc2dec558d753836e8792afd2ff80f1eebf9fe42`, `versionCode 4` / `versionName 1.0.3`, signature v2 avec le certificat historique `378874087d55905eed321722d0cebf9ef494d7d8810deba0f1b6bf6341aff620`, `zipalign` OK) ; `diseases_knowledge.json` extrait de l'APK identique au dépôt (SHA-256 `5fc4abf36ad4ebb714b505169007c79bf21f627c2ea357c5e70b48c60dd5795d`, `0` clé `ee`/`kab`) ; modèles embarqués inchangés | Compilé **après** la correction des fiches, 7 déc. 2026 ; **non encore installé ni testé sur téléphone** |

### Détail du re-passage des 94 photos terrain dans le comité Tomate & Maïs (`data/ensemble_annotations_tomate_mais.csv`)

- **Rejets hors périmètre (`46/94`, `48.9%`)** : `Laitue` (`21`), `Cassava` / `Manioc` (`14`), `Squash` (`6`), `Oignon` (`2`), `Gombo` (`2`), `Peach` (`1`).
- **À réviser par un humain (`39/94`, `41.5%`)** : `Tomato` (`21`), `Corn` / `Corn_(maize)` / `Mais` (`18`), principalement pour forte entropie terrain (`> 0.45`) ou confiance moyenne sous `65%`.
- **Auto-validées (`9/94`, `9.6%`)** : l'inspection du CSV montre que ces 9 cas doivent encore être filtrés avant d'être considérés comme fiables :
  - `6` images correspondaient en réalité à des cultures hors périmètre ou vues mixtes dans `field_labels.csv` (`Laitue`, `Manioc (jeune plant)`, `Oignon`, `Amarante / Celosia`, `Indetermine`) qui ont contourné le filtre VLM car `normalize_label` renvoyait `OUT_OF_DOMAIN` sur le mot `"indetermine"` ou `extract_culture` renvoyait `"Autre"` sur l'amarante ;
  - `2` images étaient des plantules de pépinière `Piment/Tomate` notées saines dans `field_labels.csv` mais classées `Tomato___Late_blight` par le comité ;
  - `1` image de `Mais` (`IMG_20251202_100715545.jpg`, suspectée de striure du maïs `MSV` dans le VLM, absente des 4 classes du modèle) a été auto-validée `1/1` faute de correspondance exacte entre `"Mais"` (sans tréma) et `"Maïs"` dans `MODEL_CULTURE_DOMAINS`.

---

## 6. Limites restantes et prochaines étapes

1. **Tester l'APK `1.0.3+4` sur téléphone** : l'APK a été recompilé le 7 décembre 2026 (`versionCode 4`, `versionName 1.0.3`) et embarque désormais les fiches corrigées — le SHA-256 de `diseases_knowledge.json` extrait de l'APK est identique à celui du dépôt et il ne reste `0` clé `ee`/`kab` (contre `117` de chacune dans `1.0.2+3`). Il est signé avec le certificat historique (même empreinte SHA-256 que `1.0.2+3`), donc installable en mise à jour. Ce qui reste à faire est une vérification sur téléphone représentatif, non encore effectuée : mise à jour par-dessus `1.0.2+3` avec conservation de l'historique local, affichage des fiches corrigées dans l'écran de résultat, démarrage hors ligne puis retour du réseau. Voir [la vérification du build](../../docs/verification/2026-12-07-apk-1.0.3-build4.md).
2. **Poursuivre les essais terrain sur smartphone** : nous avons déjà testé l'application sur téléphone avec le nouveau modèle et constaté qu'il fonctionne bien sur certaines photos prises au champ. Il nous reste à élargir ces tests sur un plus grand nombre d'images directement dans les champs. Le principal défaut observé est que le modèle diagnostique d'autres cultures : par exemple, sur une feuille de manioc, il a identifié une maladie de la tomate.
3. **Exploiter et fiabiliser la pré-annotation des photos terrain (`09_ensemble_annotate.py`)** : nous avons déjà repassé les `94` photos de `data/field_photos/` dans le nouveau comité (`9` auto-validées, `39` à réviser, `46` rejets). Pour la suite de cette partie, nous devons :
   - corriger deux points de routage dans `09_ensemble_annotate.py` avant tout nouveau passage : accepter `"Mais"` (sans tréma) dans `MODEL_CULTURE_DOMAINS` pour que les votants maïs soient bien comptés sur le maïs, et empêcher les libellés VLM contenant `Indetermine` ou des cultures non listées (`Amarante`, `Niébé`, `Plectranthus`, `Aucune`) de laisser les modèles tomate voter à leur place ;
   - séparer dans `data/field_photos/` les vraies photos de tomate et de maïs (ainsi qu'un dossier `autre`) et ne pas auto-approuver de lots sans relecture des `9` cas `AUTO_APPROVED` et des `39` cas `NEEDS_HUMAN_REVIEW` ;
   - collecter davantage de photos de tomate et de maïs au champ au Togo, puis les faire annoter avec les experts pour constituer `photos_togo.zip` et exécuter la partie 9 de `ml/notebooks/doctagri_tomate_mais_notebook.ipynb` (et archiver le `.ipynb` exécuté).
4. **Traiter le problème du hors-sujet (`88%` sur autres cultures PlantVillage et confusions au champ)** : comme le montrent les tests hors-sujet du notebook (`88%` de réponses sur d'autres cultures) et notre essai sur téléphone (feuille de manioc classée comme tomate), le modèle actuel ne rejette pas encore les plantes hors périmètre. Nous trouverons et déploierons ultérieurement une solution dédiée à ce hors-sujet (classe `autre`, détecteur de culture ou ajustement des seuils).
5. **Validation des fiches auprès des experts** : nous allons faire passer les fiches de `assets/data/diseases_knowledge.json` pour validation auprès des experts avant de modifier le statut `validation_status` (`en_attente_validation_agronome`).

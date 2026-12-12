# Photos de champ de la classe de rejet — sources

Le modèle embarqué `tomate-mais-2026-12-11-731e20fa` a appris la classe
`Autre___hors_perimetre` sur les photos **iNaturalist** décrites ci-dessous
(7 460 photos, CC0, CC-BY ou CC-BY-SA, attribution photo par photo dans
`attribution_photos_terrain.csv`). **Ni iCassava (licence non déclarée) ni
PlantDoc (photos aspirées sur le web) n'ont servi à ce modèle.** Le document
d'origine, reproduit tel quel ci-dessous, décrit toutes les sources examinées.

---

# Corpus public de photos hors périmètre — sources

Constitué le 11 décembre 2026, depuis un conteneur (réseau via proxy). Dossier
ignoré par git (`.gitignore` : `ml/datasets/`). Aucune photo du Togo du porteur
de projet n'est ici : elles restent le jeu de MESURE.

Traitement commun à toutes les images : orientation EXIF appliquée, RGB, plus
grand côté réduit à 640 px (jamais agrandi), JPEG qualité 88. Écartées : images
illisibles, images dont le petit côté fait moins de 48 px, doublons exacts
(SHA-1 du fichier d'origine, contrôle global toutes sources confondues). La
colonne `sha1` de `manifeste.csv` est celle du fichier d'ORIGINE, pas du JPEG
réduit. Plafond : 800 images par culture et par source.

## Disposition

| Dossier | Contenu | Usage prévu |
|---|---|---|
| `autre/<source>-<culture>/` | ni tomate ni maïs | classe `Autre___hors_perimetre` |
| `autre_reserve_test/plantdoc-<culture>/` | fraise, framboise, myrtille, soja (PlantDoc) | **pas d'entraînement** : ces espèces sont les « cultures jamais vues » du notebook (`CULTURES_AUTRE_TEST`) ; les mettre dans `autre/` fausserait cette mesure |
| `hors_corpus_a_verifier/plantdoc-pomme_de_terre/` | pomme de terre PlantDoc | **ni autre ni périmètre** : plusieurs images ressemblent à des folioles de tomate (voir PlantDoc) |
| `perimetre/<classe_PlantVillage>/` | tomate et maïs PlantDoc, correspondance jugée sûre | jamais dans `autre/` |
| `perimetre/_a_verifier/plantdoc-<dossier>/` | tomate et maïs PlantDoc, correspondance douteuse | jamais dans `autre/` ; classe à trancher par un agronome |
| `manifeste.csv` | une ligne par image | `fichier, source, licence, url_source, chemin_origine, culture, sha1` |
| `attribution_inaturalist.csv` | auteur, licence, URL d'observation, taxon, grade, coordonnées, date | attribution CC-BY / CC-BY-SA |

Groupes de `autre/` et script 15 : `--construire-zip-terrain` prend le nom du
dernier dossier comme groupe. Les groupes s'appellent `icassava-manioc`,
`inaturalist-manioc`, etc. : aucun ne s'appelle exactement `manioc`, donc ils
ne se confondent pas avec le groupe `manioc` des photos du Togo
(`SLUG_MANIOC`). Aucun nom de groupe ne contient `tomat`, `mais`, `maize`,
`corn` (vérifié par le script de fusion).

## Bilan

| Source | Culture(s) | Gardées | Prise de vue | Licence |
|---|---|---|---|---|
| iCassava 2019 | manioc | 800 | champ (Ouganda, smartphone) | **non déclarée** |
| iNaturalist | 15 cultures | 7 460 | naturaliste (champ, jardin, bord de route, quelques marchés) | CC0 / CC-BY / CC-BY-SA par photo |
| PlantDoc → `autre/` | pomme, vigne, poivron, courge, pêche, cerise | 837 | **web** (photos d'extension, banques d'images, quelques fonds unis) | CC-BY-4.0 déclarée par les auteurs du jeu, **douteuse** |
| PlantDoc → `autre_reserve_test/` | fraise, framboise, myrtille, soja | 396 | web | idem |
| PlantDoc → `hors_corpus_a_verifier/` | pomme de terre | 217 | web | idem |
| PlantDoc → `perimetre/` | tomate, maïs | 851 (+265 à vérifier) | web | idem |

Total `autre/` : 9 097 images. Total général : 10 826 images, 921 Mo.

---

## 1. iCassava 2019 (manioc) — `autre/icassava-manioc/` : 800 images

- **URL** : `https://storage.googleapis.com/emcassavadata/cassavaleafdata.zip`
  (1 354 096 203 octets). URL lue dans le code source de TensorFlow Datasets
  4.9.10 (`tensorflow_datasets/image_classification/cassava.py`) ; SHA-256
  vérifié identique à celui de TFDS
  (`8ae63d2ef7dee0899d252a748523e603f97e2ae7022f103f92fc42a9fce74d95`).
- **Licence : non déclarée.** L'archive ne contient aucun fichier de licence ;
  le constructeur TFDS ne déclare pas de licence (seulement une citation et la
  page d'accueil `https://www.kaggle.com/c/cassava-disease/overview`, non
  joignable depuis ce conteneur : hôte bloqué). À confirmer avant toute
  redistribution ; l'usage pour l'entraînement d'un modèle n'est pas couvert par
  une licence lue.
- **Citation (texte TFDS)** : Ernest Mwebaze, Timnit Gebru, Andrea Frome,
  Solomon Nsumba, Jeremy Tusubira. *iCassava 2019 Fine-Grained Visual
  Categorization Challenge*. arXiv:1908.02900, 2019.
- **Prise de vue** : photos de champ (sol, adventices, lumière naturelle),
  vérifiées sur une planche de 24 images tirées au hasard. Description TFDS :
  9 430 images étiquetées, 5 classes (cbb, cbsd, cgm, cmd, healthy).
- **Sélection** : tirage stratifié par classe de maladie (graine 20261211) :
  cbb 161, cbsd 160, cgm 159, cmd 160, healthy 160. Les trois répertoires
  `train/`, `validation/`, `test/` de l'archive sont mélangés (le découpage
  d'origine n'a pas de sens pour une classe de rejet).
- **Écartées** : 2 doublons exacts (`train/cbsd/train-cbsd-760.jpg`,
  `test/cgm/test-cgm-66.jpg`). 8 630 images de l'archive non retenues
  (plafond de 800).

## 2. iNaturalist Open Data — `autre/inaturalist-<culture>/` : 7 460 images

- **URL** : bucket public `https://inaturalist-open-data.s3.amazonaws.com/`,
  fichiers `taxa.csv.gz`, `observations.csv.gz`, `photos.csv.gz`,
  `observers.csv.gz` datés du 27 novembre 2026 ; images
  `photos/<photo_id>/large.<ext>` (URL exacte de chaque image dans
  `url_source`).
- **Licence** : propre à chaque photo, lue dans la colonne `license` de
  `photos.csv`. **Gardées uniquement CC0 (1 465), CC-BY (5 005) et CC-BY-SA
  (990).** Le code de licence est donné sans numéro de version par iNaturalist.
  Écartées par licence : CC-BY-NC, CC-BY-NC-SA, CC-BY-NC-ND, CC-BY-ND (ce sont
  la grande majorité des photos de ces cultures : 114 683 photos CC-BY-NC parmi
  les candidates), parce que la nature commerciale ou non de DoctAgri n'est pas
  établie ici.
- **Attribution** : la colonne `licence` du manifeste porte
  `<licence> ; (c) <auteur> ; iNaturalist` ; `attribution_inaturalist.csv`
  donne en plus l'URL de l'observation. Forme suggérée : « Photo © <auteur>,
  <licence>, via iNaturalist (<URL de l'observation>) ». CC-BY-SA impose en
  outre le partage à l'identique des œuvres dérivées de l'image (pas du modèle
  entraîné, selon l'interprétation courante — non tranché ici).
- **Taxons** (descendants compris, `ancestry` de `taxa.csv`) :
  sorgho *Sorghum bicolor* ; mil *Cenchrus americanus*, *Pennisetum glaucum*,
  *Eleusine coracana* ; riz *Oryza sativa*, *O. glaberrima* ; igname
  *Dioscorea alata*, *D. cayenensis* (dont *rotundata*), *D. esculenta* ;
  arachide *Arachis hypogaea* ; niébé *Vigna unguiculata* ; haricot
  *Phaseolus vulgaris* ; gombo *Abelmoschus esculentus* ; piment *Capsicum
  annuum*, *C. frutescens*, *C. chinense* ; aubergine *Solanum melongena*,
  *S. aethiopicum*, *S. macrocarpon* ; banane *Musa acuminata*, *M.
  balbisiana*, *M. × paradisiaca* ; cacao *Theobroma cacao* ; café *Coffea
  arabica*, *C. canephora* ; coton *Gossypium hirsutum*, *G. barbadense*, *G.
  arboreum*, *G. herbaceum* ; manioc *Manihot esculenta*. Tout taxon descendant
  de *Zea* ou de *Solanum lycopersicum* est exclu par construction.
- **Règles de sélection** : au plus 2 photos par observation (les premières),
  au plus 40 photos par observateur et par culture, priorité aux observations
  situées en Afrique (boîte lat −35/37,5, lon −18/52), puis en zone
  intertropicale, puis ailleurs ; à zone égale, grade `research` puis
  `needs_id` puis `casual`. **Sorgho, mil, riz : grade `research` seulement**
  (une jeune graminée mal identifiée pourrait être un maïs).
- **Nombres** : banane 800, café 799, manioc 799, piment 799, cacao 798,
  coton 797, sorgho 580, aubergine 556, haricot 397, gombo 374, igname 261,
  arachide 224, niébé 203, riz 44, mil 29. Grades : research 3 997, casual
  2 312, needs_id 1 151. Situées en Afrique : 559 seulement (niébé 89, coton
  116, banane 106 ; sorgho 17, riz 2) ; une seule au Togo (coton, 2018).
  Riz et mil sont **très peu fournis** avec les licences libres et le grade
  `research`.
- **Écartées** : 11 doublons exacts ; aucun échec de téléchargement.
- **Prise de vue** : photos naturalistes, PAS un corpus de feuilles. Les
  planches (sorgho, niébé, haricot) montrent des plantes entières, des
  panicules, des fleurs (très fréquent pour le niébé), des gousses, quelques
  jardins urbains, des cultures en pot, un spécimen d'herbier sur journal, une
  botte de haricots kilomètre au marché, des mains. Le sorgho inclut des formes
  sauvages ou adventices (*S. bicolor arundinaceum*, *verticilliflorum*,
  hybrides avec *S. halepense*). Les identifications `casual` et `needs_id`
  ne sont pas validées par la communauté. Une association culturale avec du
  maïs en arrière-plan reste possible (non vérifiable image par image ici).

## 3. PlantDoc (classification recadrée)

- **URL** : `https://github.com/pratikkayal/PlantDoc-Dataset`, commit
  `5467f6012d78d1c446145d5f582da6096f852ae8` (2 mai 2021), 2 578 images
  (`train/`, `test/`). URL de chaque image dans `url_source`.
- **Licence déclarée** : « Creative Commons Attribution 4.0 International »
  (README et `LICENSE.txt` du dépôt, lus). **Doute sérieux** : le README dit
  que le jeu annote des « internet scraped images », et les planches montrent
  des filigranes Alamy, Shutterstock, Getty, Dreamstime, des logos
  d'universités. Les auteurs du jeu ne détenaient vraisemblablement pas les
  droits de ces photos ; la CC-BY-4.0 couvre au mieux leurs annotations.
- **Attribution** : Davinder Singh, Naman Jain, Pranjali Jain, Pratik Kayal,
  Sudhakar Kumawat, Nipun Batra. *PlantDoc: A Dataset for Visual Plant Disease
  Detection*. CoDS-COMAD 2020, doi:10.1145/3371158.3371196. CC-BY-4.0.
- **Prise de vue** : web. Mélange de photos de champ ou de jardin, de photos
  d'extension sur fond noir ou bleu, de feuilles détourées sur fond blanc,
  de fruits (pêches), de diapositives avec du texte. Ce n'est PAS un corpus
  de champ homogène. Risque d'apprentissage d'un raccourci (filigrane, fond
  blanc) si utilisé tel quel.
- **Gardées dans `autre/`** : pomme 273, vigne 133, poivron 132, courge 130,
  pêche 112, cerise 57.
- **Mises de côté** : fraise 96, framboise 119, myrtille 116, soja 65 dans
  `autre_reserve_test/` (voir Disposition) ; pomme de terre 217 dans
  `hors_corpus_a_verifier/` — une planche de 24 images en montre au moins deux
  qui ressemblent à des folioles de tomate ; même famille, étiquettes web :
  culture douteuse, donc pas dans `autre/`.
- **Écartées** : 12 doublons exacts (11 dans `test/` reprenant une image
  déjà vue, 1 dans `train/`) ; liste dans le rapport de l'agent. Un nom de
  fichier trahit le bruit d'étiquetage : `test/Corn leaf blight/corn-gray-leaf-spot-f4.jpg`.
- **Tomate et maïs → `perimetre/`** :

  | Dossier PlantDoc | Classe DoctAgri | Images | Remarque |
  |---|---|---|---|
  | Tomato Early blight leaf | `Tomato___Early_blight` | 88 | |
  | Tomato Septoria leaf spot | `Tomato___Septoria_leaf_spot` | 150 | |
  | Tomato leaf | `Tomato___healthy` | 63 | « feuille sans maladie » supposée |
  | Tomato leaf bacterial spot | `Tomato___Bacterial_spot` | 109 | |
  | Tomato leaf late blight | `Tomato___Late_blight` | 111 | |
  | Tomato leaf mosaic virus | `Tomato___Tomato_mosaic_virus` | 54 | « mosaïque » peut couvrir ToMV, TMV, CMV |
  | Tomato mold leaf | `Tomato___Leaf_Mold` | 91 | |
  | Tomato two spotted spider mites leaf | `Tomato___Spider_mites Two-spotted_spider_mite` | 2 | |
  | Corn Gray leaf spot | `Corn___Cercospora_leaf_spot Gray_leaf_spot` | 67 | |
  | Corn rust leaf | `Corn___Common_rust` | 116 | rouille commune ou rouille du Sud non distinguées |
  | **Tomato leaf yellow virus** | `_a_verifier/` (TYLCV ?) | 75 | « virus jaune » générique, pas forcément TYLCV |
  | **Corn leaf blight** | `_a_verifier/` (Northern Leaf Blight ?) | 190 | peut inclure l'helminthosporiose du Sud |

  Aucune image PlantDoc pour `Tomato___Target_Spot` ni `Corn___healthy`.
  Étiquettes web non vérifiées : une planche de 30 images montre des feuilles
  qui pourraient être du poivron ou de la pomme de terre dans des dossiers
  tomate.

## Sources essayées sans succès

- **iBeans (TFDS `beans`, haricot au champ, Ouganda, licence MIT selon le
  README de `github.com/AI-Lab-Makerere/ibean`)** : les trois archives
  `https://storage.googleapis.com/ibeans/{train,validation,test}.zip` (URL lues
  dans `tensorflow_datasets/datasets/beans/beans_dataset_builder.py`)
  répondent HTTP 403 `UserProjectAccountProblem` : « The billing account for
  the owning project is disabled in state closed ». Pas de copie dans le
  bucket `tfds-data`. Le miroir Hugging Face (`huggingface.co/datasets/beans`)
  est bloqué par le proxy. Le haricot vient donc d'iNaturalist (397 images).
- **Hugging Face Hub, Zenodo, Mendeley Data, Kaggle** : hôtes refusés par le
  proxy (HTTP 403 « no rule or network setting allows this host »). Pas
  d'autre jeu de graminées au champ (sorgho, mil, riz) ni de photos sans
  feuille (sol nu, mains, ciel) trouvé sur les hôtes accessibles.

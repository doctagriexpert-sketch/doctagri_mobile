# Rapport du modèle DoctAgri tomate et maïs

Version : tomate-mais-2026-12-11-731e20fa. Modèle de départ : MobileNetV3Large (ImageNet).
Données : PlantVillage, dépôt spMohanty/PlantVillage-Dataset, dossier raw/color. Hughes, D. P., Salathé, M. (2015). An open access repository of images on plant health to enable the development of mobile disease diagnostics. arXiv:1511.08060. Mohanty, S. P., Hughes, D. P., Salathé, M. (2016). Using deep learning for image-based plant disease detection. Frontiers in Plant Science 7:1419. https://doi.org/10.3389/fpls.2016.01419

## Données

26321 photos d'origine (au plus 1500 par classe), 0 retirées (même photo dans deux classes).
Séparation avant augmentation, doublons du même côté : 18425 entraînement, 3948 validation, 3948 test.
En regardant seulement les bords de l'image, on devine la classe dans 70% des cas (classe la plus fréquente : 37%).

## Résultats sur le test

Exactitude : 97.8% sur 3948 photos (intervalle à 95 % : 97.3% à 98.2%). F1 moyen des classes : 0.969.

| Classe | Photos de test | Rappel | Précision | F1 |
| --- | --- | --- | --- | --- |
| Culture non reconnue | 1461 | 99.4% | 99.6% | 0.995 |
| Cercosporiose du maïs | 77 | 89.6% | 95.8% | 0.926 |
| Rouille commune du maïs | 179 | 100.0% | 100.0% | 1.000 |
| Helminthosporiose du maïs | 148 | 98.6% | 94.2% | 0.964 |
| Maïs en bonne santé | 174 | 100.0% | 99.4% | 0.997 |
| Tache bactérienne de la tomate | 225 | 90.7% | 99.5% | 0.949 |
| Alternariose de la tomate | 150 | 92.0% | 95.2% | 0.936 |
| Mildiou de la tomate | 224 | 97.3% | 97.3% | 0.973 |
| Cladosporiose de la tomate | 143 | 97.9% | 97.9% | 0.979 |
| Septoriose de la tomate | 225 | 99.6% | 91.8% | 0.955 |
| Acariens (tétranyques) de la tomate | 225 | 93.3% | 97.7% | 0.955 |
| Tache cible de la tomate | 211 | 98.6% | 90.4% | 0.943 |
| TYLCV (jaunissement et frisolée) | 225 | 97.8% | 100.0% | 0.989 |
| Virus de la mosaïque (ToMV) | 56 | 98.2% | 98.2% | 0.982 |
| Tomate en bonne santé | 225 | 99.6% | 98.7% | 0.991 |

## Seuil « je ne sais pas » (règles de l'application)

kConfidenceThreshold = 0.50, choisi sur la validation pour viser 95% de réponses justes, avec kAmbiguityMargin = 0.1 et une entropie maximale de 0.6.
Sur le test : le modèle répond pour 100% des photos, et il a raison 98.1% du temps quand il répond.

| Classe | Photos | Répondu | Juste si répondu |
| --- | --- | --- | --- |
| Culture non reconnue | 1461 | 100% | 99% |
| Cercosporiose du maïs | 77 | 94% | 94% |
| Rouille commune du maïs | 179 | 100% | 100% |
| Helminthosporiose du maïs | 148 | 99% | 99% |
| Maïs en bonne santé | 174 | 100% | 100% |
| Tache bactérienne de la tomate | 225 | 98% | 92% |
| Alternariose de la tomate | 150 | 97% | 94% |
| Mildiou de la tomate | 224 | 100% | 97% |
| Cladosporiose de la tomate | 143 | 100% | 98% |
| Septoriose de la tomate | 225 | 100% | 100% |
| Acariens (tétranyques) de la tomate | 225 | 99% | 94% |
| Tache cible de la tomate | 211 | 100% | 99% |
| TYLCV (jaunissement et frisolée) | 225 | 100% | 98% |
| Virus de la mosaïque (ToMV) | 56 | 100% | 98% |
| Tomate en bonne santé | 225 | 100% | 100% |

## Autres cultures : le modèle sait-il refuser ?

Sur des photos de Blueberry, Raspberry, Soybean, Strawberry — cultures jamais vues à l'entraînement — le modèle refuse de se prononcer dans 89% des cas, soit en répondant « Culture non reconnue », soit en s'abstenant.

Il annonce à tort une maladie de la tomate ou du maïs dans 11% des cas. Sans classe de rejet, ce chiffre valait 88,5 % : c'est la mesure qui dit si le défaut est corrigé.

## Manioc du Togo

Pas de photos de manioc dans le jeu de test : critère ML-02 non mesuré.

## Cultures du Togo hors périmètre, groupe par groupe

| Groupe | Photos de test | Refusées |
| --- | --- | --- |
| inaturalist-arachide | 35 | 35 |
| inaturalist-aubergine | 81 | 81 |
| inaturalist-banane | 131 | 131 |
| inaturalist-cacao | 124 | 123 |
| inaturalist-cafe | 131 | 131 |
| inaturalist-coton | 115 | 115 |
| inaturalist-gombo | 46 | 46 |
| inaturalist-haricot | 59 | 58 |
| inaturalist-igname | 32 | 32 |
| inaturalist-manioc | 123 | 123 |
| inaturalist-mil | 4 | 4 |
| inaturalist-niebe | 27 | 27 |
| inaturalist-piment | 115 | 115 |
| inaturalist-riz | 6 | 6 |
| inaturalist-sorgho | 96 | 96 |

Quelques photos par groupe : cette table sert à repérer une culture que le modèle ne refuse jamais, pas à donner un taux. Une culture absente de la table n'a pas été testée.

## Photos du Togo

Pas encore testé sur des photos du Togo.

## Limites

- Photos de laboratoire (feuille seule, fond uni) : les résultats au champ seront plus bas, à mesurer au Togo.
- PlantVillage contient parfois plusieurs photos d'une même feuille : les résultats sur le test peuvent être un peu optimistes.
- Le modèle ne connaît que les classes ci-dessus. La classe de rejet réduit le risque sur une plante hors périmètre, elle ne le supprime pas.
- Les photos de terrain de la classe de rejet sont peu nombreuses et surreprésentées à l'entraînement (facteur 1) : le rejet au champ reste à confirmer sur appareil.
- Il ne remplace pas l'avis d'un agronome.
- Fiches de conseil en attente de validation par un agronome.

# Rapport du modèle DoctAgri tomate et maïs

Version : tomate-mais-2026-12-01-e5e88883. Modèle de départ : MobileNetV3Large (ImageNet).
Données : PlantVillage, dépôt spMohanty/PlantVillage-Dataset, dossier raw/color. Hughes, D. P., Salathé, M. (2015). An open access repository of images on plant health to enable the development of mobile disease diagnostics. arXiv:1511.08060. Mohanty, S. P., Hughes, D. P., Salathé, M. (2016). Using deep learning for image-based plant disease detection. Frontiers in Plant Science 7:1419. https://doi.org/10.3389/fpls.2016.01419

## Données

16581 photos d'origine (au plus 1500 par classe), 0 retirées (même photo dans deux classes).
Séparation avant augmentation, doublons du même côté : 11606 entraînement, 2486 validation, 2489 test.
En regardant seulement les bords de l'image, on devine la classe dans 68% des cas (classe la plus fréquente : 9%).

## Résultats sur le test

Exactitude : 96.8% sur 2489 photos (intervalle à 95 % : 96.1% à 97.4%). F1 moyen des classes : 0.967.

| Classe | Photos de test | Rappel | Précision | F1 |
| --- | --- | --- | --- | --- |
| Cercosporiose du maïs | 77 | 97.4% | 87.2% | 0.920 |
| Rouille commune du maïs | 179 | 100.0% | 100.0% | 1.000 |
| Helminthosporiose du maïs | 147 | 93.9% | 98.6% | 0.962 |
| Maïs en bonne santé | 174 | 99.4% | 100.0% | 0.997 |
| Tache bactérienne de la tomate | 225 | 95.1% | 98.6% | 0.968 |
| Alternariose de la tomate | 150 | 88.0% | 98.5% | 0.930 |
| Mildiou de la tomate | 225 | 99.6% | 97.4% | 0.985 |
| Cladosporiose de la tomate | 143 | 98.6% | 97.9% | 0.983 |
| Septoriose de la tomate | 225 | 98.7% | 94.9% | 0.967 |
| Acariens (tétranyques) de la tomate | 225 | 94.2% | 96.4% | 0.953 |
| Tache cible de la tomate | 211 | 94.3% | 90.5% | 0.923 |
| TYLCV (jaunissement et frisolée) | 225 | 97.3% | 100.0% | 0.986 |
| Virus de la mosaïque (ToMV) | 56 | 98.2% | 100.0% | 0.991 |
| Tomate en bonne santé | 227 | 100.0% | 95.4% | 0.976 |

## Seuil « je ne sais pas » (règles de l'application)

kConfidenceThreshold = 0.50, choisi sur la validation pour viser 95% de réponses justes, avec kAmbiguityMargin = 0.1 et une entropie maximale de 0.6.
Sur le test : le modèle répond pour 99% des photos, et il a raison 97.4% du temps quand il répond.

| Classe | Photos | Répondu | Juste si répondu |
| --- | --- | --- | --- |
| Cercosporiose du maïs | 77 | 99% | 99% |
| Rouille commune du maïs | 179 | 100% | 100% |
| Helminthosporiose du maïs | 147 | 99% | 95% |
| Maïs en bonne santé | 174 | 99% | 100% |
| Tache bactérienne de la tomate | 225 | 99% | 96% |
| Alternariose de la tomate | 150 | 95% | 90% |
| Mildiou de la tomate | 225 | 100% | 100% |
| Cladosporiose de la tomate | 143 | 99% | 99% |
| Septoriose de la tomate | 225 | 100% | 99% |
| Acariens (tétranyques) de la tomate | 225 | 98% | 95% |
| Tache cible de la tomate | 211 | 98% | 97% |
| TYLCV (jaunissement et frisolée) | 225 | 100% | 97% |
| Virus de la mosaïque (ToMV) | 56 | 100% | 98% |
| Tomate en bonne santé | 227 | 100% | 100% |

## Autres cultures

Sur des photos d'autres cultures de PlantVillage, le modèle donne quand même un diagnostic dans 88% des cas.

## Photos du Togo

Pas encore testé sur des photos du Togo.

## Limites

- Photos de laboratoire (feuille seule, fond uni) : les résultats au champ seront plus bas, à mesurer au Togo.
- PlantVillage contient parfois plusieurs photos d'une même feuille : les résultats sur le test peuvent être un peu optimistes.
- Le modèle ne connaît que les classes ci-dessus. Il ne remplace pas l'avis d'un agronome.
- Fiches de conseil en attente de validation par un agronome.

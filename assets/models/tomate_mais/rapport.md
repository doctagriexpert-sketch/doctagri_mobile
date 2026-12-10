# Rapport du modèle DoctAgri tomate et maïs

Version : tomate-mais-2026-12-09-9855aca2. Modèle de départ : MobileNetV3Large (ImageNet).
Données : PlantVillage, dépôt spMohanty/PlantVillage-Dataset, dossier raw/color. Hughes, D. P., Salathé, M. (2015). An open access repository of images on plant health to enable the development of mobile disease diagnostics. arXiv:1511.08060. Mohanty, S. P., Hughes, D. P., Salathé, M. (2016). Using deep learning for image-based plant disease detection. Frontiers in Plant Science 7:1419. https://doi.org/10.3389/fpls.2016.01419

## Données

17056 photos d'origine (au plus 1500 par classe), 0 retirées (même photo dans deux classes).
Séparation avant augmentation, doublons du même côté : 11937 entraînement, 2560 validation, 2559 test.
En regardant seulement les bords de l'image, on devine la classe dans 66% des cas (classe la plus fréquente : 9%).

## Résultats sur le test

Exactitude : 97.1% sur 2559 photos (intervalle à 95 % : 96.4% à 97.7%). F1 moyen des classes : 0.969.

| Classe | Photos de test | Rappel | Précision | F1 |
| --- | --- | --- | --- | --- |
| Culture non reconnue | 71 | 95.8% | 94.4% | 0.951 |
| Cercosporiose du maïs | 77 | 98.7% | 88.4% | 0.933 |
| Rouille commune du maïs | 179 | 99.4% | 99.4% | 0.994 |
| Helminthosporiose du maïs | 147 | 93.9% | 99.3% | 0.965 |
| Maïs en bonne santé | 174 | 100.0% | 100.0% | 1.000 |
| Tache bactérienne de la tomate | 225 | 96.4% | 97.7% | 0.971 |
| Alternariose de la tomate | 150 | 93.3% | 97.9% | 0.956 |
| Mildiou de la tomate | 226 | 97.3% | 96.1% | 0.967 |
| Cladosporiose de la tomate | 143 | 98.6% | 95.9% | 0.972 |
| Septoriose de la tomate | 225 | 96.0% | 96.0% | 0.960 |
| Acariens (tétranyques) de la tomate | 225 | 97.8% | 97.8% | 0.978 |
| Tache cible de la tomate | 210 | 97.1% | 93.2% | 0.951 |
| TYLCV (jaunissement et frisolée) | 225 | 95.1% | 100.0% | 0.975 |
| Virus de la mosaïque (ToMV) | 56 | 98.2% | 98.2% | 0.982 |
| Tomate en bonne santé | 226 | 99.1% | 97.8% | 0.985 |

## Seuil « je ne sais pas » (règles de l'application)

kConfidenceThreshold = 0.50, choisi sur la validation pour viser 95% de réponses justes, avec kAmbiguityMargin = 0.1 et une entropie maximale de 0.6.
Sur le test : le modèle répond pour 99% des photos, et il a raison 97.4% du temps quand il répond.

| Classe | Photos | Répondu | Juste si répondu |
| --- | --- | --- | --- |
| Culture non reconnue | 71 | 97% | 96% |
| Cercosporiose du maïs | 77 | 100% | 99% |
| Rouille commune du maïs | 179 | 100% | 99% |
| Helminthosporiose du maïs | 147 | 100% | 94% |
| Maïs en bonne santé | 174 | 100% | 100% |
| Tache bactérienne de la tomate | 225 | 100% | 97% |
| Alternariose de la tomate | 150 | 97% | 95% |
| Mildiou de la tomate | 226 | 100% | 97% |
| Cladosporiose de la tomate | 143 | 100% | 99% |
| Septoriose de la tomate | 225 | 100% | 96% |
| Acariens (tétranyques) de la tomate | 225 | 99% | 98% |
| Tache cible de la tomate | 210 | 98% | 98% |
| TYLCV (jaunissement et frisolée) | 225 | 98% | 97% |
| Virus de la mosaïque (ToMV) | 56 | 100% | 98% |
| Tomate en bonne santé | 226 | 100% | 99% |

## Autres cultures : le modèle sait-il refuser ?

Sur des photos de Blueberry, Raspberry, Soybean, Strawberry — cultures jamais vues à l'entraînement — le modèle refuse de se prononcer dans 87% des cas, soit en répondant « Culture non reconnue », soit en s'abstenant.

Il annonce à tort une maladie de la tomate ou du maïs dans 13% des cas. Sans classe de rejet, ce chiffre valait 88,5 % : c'est la mesure qui dit si le défaut est corrigé.

## Manioc du Togo

Pas de photos de manioc dans le jeu de test : critère ML-02 non mesuré.

## Cultures du Togo hors périmètre, groupe par groupe

Pas de photos de terrain hors périmètre dans le jeu de test.

## Photos du Togo

Pas encore testé sur des photos du Togo.

## Limites

- Photos de laboratoire (feuille seule, fond uni) : les résultats au champ seront plus bas, à mesurer au Togo.
- PlantVillage contient parfois plusieurs photos d'une même feuille : les résultats sur le test peuvent être un peu optimistes.
- Le modèle ne connaît que les classes ci-dessus. La classe de rejet réduit le risque sur une plante hors périmètre, elle ne le supprime pas.
- Les photos de terrain de la classe de rejet sont peu nombreuses et surreprésentées à l'entraînement (facteur 1) : le rejet au champ reste à confirmer sur appareil.
- Il ne remplace pas l'avis d'un agronome.
- Fiches de conseil en attente de validation par un agronome.

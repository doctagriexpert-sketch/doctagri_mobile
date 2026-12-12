# Architecture effective

État observé le 2 octobre 2026, sans certification d'un déploiement distant.
Section « Mobile » révisée le 8 décembre 2026 : elle décrivait deux modèles
embarqués et un filtrage de culture retirés depuis
(`../technical-debt.md`, section « Diagnostic hors-domaine »).

```text
Photo → Flutter → TFLite → règles de qualité → conseil + historique Hive
                                                    │
                                                file locale
                                                    │ réseau + session
                                                    ▼
                                                 Supabase
Dashboard React → Supabase (images, annotations, conflits, fiches, produits)
```

## Mobile

lib/main.dart initialise Hive et l'injection puis affiche l'interface et charge
les services/modèles. Provider gère l'état ; GoRouter, la navigation.
lib/features/diagnosis/ sépare data/domain/presentation. Les autres fonctionnalités
couvrent caméra, conseils, météo et commandes.

Un seul modèle est exécuté localement : `assets/models/tomate_mais/`,
14 classes tomate et maïs plus la classe de rejet `Autre___hors_perimetre`,
entrée float32 normalisée ImageNet. Prétraitement
selon type et dimensions du tenseur lus dans le modèle, déquantification si
nécessaire, traitement des probabilités, puis un signal d'incertitude
(confiance, marge, entropie) qui demande une confirmation humaine sans
remplacer le diagnostic. Ne pas appliquer un second softmax à une sortie déjà
probabiliste.

Le modèle manioc et la fusion multi-modèles ont été retirés, ainsi que le
filtrage de culture et le rejet « fond sans feuille » : ils arbitraient un
résultat sans pouvoir corriger le défaut réel. Le refus appartient au modèle :
quand sa classe de rejet sort en tête, l'écran affiche « Culture non reconnue »
sans confiance ni traitement. Ce refus reste partiel (`../technical-debt.md`,
ML-02, ML-05, ML-06).

Depuis le 11 décembre 2026, l'agriculteur déclare la plante avant la photo
(tomate, maïs ou autre). Une autre plante n'est pas analysée ; un label du
modèle d'une autre culture que celle déclarée est présenté comme un refus. La
culture vient de l'agriculteur, pas d'une sortie du modèle : ce n'est pas un
détecteur de culture (`../decisions/0002-declaration-de-culture.md`).

La synchronisation exige actuellement une session ; son contrat diffère du SQL
versionné. Une demande experte locale ne prouve pas sa réception par le dashboard.

## Recensement Android

Un canal Flutter programme un Worker Kotlin WorkManager. Il conserve un UUID hors
sauvegardes et envoie une inscription minimale sans compte, indépendamment du
diagnostic. Voir [le contrat](../contracts/app-installations.md).

## Dashboard et SQL

React/Vite : doctagri-dashboard/. Historique d'annotation : dashboard/supabase/.
Historique mobile : supabase/. Des tables communes diffèrent : leur convergence
reste une décision explicite, pas une application automatique des deux ensembles.

## Croissance

Les packages Melos ne portent pas encore toute l'application. Consolider les
frontières dans lib/ avant d'extraire des modules réellement réutilisés.
Performance, couverture, précision et charge doivent être mesurées.
Voir [l'état du projet](../project-status.md).

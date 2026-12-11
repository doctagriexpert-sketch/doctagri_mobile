# ADR 0002 — Demander la plante à l'agriculteur avant la photo

Statut : adopté, 11 décembre 2026. Filet provisoire, à réexaminer quand un
modèle réentraîné aura été mesuré au champ (voir « Condition de révision »).

## Contexte

Le modèle embarqué (`assets/models/tomate_mais/`, 15 classes) annonce une
maladie de la tomate ou du maïs sur 60 % des photos du Togo qui ne montrent ni
l'une ni l'autre : 45 sur 75, dont 11 maniocs sur 15, lus 7 fois
« Helminthosporiose du maïs » (mesure du 10 décembre 2026, ML-02 dans
`docs/technical-debt.md`). Le refus appartient au modèle, par sa classe
`Autre___hors_perimetre`, et il ne refuse bien que ce qui ressemble à ses
exemples (ML-05). Un réentraînement est en cours, mais il faut un filet
immédiat qui ne dépende pas du modèle.

Le défaut a un coût direct : un agriculteur qui photographie son manioc se voit
proposer un fongicide pour le maïs.

Dans la grande majorité des cas, l'agriculteur sait ce qu'il photographie. Ce
qu'il sait, le modèle ne peut pas le deviner de façon fiable aujourd'hui.

## Options examinées

- **Attendre le modèle réentraîné.** Laisse le faux diagnostic en place pendant
  la collecte, l'entraînement et la mesure terrain, sans date connue.
- **Régler un seuil de confiance, de marge ou d'entropie.** Écarté : ces seuils
  mesurent l'incertitude à l'intérieur des 14 classes, pas le fait qu'une plante
  n'en relève pas. À 77 % sur 14 classes, aucun ne déclenche (ML-02).
- **Réintroduire un détecteur de culture, une fusion multi-modèles ou un rejet
  « background ».** Écarté : retirés le 8 décembre 2026 parce qu'ils
  arbitraient un résultat à partir de sorties de modèles sans pouvoir corriger
  le défaut, et rendaient le comportement imprévisible.
- **Demander la plante à l'agriculteur avant la photo.** Retenu.

## Décision

Avant la photo, l'écran caméra affiche trois grands boutons utilisables sans
savoir lire : « Tomate » (🍅), « Maïs » (🌽), « Autre plante » (🌿), avec la
question lue à voix haute sur demande. Les emojis sont ceux des fiches de
conseils par culture.

- **Autre plante** : aucune photo, aucune inférence. L'écran de refus existant
  (`OutOfScopeResult`, fiche `Autre___hors_perimetre`) dit que DoctAgri ne
  diagnostique que la tomate et le maïs et renvoie vers un agent agricole de
  l'ICAT. Rien n'est enregistré : sans photo ni réponse du modèle, il n'y a rien
  à revoir dans l'historique, et la synchronisation exige une image.
- **Tomate ou maïs** : photo et inférence normales, puis règle pure
  `decideOutcome` (`lib/features/diagnosis/domain/entities/crop_declaration.dart`) :
  - classe de rejet → refus du modèle, comme avant ;
  - label `Tomato___*` ou `Corn___*` d'une autre culture que celle déclarée, ou
    label de culture inconnue → refus pour non-correspondance : « La photo ne
    ressemble pas à une feuille de maïs. Reprenez la photo d'une feuille
    seule… ». Jamais de nom de maladie, de confiance, de gravité ni de
    traitement, à l'écran comme à la voix ;
  - sinon → résultat du modèle inchangé.

La déclaration ne peut que refuser : elle ne fait jamais apparaître une maladie
que le modèle n'a pas nommée, et ne change jamais le résultat quand les cultures
concordent.

Un refus pour non-correspondance est enregistré dans l'historique local comme un
refus (« Aucun diagnostic : photo à reprendre », sans confiance). Il garde la
réponse réelle du modèle (`rawModelLabel`) pour qu'on puisse mesurer ce que le
modèle a dit. La déclaration est un nouveau champ Hive nullable
(`DiagnosisResult.declaredCropKey`, index 12) ; les anciens enregistrements se
relisent sans déclaration et gardent leur comportement d'origine.

Il **n'est pas synchronisé** vers Supabase. Le serveur ne connaît pas la
déclaration et son contrat est incertain (DATA-01) : il recevrait une ligne dont
le seul champ lisible par une machine, `raw_model_label`, nomme une maladie qui
n'a jamais été montrée. Rien n'est ajouté au contenu synchronisé.

### Pourquoi ce n'est pas un détecteur de culture

Un détecteur de culture déduit la culture d'une sortie de modèle et s'en sert
pour arbitrer le résultat. Ici, la culture vient de l'agriculteur, avant la
photo, et la sortie du modèle n'est jamais utilisée pour la choisir ni pour la
corriger. Le modèle n'est pas modifié, aucun seuil n'est ajouté ou réglé, et
aucun second modèle n'est exécuté. La seule lecture du label est son préfixe
(`Tomato___`, `Corn___`), comparé à une réponse humaine.

## Conséquences et validation

**Ce que cela corrige.** Le cas où l'agriculteur sait ce qu'il photographie et
le dit : le manioc déclaré « Autre plante » ne passe plus par le modèle. Le cas
où une feuille de tomate est lue comme une maladie du maïs, ou l'inverse, est
refusé au lieu d'afficher un traitement pour la mauvaise culture.

**Ce que cela ne corrige pas.**

- Un agriculteur qui se trompe ou qui répond au hasard : du manioc déclaré
  « Maïs » et lu « Helminthosporiose du maïs » reçoit toujours ce diagnostic.
  C'est précisément le faux diagnostic de l'essai d'origine ; la protection
  dépend de la réponse de l'agriculteur.
- Un mauvais diagnostic à l'intérieur de la bonne culture (mildiou lu à la place
  de la septoriose, par exemple).
- Une image sans feuille déclarée « Tomate » qui reçoit « Mildiou de la
  tomate » (ML-06).
- Les refus pour non-correspondance ne remontent pas au serveur : ils ne
  serviront à mesurer le modèle que si l'historique local est relevé.

**Coût.** Un geste de plus avant chaque photo. Les messages de refus par
déclaration n'existent qu'en français, comme la fiche de rejet.

**Vérifié.** Règle, explication vocale, politique d'enregistrement et relecture
d'un enregistrement Hive écrit par l'ancien adaptateur : tests unitaires
(`test/unit/features/diagnosis/crop_declaration_test.dart`), et tests de widget
du sélecteur (`test/unit/features/camera/crop_selector_test.dart`). Un test
échoue si la règle de non-correspondance est neutralisée.

**Non vérifié.** Rendu et parcours sur téléphone, lisibilité des emojis sur les
appareils du terrain, compréhension du choix par des agriculteurs peu lettrés,
part des agriculteurs qui choisissent la bonne plante.

**Condition de révision.** Réexaminer quand un modèle réentraîné refusera,
mesuré par `ml/pipeline/13_evaluer_terrain.py` puis à l'essai au champ, la
grande majorité du manioc et des autres cultures du Togo : la question pourra
alors être retirée si le geste supplémentaire coûte plus qu'il ne protège. À
réexaminer aussi si des essais montrent que les agriculteurs choisissent souvent
la mauvaise plante.

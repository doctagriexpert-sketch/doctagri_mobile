# Dette technique suivie

État initial : 2 octobre 2026. P1 = bloque une capacité ou sa livraison fiable ;
P2 = nuit à la maintenance. Responsable à attribuer lors de la prise en charge,
pas de personne ou d'échéance fictive.

| ID | Priorité | Constat | Critère de résolution |
|---|---|---|---|
| DATA-01 | P1 | Payload mobile `diagnoses` incompatible avec migrations | Test d'insertion depuis le client sur schéma reconstruit + lecture de retour |
| DATA-02 | P1 | Deux historiques Supabase avec tables communes | ADR de convergence, inventaire du serveur cible, migration testée avec données |
| AUTH-01 | P1 | Sync exige session ; UI OTP non raccordée | Parcours choisi et testé, sans imposer un compte au diagnostic local |
| EXPERT-01 | P1 | Demandes de validation locales non reliées de bout en bout | Demande mobile visible et traitable par expert, résultat récupéré |
| ML-01 | P1 | Heuristiques et seuils partiellement non calibrés | Corpus terrain autorisé et étiqueté, métriques par culture, abstention mesurée |
| INSTALL-01 | P1 | Recensement non déployé et non testé physiquement | Migration/test SQL + APK signé + essais fermeture/redémarrage/réseau |
| INSTALL-02 | P2 | Inscription publique falsifiable et conservation non décidée | Protection contre abus testée et durée/purge validées avant diffusion large |
| PAY-01 | P1 avant paiement réel | PSP/webhook absent | Confirmation serveur authentifiée et test des reprises ; aucun succès fictif |
| MOD-01 | P2 | Packages Melos largement vides | Extraire seulement les modules utiles avec tests/consommateurs, ou retirer les squelettes |
| OBS-01 | P2 | Monitoring annoncé mais non démontré | Outil choisi, événements minimaux, accès et alertes vérifiés |
| QA-01 | Résolue localement | Contrôles locaux complets réussis le 13 octobre 2026 | Voir le rapport de correction ; CI distante non exécutée |
| QA-02 | P2 | Avertissement React Compiler pour TanStack Virtual et bundle dashboard de 517 ko | Compatibilité de la virtualisation vérifiée avant activation du compilateur ; découpage du bundle mesuré |

Pour ajouter une dette : fournir une preuve (fichier, test ou mesure), l'impact,
un critère de résolution et le lien de tâche/PR s'il existe. Lorsqu'elle est
résolue, consigner la preuve ; ne pas la fermer parce qu'un fichier a été créé.

QA-01 est désormais mesurée : 112 tests Flutter et 8 tests React réussis,
5 diagnostics Flutter, formatage à reprendre et 13 erreurs ESLint / 2 avertissements.
Voir [le rapport initial](verification/2026-10-02-engineering-foundation.md).

QA-01 : les erreurs bloquantes sont corrigées sans désactivation de règle.
Voir [la vérification du correctif](verification/2026-10-13-pre-push-fixes.md).


## Terra-orbit — constat et correction du 14 novembre 2026

- **TERRA-DATA (corrigé localement)** : anciennes réponses régionales, continuité sèche sur trous de données, températures fictives et humidité de secours non signalée. Preuves : `terra_orbit/web/tests/audit-regressions.test.cjs`. États liés aux coordonnées, valeurs nulles conservées, acquisition sol indépendante des onglets, scénario manuel explicite.
- **TERRA-MODEL (P1 avant usage terrain)** : `simulationEngine.ts` reste heuristique ; surface 0–1 cm, NDVI hypothétique, pente régionale et pluie saisonnière constante. Résolution 30 m, humidité racinaire, rendements et scoring financier non validés. Résolution : corpus parcellaire mesuré, calibration et comparaison avec une référence, incertitudes publiées.
- **TERRA-PYTHON (P2)** : moteurs Python et web divergents ; secours Python synthétique et entrées sol fixes. Résolution : choisir le moteur de référence puis tests de parité et provenance bout en bout. Ne pas annoncer une parité actuelle.
- **TERRA-DELIVERY (P1 avant service réel)** : SMS/USSD, paiements, assurance et traductions locales sont des démonstrations. Résolution : intégrations opérateurs testées, validation linguistique, décisions confirmées par les systèmes responsables. Les pitches historiques sont signalés comme non probants.

## Terra-orbit — réaudit du 15 novembre 2026

L'audit technique de préparation au jury recense les reproductions et les critères de résolution. Il remplace le statut antérieur uniquement sur les points explicitement rouverts ci-dessous.

- **TERRA-DATA (P1, rouvert)** : `web/src/app/page.tsx:74–97` réintroduit des constantes automatiques sans mode manuel ; résultats affichés quand les deux fournisseurs échouent. Résolution : provenance explicite et test de panne sans résultats implicites (A1).
- **TERRA-CMR (P1)** : `DownscalingPanel.tsx` conserve les granules précédents après erreur et affiche un succès ; les métadonnées ne sont pas des mesures ingérées. Résolution : états liés aux coordonnées, erreurs visibles et distinction catalogue/calcul (A2–A3).
- **TERRA-JURY (P1 avant soumission)** : documents revendiquant note, nomination et autorité de juge non attestées ; description HTML promettant du 30 m. Résolution : dossier conforme aux capacités démontrées, sources et limites par promesse (A3–A4).
- **TERRA-LOCATION (P2)** : homonymes sélectionnés par nom, GPS hors Togo accepté et précision non mesurée affichée. Résolution : identifiants uniques, validation géographique commune, provenance et précision explicites (A5).
- **TERRA-AUDIO (P2)** : bouton « Écouter » du simulateur affichant seulement un texte fixe. Résolution : lecture du conseil courant vérifiée ou fonction renommée en aperçu (A6).
- **TERRA-QA (P2)** : lint non configuré, absence de job Terra Orbit dans les workflows examinés et test de page acceptant le secours silencieux. Résolution : contrôles non interactifs, scénarios d'erreur et version de démonstration reproductible (A7–A8).
- **TERRA-COMPARE (P1 avant démonstration des gains)** : les nouvelles cartes de recommandations omettent la météo transmise au scénario principal ; une même rotation donne 45,2 contre 51,7 dans la reproduction avec sécheresse. Résolution : contexte identique pour tous les appels et test d'égalité des résultats pour le plan actif, avec météo complète. Séquences et écarts documentés dans les contrats de simulation.

## Diagnostic hors-domaine — constat et table rase du 8 décembre 2026

Essais terrain sur feuilles de manioc : l'application a répondu
« Helminthosporiose du maïs » à 77 % de confiance, avec le badge « Résultat
fiable », une gravité GRAVE et une recommandation de fongicide
triazole/strobilurine. Aucun essai sur manioc n'a donné de résultat correct.

- **ML-02 (P1, non résolue)** : le modèle `tomate_mais` est à monde fermé.
  Ses 14 classes sont toutes `Corn___*` ou `Tomato___*` et le softmax
  répartit obligatoirement 100 % entre elles : aucune sortie « je ne sais
  pas » n'existe. Reproduction chiffrée : à top-1 = 0,77 sur 14 classes,
  même dans le cas d'entropie maximale, `H = 0,428` (seuil 0,60), marge
  `0,752` (seuil 0,10), confiance `0,77` (seuil 0,50) — aucune abstention
  possible. Les seuils ne sont pas mal réglés : ils mesurent l'incertitude
  À L'INTÉRIEUR des 14 classes, pas le fait que la plante n'en relève pas.
  Le défaut était déjà mesuré dans le rapport d'entraînement du modèle,
  `assets/models/tomate_mais/rapport.md` : `diagnostic_sur_autres_cultures =
  0,885`. Sur des photos d'autres cultures, le modèle donne quand même un
  diagnostic dans 88,5 % des cas. Le même rapport relève
  `devine_avec_les_bords_seuls = 0,676` : en ne regardant que les bords de
  l'image, on retrouve la classe dans 68 % des cas. Les 96,8 % d'exactitude
  sont donc en partie une lecture du fond uniforme de PlantVillage, ce qui
  explique l'écart avec le comportement au champ. Ces deux chiffres n'étaient
  remontés ni dans la documentation du projet ni dans l'application.
  Résolution engagée : classe `Autre___hors_perimetre` entraînée dans le
  modèle lui-même. Le corpus terrain est assemblé par
  `ml/pipeline/12_build_autre_corpus.py` : 80 photos du Togo hors périmètre,
  rangées en sous-dossiers par groupe de culture, dont **15 de manioc** dans
  le groupe `manioc`. Deux photos où le manioc n'est qu'un élément (mélange
  avec de la laitue, hésitation avec un *Cleome*) sont isolées dans
  `manioc-incertain` et ne comptent pas dans la mesure : sur un effectif
  aussi petit, deux photos déplacent le résultat de plus de dix points.
  Le notebook est adapté et vérifié statiquement et par exécution de ses
  blocs nouveaux sur données fabriquées, mais **l'entraînement n'a pas été
  exécuté** : il exige le jeu PlantVillage complet, absent en local, et sera
  lancé dans Google Colab par le porteur du projet.

  Critère de résolution, en trois mesures distinctes qu'il ne faut pas
  confondre :

  1. `diagnostic_sur_autres_cultures` — part des photos de cultures
     PlantVillage **jamais vues à l'entraînement** (`Strawberry`,
     `Raspberry`, `Soybean`, `Blueberry`) sur lesquelles le modèle annonce
     quand même une maladie de la tomate ou du maïs. Même définition
     qu'avant, donc directement comparable au `0,885` du modèle actuel.
     C'est la seule des trois qui repose sur un effectif suffisant.
  2. `rejet_manioc_togo` — nombre de photos de manioc refusées sur les
     photos de manioc tombées dans le jeu de test. Avec 15 photos au total
     et donc deux ou trois au test, c'est une **indication, pas une
     mesure** : l'intervalle de confiance à 95 % couvre plusieurs dizaines
     de points. À lire comme un signal d'alerte, jamais comme une preuve.
  3. Essai terrain refait sur manioc, APK réinstallé sur le téléphone.
     C'est le seul verdict qui engage quoi que ce soit. Aucun résultat de
     notebook ne le remplace.

  Un refus prend deux formes, toutes deux correctes et comptées comme
  telles : le modèle nomme la classe de rejet, ou il s'abstient selon les
  règles de l'application. La première version de la métrique comptait un
  refus explicite comme un échec et aurait noirci le résultat ; c'est
  corrigé.

  Réserve connue sur la méthode : les photos de terrain de la classe de
  rejet sont environ 80 contre 2 400 photos de laboratoire. Elles sont
  suréchantillonnées à l'entraînement pour peser 25 % de la classe, faute de
  quoi le modèle apprendrait « hors périmètre = fond uniforme » et refuserait
  sur le fond au lieu de refuser sur la plante. Répéter quelques dizaines de
  photos n'équivaut pas à en avoir davantage : la généralisation au champ
  reste à démontrer sur appareil, et élargir le corpus terrain est la vraie
  réponse.
- **ML-03 (P2, résolue le 8 décembre 2026)** : `assets/models/registry.json`
  déclarait un modèle `cassava` actif alors que `ModelCatalog.all` ne
  chargeait que `plantVillage`, et la classe `ModelRegistry` qui lisait ce
  fichier n'était référencée nulle part. Retirés du dépôt : `model.tflite`
  (manioc), `labels.txt`, `registry.json`, le dossier `plantvillage` et
  `lib/core/ml/model_registry.dart`. `model_backup.tflite` n'était pas suivi
  par git : conservé sur disque, retiré de `pubspec.yaml` donc exclu de
  l'APK.
- **UI-01 (P2, corrigée le 8 décembre 2026)** : `ConfidenceExplanation`
  affichait « Résultat fiable — L'IA est très confiante » avec une coche
  verte dès 0,7 de confiance softmax, en ignorant `needsValidation`. La
  confiance softmax ne mesure pas la justesse sur une entrée hors domaine.
  Reformulé en « Correspondance forte », avec énoncé du périmètre réel.
- **DATA-03 (P2)** : `data/field_labels.csv` marque encore
  `in_app_catalog = oui` pour 15 photos de manioc, étiquetage hérité de
  l'époque où l'application embarquait un modèle manioc. Toute sélection
  fondée sur cette colonne exclut donc du corpus de rejet exactement les
  photos qui produisent le faux diagnostic. `12_build_autre_corpus.py`
  contourne le problème en dérivant le périmètre de la culture observée.
  Résolution : réétiqueter la colonne, ou la supprimer au profit d'une
  dérivation unique à partir de `crop`.

### Table rase du pipeline de diagnostic (8 décembre 2026)

Une première tentative de correction ajoutait une déclaration de culture
par l'utilisateur avant le diagnostic. Elle a été **retirée** : elle
supposait que l'agriculteur lise trois libellés en français pour choisir sa
culture, hypothèse que le public visé ne permet pas de faire.

Le pipeline a été ramené à un chemin unique — une image, un modèle, un
résultat — en retirant les couches qui arbitraient le résultat sans jamais
pouvoir corriger le défaut réel :

| Retiré | Raison |
|---|---|
| `lib/core/ml/culture_detector.dart` (entier) | Le détecteur heuristique utilisait la sortie du modèle suspect comme évidence de domaine : raisonnement circulaire. Sa prémisse documentée supposait un modèle à 14 cultures, remplacé par un modèle à 2 cultures sans que le détecteur soit revu. |
| Fusion multi-modèles et `_filterByDomain` | Un seul modèle est chargé : il n'y avait plus rien à arbitrer. |
| `shouldRejectAsBackground`, `isBackgroundLabel`, `backgroundProb` | Exigeaient la classe `Background_without_leaves`, absente du modèle actif. Code mort. |
| `kSupportedCultures` / `isCultureSupported` | Toutes les classes du modèle étant déjà dans le périmètre, ce filtre ne pouvait jamais déclencher. |
| `ModelCatalog.cassava`, `domainPrefixes` | Profil et métadonnée d'un modèle jamais chargé. |

`diagnosis_repository_impl.dart` passe de 792 à 468 lignes. Les corrections
de justesse de P07 — prétraitement EXIF, décodage float32/uint8, détection
anti-double-softmax — sont conservées intactes : ce sont des conditions de
lecture correcte de la sortie du modèle, pas des heuristiques de décision.

Deux fichiers de tests ont été supprimés parce que leur sujet n'existe plus :
`background_rejection_test.dart` (14 tests) et `culture_detector_test.dart`.
La suite passe de 115 à 78 tests. Ce n'est pas un assouplissement de
contrôle : le code testé a été retiré volontairement.

**Ce que la table rase ne corrige pas.** Le comportement est désormais
lisible et prévisible, mais le manioc reste diagnostiqué en maladie du maïs.
Le rejet appartient au modèle (ML-02) : tant que la classe
`Autre___hors_perimetre` n'est pas entraînée et embarquée, l'application
répondra tomate ou maïs sur n'importe quelle plante.

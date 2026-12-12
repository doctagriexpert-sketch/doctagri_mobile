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
| DOC-01 | Résolue le 8 décembre 2026 | `AGENTS.md` et `skills/` étaient ignorés par git : absents de tout clone, donc job CI `repository` rouge sur `master` depuis le 15 novembre 2026, contrôle de syntaxe Python jamais exécuté, et instructions du skill ML incorrigibles | Fichiers remis sous suivi et corrigés ; `quality.py repository` passe. Voir le détail plus bas |
| DOC-02 | P1 avant diffusion | `landing/index.html` annonce le diagnostic des maladies du manioc (CBB, CBSD, CGM, CMD), capacité que l'application n'a plus | Page alignée sur le périmètre réel (tomate et maïs), ou périmètre élargi puis mesuré avant de le promettre |
| DOC-03 | Résolue le 9 décembre 2026 | La partie 11 du notebook actif disait de mettre à jour `assets/models/registry.json`, fichier retiré du dépôt, et justifiait l'identifiant `'plantvillage'` par `culture_detector.dart`, module retiré ; la partie 7 conseillait de monter le seuil contre le hors-domaine | Cellules de texte 0, 7, 9 et 11 alignées ; cellules de code inchangées. Voir le détail plus bas |
| ML-04 | P2 | `ModelCatalog.plantVillage` garde l'identifiant `'plantvillage'` en chargeant `tomate_mais`, et trois commentaires de `lib/` décrivent encore deux modèles embarqués | Identifiant et commentaires alignés sur le modèle unique, dans un changement qui touche `lib/` |
| ML-05 | P1 avant d'embarquer le modèle réentraîné | La classe de rejet doit refuser toute culture hors tomate et maïs, mais elle ne refuse bien que ce qui ressemble à ses exemples : aucune graminée proche du maïs (sorgho, mil, riz) ni solanacée locale (piment, aubergine, gboma) dans le corpus, (le périmètre par libellé exact du script 12 est corrigé par une taxonomie le 9 décembre 2026) | Graminées et solanacées locales photographiées et présentes dans « autre » ; refus mesuré pour chaque groupe dans `rapport.md` ; correspondance de la taxonomie relue sur les libellés réels de `field_labels.csv` |
| ML-06 | P1 avant d'embarquer | Une image sans feuille (sol, ciel, mur, gris, noir) reçoit « Mildiou de la tomate » à 70-98 % de confiance et serait affichée ; défaut ancien, présent aussi dans le modèle embarqué (87-100 %) | Photos sans feuille prises au champ dans la classe de rejet, et refus mesuré sur elles par `13_evaluer_terrain.py` |
| UI-02 | Résolue le 10 décembre 2026 | Un refus du modèle (« Culture non reconnue ») s'affichait comme une maladie : confiance, « Correspondance forte », section Traitements, envoi à l'expert d'une « maladie détectée » | Écran de refus dédié, explication vocale sans pourcentage, historique sans confiance ; 14 tests. Voir le détail plus bas |
| UI-03 | P1 jusqu'à l'essai sur téléphone | Filet du 11 décembre 2026 : l'agriculteur déclare la plante avant la photo ; une réponse du modèle d'une autre culture devient un refus. Ne protège pas d'une mauvaise déclaration (manioc déclaré « Maïs »), ni d'une erreur à l'intérieur de la bonne culture ; non vérifié sur appareil | Parcours essayé sur téléphone (3 choix, refus, historique, voix) ; part des bonnes déclarations observée au champ. Voir le détail plus bas et l'ADR 0002 |
| KB-02 | Résolue le 10 décembre 2026 | La fiche `Autre___hors_perimetre` portait `name` au lieu de `method` : son chargement échouait, la base restait marquée non initialisée et la fiche n'était jamais disponible | Clé corrigée ; un test charge toutes les fiches comme l'application |
| KB-03 | Résolue le 10 décembre 2026 | `scripts/sanitize_diseases_knowledge.py` réécrivait le fichier de connaissances dès son lancement, sans option, en défaisant les sources et 3 fiches du maïs corrigées depuis | Simulation par défaut ; écriture seulement avec `--ecraser-les-fiches-corrigees` |
| LIC-01 | P2 | Attribution affichée depuis le 11 décembre 2026 : écran « À propos et sources des données » (accueil), citation PlantVillage et 1 650 auteurs iNaturalist avec leur licence (`assets/data/credits_photos.txt`, contrôlé par un test contre `ml/models/tomate_mais/attribution_photos_terrain.csv`). Reste ouvert : l'effet du partage à l'identique (CC-BY-SA, 990 photos) sur un modèle distribué n'a pas été examiné | Décision écrite sur CC-BY-SA, ou réentraînement sans ces 990 photos |
| ML-07 | P1 | Le diagnostic à l'intérieur de la tomate et du maïs ne tient pas hors du laboratoire : sur 851 feuilles en conditions réelles, le modèle du 10 décembre affiche une mauvaise maladie pour 51 % d'entre elles, celui du 11 décembre en refuse 73 % et se trompe encore sur 16 % | Photos de champ de tomate et de maïs du Togo, maladie étiquetée par un agronome, dans l'entraînement des 14 classes ; mesure sur des photos de champ réservées |
| KB-01 | P2 | 31 des 46 fiches de `diseases_knowledge.json` ne correspondent à aucune classe du modèle actif, et sont quand même envoyées à la traduction NLLB au démarrage | Périmètre de `getAllDiseases()` décidé : filtrer la préparation des traductions sur les classes du modèle, ou retirer les fiches orphelines en conservant le contenu sourcé |
| DATA-04 | P2 | Les fichiers de `data/` relevés comme contenant des références périmées n'ont pas pu être examinés : dossier ignoré par git, absent du clone | Fichiers vérifiés sur le poste du porteur de projet, ou `data/` acté comme artefact de travail hors documentation |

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
- **TERRA-MODEL (P1 avant usage terrain)** : `simulationEngine.ts` reste heuristique ; surface 0–1 cm ; végétation MODIS, pente SRTM et réserve SoilGrids lues au point, sans validation de terrain (SoilGrids est une carte prédite à 250 m) ; eau de départ du premier mètre NASA SMAP L4 (modèle à 9 km), non comparée à des mesures au Togo. Résolution 30 m, humidité racinaire, rendements et scoring financier non validés. Résolution : corpus parcellaire mesuré, calibration et comparaison avec une référence, incertitudes publiées.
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

## Terra-orbit — corrections du 11 décembre 2026

Preuves : `terra_orbit/web/tests/demo-coherence.test.cjs` (7 tests en échec avant correction, tous réussis après).

- **TERRA-COMPARE (corrigé)** : les cartes de recommandation calculaient avec une réserve de 55 % au lieu de celle du scénario principal. Elles reçoivent maintenant le même contexte ; l'ancien test ne le voyait pas, il utilisait lui aussi 55 %.
- **TERRA-CACHE (corrigé)** : la route sol renvoyait 502 au premier appel après une période sans visite (entrée de cache périmée). Vérifié sur un build de production avant et après.
- **TERRA-SAISON (corrigé)** : la saison sèche normale était comptée comme une poche de sécheresse. Le calendrier reste celui de la région, mois par mois : il ne connaît pas le début réel des pluies de l'année.
- **TERRA-PLUIE (corrigé, limite ouverte P1 avant usage terrain)** : la pluie des saisons simulées était une moyenne annuelle étalée sur 365 jours ; elle vient maintenant de 20 ans de pluie satellite journalière NASA IMERG, avec le stress hydrique FAO-56 (`web/tests/nasa-rain-history.test.cjs`). Reste ouvert : IMERG ayant trois mois de retard, le conseil de semis et la détection de sécheresse des 30 derniers jours utilisent PRECTOTCORR, qui ne voit que 8 à 24 % des jours secs des pluviomètres ; une sécheresse en cours peut donc être manquée. Le mois de semis est choisi sur l'eau seule. Résolution : source de pluie récente comparée aux stations, puis calendrier de semis validé par un agronome.
- **TERRA-PRIX (corrigé, limite ouverte P2)** : les prix de départ étaient annoncés « ANSAT » sans source ; le maïs à 250 FCFA/kg contre 146 relevés dans les Savanes. Prix du PAM par région désormais (`web/tests/market-prices.test.cjs`). Reste ouvert : prix de détail et non prix producteur, soja biologique valorisé au prix conventionnel, igname, coton et manioc non vérifiés. Résolution : prix bord-champ des filières.
- **TERRA-CREDIT (corrigé, limites ouvertes P1 avant usage réel)** : le score de crédit web reposait sur un défaut de 22,5 % et des taux de 9,5 à 16,5 % sans source, et sur l'eau du sol du jour : à Dapaong, le même projet obtenait 250 000 ou 0 FCFA selon la semaine de consultation, pour une culture semée des mois plus tard. Remplacé par la capacité de remboursement année par année (`web/tests/repayment.test.cjs`). Reste ouvert : revenus bruts sans coût des intrants (source à trouver) ; aucune donnée de remboursement réelle ; l'application Python garde l'ancien score (`fintech/credit_risk_scorer.py`, voir TERRA-PYTHON) ; l'assurance reste à curseurs. Résolution : coûts d'intrants sourcés, historiques de remboursement d'une institution partenaire, indice d'assurance IMERG vérifié sur 20 ans.
- **TERRA-JETON (P2 avant démonstration)** : SMAP dépend d'un jeton NASA Earthdata qui expire après 60 jours ; expiré ou absent en production, la page retombe sur l'hypothèse de surface (annoncée). Résolution : renouveler le jeton dans `web/.env.local` et chez l'hébergeur, ou passer par un compte de service.
- **TERRA-SEMIS (corrigé à l'affichage, P1 avant usage terrain)** : l'application pouvait annoncer « seuil hydrique atteint » après 30 jours sans pluie. Le verdict est confronté à la pluie et la valeur n'est plus présentée comme l'eau des racines. Depuis le 11 décembre 2026, la réserve initiale (zone racinaire) et le lit de semence (0–5 cm) viennent de NASA SMAP L4 ; Open-Meteo, qui voyait un sol saturé à Dapaong après 30 jours secs, ne sert plus qu'en secours (contradiction alors encore possible et signalée). Reste ouvert : SMAP n'est validé par aucune mesure au Togo et a 3 jours de retard. Résolution : mesures de sol sur parcelles.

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

  **Premier entraînement, 9 décembre 2026** (modèle
  `tomate-mais-2026-12-09-9855aca2`, non embarqué). Mesuré dans le notebook
  puis revérifié ici sur le `.tflite` reçu, avec le prétraitement et les
  règles de l'application :
  - dans le périmètre : 97,1 % d'exactitude sur 2 559 photos de test, au
    niveau du modèle embarqué (96,8 %) ; 82 bonnes classes sur 84 photos
    PlantVillage retéléchargées, ce qui confirme que le `.tflite` et le
    prétraitement de l'application donnent les mêmes réponses que le
    notebook (ces photos ont pu servir à l'entraînement : ce n'est pas une
    mesure d'exactitude) ;
  - cultures PlantVillage jamais vues : faux diagnostic 12,8 % contre 88,5 %
    pour le modèle embarqué. Revérifié sur 30 autres photos de ces cultures :
    26 refusées, contre 2 pour le modèle embarqué. L'objectif du notebook
    (moins de 10 %) n'est pas atteint ;
  - **manioc du Togo : non mesuré.** `repartition.json` ne contient aucune
    photo de terrain : l'archive `autre_terrain.zip` n'a pas été fournie, et
    l'avertissement du notebook est passé inaperçu ;
  - **classe de rejet sous-alimentée** : environ 475 photos de laboratoire au
    lieu des quelque 2 300 prévues. La cellule de téléchargement plafonnait
    toutes les cultures hors tomate et maïs à `HORS_SUJET_PAR_CLASSE` (25),
    y compris celles qui nourrissent la classe « autre ». Défaut présent
    depuis l'ajout de la classe, corrigé le 9 décembre 2026 ; le notebook
    s'arrête aussi dès le début si l'archive de terrain manque
    (`EXIGER_TERRAIN`).
  Puisque aucune photo du Togo n'a servi à cet entraînement, toutes peuvent
  le mesurer sans biais : `ml/pipeline/13_evaluer_terrain.py` le fait,
  culture par culture, et mesure aussi les vrais maïs et tomates refusés à
  tort. C'est la mesure à faire avant de décider d'embarquer ce modèle. Elle
  ne sera plus possible à l'identique après un réentraînement qui utilise
  ces photos : le script écarte alors celles vues à l'entraînement.

  **Embarqué le 10 décembre 2026**, dans la version 1.0.4+5. Raison : sur
  toutes les mesures disponibles il fait au moins aussi bien que le modèle
  précédent — même exactitude sur la tomate et le maïs, faux diagnostic sur
  des cultures jamais vues ramené de 0,885 à 0,128, images sans feuille lues
  avec une confiance un peu moindre — et son seul mode d'échec nouveau, un
  vrai maïs ou une vraie tomate refusés, ne fait acheter aucun produit.
  ML-02 n'est **pas** résolue pour autant : le critère reste la mesure sur les
  photos du Togo (`13_evaluer_terrain.py`), puis l'essai au champ sur manioc
  avec cet APK.

  **Filet du 11 décembre 2026** : l'agriculteur déclare la plante avant la
  photo, et une réponse d'une autre culture devient un refus (UI-03,
  [ADR 0002](decisions/0002-declaration-de-culture.md)). Il ne change ni le
  modèle ni la mesure ci-dessous, et ne résout pas ML-02 : il ne protège que
  l'agriculteur qui déclare correctement sa plante.

  **Mesure terrain, 10 décembre 2026** (`13_evaluer_terrain.py` sur le poste
  du porteur de projet, modèle `9855aca2`, aucune photo du Togo vue à
  l'entraînement, 79 photos mesurées, 15 ambiguës écartées) :

  | Groupe | Photos | Refusées | Faux diagnostic |
  |---|---|---|---|
  | Manioc (critère ML-02) | 15 | **4** (11 % à 52 %) | 11, dont 7 « Helminthosporiose du maïs » |
  | Laitue | 29 | 15 | 14, dont 10 « Mildiou de la tomate » |
  | Oignon | 7 | 3 | 4 |
  | Sans plante | 5 | 1 | 4 |
  | Autres (basilic, amarante, niébé, gombo, mélanges…) | 19 | 7 | 12 |
  | **Total hors périmètre** | **75** | **30 (40 %, 30 % à 51 %)** | **45** |
  | Maïs (dans le périmètre) | 4 | — | 1 bonne culture, 2 mauvaises, 1 abstention |

  Le refus appris sur des feuilles de laboratoire **ne se transpose pas au
  champ** : 87 % de refus sur des cultures PlantVillage jamais vues, 40 % sur
  les photos du Togo. Le faux diagnostic de l'essai terrain d'origine — manioc
  lu comme helminthosporiose du maïs — se reproduit 7 fois sur 15. Aucune
  photo de tomate de terrain n'existe dans le corpus, et les 4 photos de maïs
  ne disent rien de fiable sur le diagnostic dans le périmètre au champ, sinon
  qu'il est mauvais sur ces 4. Ce modèle ne satisfait pas ML-02 ; il n'est pas
  à distribuer comme une correction du manioc.

  **Modèle du 11 décembre 2026, embarqué** (`tomate-mais-2026-12-11-731e20fa`). Réentraîné dans le
  conteneur par `15_entrainer_local.py`, qui exécute le notebook corrigé tel
  quel. La classe de rejet a appris 2 280 photos PlantVillage et 7 460 photos de
  champ iNaturalist (manioc, sorgho, mil, riz, piment, aubergine, gombo, niébé,
  igname, arachide, haricot, banane, cacao, café, coton ; CC0, CC-BY et
  CC-BY-SA lues photo par photo, attribution dans
  `ml/models/tomate_mais/attribution_photos_terrain.csv`). Aucune photo du Togo
  n'y figure : elles restent le jeu de mesure. Mesures :

  | Mesure | 10 décembre | 11 décembre |
  |---|---|---|
  | Tomate et maïs seuls (test PlantVillage) | 97,1 % | 96,9 % |
  | Cultures PlantVillage jamais vues : faux diagnostic | 12,8 % | 11,2 % |
  | 1 125 photos de champ publiques jamais vues : refusées | 34 % | 99,8 % |
  | Images unies sans feuille : lues « Mildiou » | 5 sur 5 | 4 sur 5 |

  La troisième ligne compare les deux modèles sur les mêmes photos. Elle est
  optimiste pour le modèle du 11 décembre, entraîné sur d'autres photos des
  mêmes sources ; mais le modèle du 10 décembre y fait 34 %, proche de ses
  40 % sur les photos du Togo, ce qui en fait un indicateur plausible du champ.
  Le `.tflite` (TensorFlow 2.22 et non Colab) a les mêmes opérations, aux mêmes
  versions, et la même version minimale de moteur (1.15.0) que le modèle
  précédent, qui tourne sur téléphone. Trois maladies reculent de 4 à 9 points
  de rappel (cercosporiose du maïs, tache bactérienne et acariens de la
  tomate), d'autres progressent (helminthosporiose du maïs, septoriose) ; les découpages de test diffèrent entre les deux
  entraînements, ces écarts par classe sont donc bruités.

  Un modèle B, entraîné en plus sur 800 photos de manioc au champ iCassava
  (licence non déclarée), n'est pas embarqué : décision de licence au porteur
  de projet. Il fait 8 % de faux diagnostic sur les cultures jamais vues.

  ML-02 reste ouverte : critère inchangé, mesure sur les photos du Togo avec
  `13_evaluer_terrain.py`, puis essai au champ.

  **Mesure terrain du modèle du 11 décembre 2026** (`13_evaluer_terrain.py`
  sur le poste du porteur de projet, mêmes 79 photos du Togo, jamais vues) :
  **75 photos hors périmètre refusées sur 75**, dont les 15 de manioc
  (intervalle à 95 % : 80 % à 100 %) et les 5 sans plante. Mais les **4 photos
  de maïs sont refusées aussi** : aucune n'est diagnostiquée.

  **Feuilles de tomate et de maïs en conditions réelles**, même jour : 851
  photos PlantDoc (web, étiquettes de maladie bruitées, jamais vues par aucun
  des modèles), plante déclarée juste, règles de l'application :

  | Issue | 10 décembre | 11 décembre (embarqué) | 11 décembre + iCassava |
  |---|---|---|---|
  | Bonne maladie | 24 % | 10 % | 9 % |
  | **Mauvaise maladie affichée** | **51 %** | **16 %** | **15 %** |
  | Abstention | 5 % | 2 % | 2 % |
  | Refus | 20 % | 73 % | 74 % |

  Le modèle du 11 décembre a appris que « photo de champ » signifie « autre
  plante » : toutes ses photos de champ étaient dans la classe de rejet,
  toutes ses photos de tomate et de maïs venaient du laboratoire. Il ne donne
  presque plus de faux diagnostic hors périmètre, mais il refuse la plupart
  des vraies feuilles de tomate (84 %) et un tiers de celles de maïs. Le
  modèle iCassava ne fait pas mieux : il n'est pas retenu, et la question de
  sa licence ne se pose plus. Voir ML-07 pour le défaut de fond que ces
  chiffres révèlent.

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

### Revue documentaire de la table rase (8 décembre 2026)

Relevé de toutes les références du dépôt versionné au code et aux fichiers
retirés, puis correction. Corrigés : `ml/README.md`, `README.md`,
`docs/DOCUMENTATION_TECHNIQUE.md`, `docs/DEMO_SETUP.md`,
`docs/architecture/system-overview.md`, et dans `ml/` les scripts
`diagnose.py`, `07`, `08`, `09`, `10`, `11`, la chaîne `01`–`06`, le `Makefile`
et `build_plantvillage_knowledge.py`. Conservés comme documents datés, avec une
note d'en-tête : `ml/reports/FIELD_EVALUATION_P07.md`,
`ml/reports/RAPPORT_FINAL_P07.md`, `docs/verification/2026-12-07-apk-1.0.3-build4.md`
et les migrations `dashboard/supabase/`. Les constats non corrigés sont
ci-dessous.

- **DOC-01 (résolue le 8 décembre 2026)** : `.gitignore` ignorait `AGENTS.md` et `skills/`
  (lignes 111 et 115), retirés du suivi par le commit `f2e07b0` du
  15 novembre 2026. Trois conséquences mesurées :
  1. `python scripts/quality.py repository` **échoue dans tout clone neuf**, et
     non à cause d'un changement récent : `scripts/check_docs.py` exige
     `AGENTS.md` dans sa liste de fichiers et parcourt `skills/`. Sortie :
     `AGENTS.md: fichier manquant`, `CONTRIBUTING.md: lien local absent:
     AGENTS.md`, `docs/README.md: lien local absent: ../AGENTS.md`. C'est une
     erreur préexistante, pas une régression ; elle n'a pas été contournée en
     assouplissant le contrôle.

     **Confirmé en intégration continue.** Le job `repository` de
     `.github/workflows/pr-checks.yml` fait un `actions/checkout` simple : il
     obtient donc le dépôt versionné, sans `AGENTS.md` ni `skills/`, et échoue
     avec exactement ces trois lignes. Ce n'est pas propre à une branche :
     `f2e07b0` est un ancêtre de `master`, donc **le contrôle est rouge sur
     `master` lui-même et sur toute PR**, depuis le 15 novembre 2026.

     Conséquence non évidente, et c'est la plus coûteuse : dans ce job, l'étape
     `python scripts/quality.py python` vient **après** l'étape qui échoue.
     Elle n'est donc jamais exécutée. Le contrôle de syntaxe Python du dépôt
     est éteint en CI depuis trois semaines. C'est le contexte dans lequel
     `ml/build_plantvillage_knowledge.py` a pu rester non importable du
     24 novembre au 8 décembre sans que rien ne le signale. Quelle que soit la
     résolution retenue ci-dessous, rendre ce job vert rallume ce contrôle.
  2. `skills/doctagri-ml/SKILL.md` ne peut pas être corrigé dans le dépôt alors
     que son contenu dirige un agent. Sa dernière version suivie (`f2e07b0^`)
     dit : « Les modèles uint8 embarqués reçoivent les pixels bruts », « Vérifier
     l'ordre des labels et le périmètre métier dans `culture_detector.dart` »,
     « Le modèle manioc embarqué », « sélection entre modèles ». Les quatre sont
     faux depuis le 8 décembre 2026, et la première casse le prétraitement sans
     erreur visible. `AGENTS.md` de la même version affirme de son côté que
     « les modèles quantifiés embarqués sortent déjà des probabilités » : la
     conclusion reste juste pour le modèle actif, la prémisse « quantifiés » ne
     l'est plus.
  3. Un agent qui travaille depuis un clone neuf ne voit aucune de ces règles.
  **Résolution retenue par le porteur du projet, appliquée le 8 décembre 2026 :
  versionner.** `AGENTS.md` et `skills/` sont retirés de `.gitignore` et remis
  sous suivi, à partir de leur dernière version suivie (`f2e07b0^`). Le dépôt
  étant public, ces fichiers le deviennent ; ils ne contiennent que des règles
  d'ingénierie, aucun secret ni identifiant. Les quatre affirmations périmées
  du skill ML sont corrigées, et `AGENTS.md` gagne deux repères qui manquaient :
  le modèle embarqué est unique et attend du float32, et il est à monde fermé —
  donc ne pas répondre au défaut hors-domaine par un réglage de seuil ni par la
  réintroduction des couches retirées.

  `.claude/`, `.cursor/`, `.agents/`, `.qodo/`, `skills-lock.json` et
  `*.agent.md` restent ignorés : ce sont des fichiers propres à un poste ou à
  un outil, qu'aucun contrôle n'exige.

  Preuve : `python scripts/quality.py repository` passe —
  `Liens maintenus et skills: OK` — pour la première fois depuis le
  15 novembre 2026, et `python scripts/quality.py python` passe aussi. En CI,
  l'étape Python du job `repository` n'étant plus court-circuitée, le contrôle
  de syntaxe redevient effectif.

  Une troisième voie a été écartée : rendre `AGENTS.md` facultatif dans
  `check_docs.py` aurait fait passer le contrôle au vert en laissant deux liens
  morts dans `CONTRIBUTING.md` et `docs/README.md`, c'est-à-dire exactement le
  défaut que ce contrôle existe pour attraper.

- **DOC-02 (P1 avant diffusion, non résolue)** : `landing/index.html` annonce
  en titre et en meta-description que DoctAgri « identifie les maladies du
  manioc (CBB, CBSD, CGM, CMD) ». L'application ne diagnostique que la tomate
  et le maïs, et le modèle manioc a été retiré. C'est exactement la promesse
  qui a produit l'essai terrain raté. Non corrigé ici : réécrire le
  positionnement public est une décision du porteur de projet, pas une
  correction de documentation technique. Résolution : page alignée sur le
  périmètre réel, ou périmètre élargi puis mesuré avant d'être promis.

- **DOC-03 (résolue le 9 décembre 2026)** : la partie 11
  du notebook actif, « Brancher le modèle dans l'application »
  (`ml/notebooks/doctagri_tomate_mais_notebook.ipynb`, cellule 26), contient
  deux instructions périmées. C'est le document que le porteur de projet suivra
  en sortant de Colab, donc le plus urgent des constats restants.
  1. Étape 5 : « Mettez à jour l'entrée `plantvillage` de
     `assets/models/registry.json` ». Ce fichier a été retiré du dépôt le
     8 décembre 2026 (ML-03). Il n'y a plus de registre : les métadonnées du
     modèle vivent dans `assets/models/tomate_mais/config.json`, produit par le
     notebook lui-même. L'étape est à supprimer, pas à adapter.
  2. Étape 3 : « Gardez l'identifiant `'plantvillage'` :
     `culture_detector.dart` s'en sert. » Ce module a été retiré. La
     conclusion — garder l'identifiant — reste la bonne pour ne pas élargir le
     changement, mais la raison donnée est fausse ; l'identifiant ne sert plus
     qu'aux traces de débogage (voir ML-04).
  Non corrigé le 8 décembre : `ml/notebooks/` était exclu de ce changement, un
  travail parallèle y était en cours.

  Résolution, le 9 décembre 2026, au moment de lancer l'entraînement : seules
  des cellules de texte ont été modifiées, le script de correction vérifiant
  que les cellules de code restaient identiques octet pour octet.
  - Cellule 0 (présentation) : annonce la quinzième classe et ajoute une
    section « Avant de lancer » qui exige `autre_terrain.zip`, produit par
    `ml/pipeline/12_build_autre_corpus.py --zip`. Sans cette archive le
    notebook tourne mais la classe de rejet n'apprend que des fonds de
    laboratoire ; l'ancien texte disait « rien à modifier pour un premier
    essai ».
  - Cellule 17 (partie 7) : citait la pomme de terre et le poivron comme
    cultures de test, alors qu'elles entraînent désormais la classe de
    rejet, et conseillait de « monter `SEUIL_MINIMUM` » contre les faux
    diagnostics hors domaine — exactement la réponse que ML-02 écarte.
  - Cellule 21 (partie 9) : un dossier `autre` attend « Culture non
    reconnue » ou l'abstention, et ne doit pas reprendre les photos de
    `autre_terrain.zip`, déjà vues à l'entraînement.
  - Cellule 26 (partie 11) : réécrite sur la disposition actuelle. Le dossier
    est déjà déclaré et chargé ; passer à 15 classes ne demande aucun code ;
    lire le rapport avant d'embarquer ; remplacer les cinq fichiers ensemble ;
    plus de registre ; essai au champ sur manioc comme seul verdict.

- **ML-04 (P2, non résolue)** : écarts de nommage et de commentaires dans
  `lib/`, non corrigés parce que ce changement ne touche pas `lib/`.
  `lib/core/ml/model_manager.dart:169` déclare `id: 'plantvillage'` pour un
  profil qui charge `assets/models/tomate_mais/`. Cet identifiant ne sert
  qu'aux traces de débogage : il n'est ni persisté dans Hive ni envoyé à
  Supabase, donc le renommer ne touche aucune donnée. Trois commentaires
  décrivent encore un dépôt à deux modèles :
  `lib/core/ml/model_manager.dart:142` (« Les deux modèles embarqués (cassava,
  plantvillage) exportent un softmax final »),
  `lib/core/ml/model_manager.dart:59` et
  `lib/features/diagnosis/data/repositories/diagnosis_repository_impl.dart:48`
  (« cassava 6 vs plantvillage 39 »). Le code qu'ils commentent est correct ;
  seuls les exemples chiffrés sont périmés — sur 14 classes, un double softmax
  ramène 99 % à environ 17 %, pas à 7 %. Résolution : identifiant et
  commentaires alignés, avec les tests qui les couvrent.

- **ML-05 (P1 avant d'embarquer le modèle réentraîné, non résolue)** : le
  but fixé par le porteur de projet le 9 décembre 2026 est que le modèle
  refuse **toute** culture autre que la tomate et le maïs, pas seulement le
  manioc. La classe `Autre___hors_perimetre` est construite pour cela —
  toutes les cultures PlantVillage hors périmètre, sauf quatre réservées au
  test, et toutes les photos de terrain hors périmètre — mais un classifieur
  ne refuse de façon fiable que ce qui ressemble à ce qu'il a vu dans cette
  classe. Deux trous et une fragilité :
  1. **Graminées.** Le sorgho, le mil, le riz et la canne à sucre ressemblent
     au maïs, sont courants au Togo, et PlantVillage n'en contient aucun. Le
     corpus de terrain relevé dans `FIELD_EVALUATION_P07.md` n'en nomme
     aucun. Une feuille de sorgho a toutes les chances d'être lue
     comme un maïs : c'est le même défaut que le manioc, sur une plante
     encore plus proche. Seule trace dans le dépôt : le libellé
     « Mais (jeune) / graminee (a confirmer) », que le script 12 écarte
     justement parce qu'il est ambigu. Le rapport cite des adventices
     sans préciser lesquelles ; certaines peuvent être des graminées.
  2. **Solanacées locales.** Piment, aubergine et gboma ressemblent à la
     tomate ; PlantVillage n'apporte que le poivron et la pomme de terre.
  3. **Périmètre par libellé exact.** `ml/pipeline/12_build_autre_corpus.py`
     ne reconnaît comme maïs que le libellé `Mais` (`IN_SCOPE_CROPS`), et
     aucun libellé de tomate. Un maïs ou une tomate saisi autrement dans
     `data/field_labels.csv` partirait dans « autre » et apprendrait au modèle
     à refuser ce qu'il doit diagnostiquer. Non vérifiable ici : `data/` est
     absent du clone. Le notebook écarte désormais tout groupe de terrain dont
     le nom évoque la tomate ou le maïs, et le signale — c'est un filet, pas
     une correction du script.
     **Corrigé le 9 décembre 2026** : `ml/pipeline/taxonomie_cultures.py`
     ramène chaque libellé à un nom canonique (`Mais`, `Tomate`, `Manioc`,
     `Sorgho`...) et à un statut — `perimetre`, `autre` ou `ambigu` — et le
     script 12 n'utilise plus que lui. Effets mesurés sur un jeu fabriqué
     reprenant les libellés réels : `Maïs`, `Mais (jeune)` et `Mais_jeune`
     sont du maïs ; `Tomate/Piment` est désormais ambigu au lieu de partir
     dans « autre » ; `Indetermine (plantule)` aussi, puisqu'une plantule
     indéterminée peut être une jeune tomate. 11 tests dans
     `ml/pipeline/tests/`, exécutés par `quality.py repository`. Reste à
     relire la correspondance affichée par le script 12 sur les vrais
     libellés, absents du clone.
  Ce qui a été fait le 9 décembre : le notebook mesure le refus pour chaque
  groupe de terrain présent dans le test, l'écrit dans `config.json`
  (`rejet_terrain_par_groupe`) et dans `rapport.md`, et sa présentation
  explique comment ajouter une culture à « autre ». Vérifié par exécution des
  blocs modifiés sur données fabriquées, sans TensorFlow ; l'entraînement réel
  n'a pas été exécuté.
  Progrès du 11 décembre 2026 : la classe de rejet du modèle embarqué a
  appris des photos de champ iNaturalist de sorgho (580), riz (44), mil (29),
  piment (799) et aubergine (556). Toutes les photos de test de ces groupes
  sont refusées (sorgho 96/96, piment 115/115, aubergine 81/81, riz 6/6,
  mil 4/4 ; photos des mêmes sources), mais riz et mil restent
  trop peu nombreux, aucune photo de gboma ni de canne à sucre n'a été
  trouvée sous licence claire, et rien n'est mesuré au Togo.
  Critère de résolution : photos de terrain de graminées et de solanacées
  locales ajoutées à `field_labels.csv` et présentes dans l'archive ; chaque
  groupe refusé dans `rapport.md` ; correspondance de la taxonomie relue sur
  les libellés réels de `field_labels.csv` ; puis essai au champ sur au moins une graminée en plus du
  manioc.

- **ML-06 (P1 avant d'embarquer, non résolue)** : une image sans feuille
  reçoit un diagnostic confiant. Confirmé sur de vraies photos le
  10 décembre 2026 : 4 des 5 photos de terrain sans plante reçoivent une
  maladie (voir la mesure terrain sous ML-02). Mesure du 9 décembre 2026 sur des images
  synthétiques unies (gris, blanc, noir, vert, brun terre) : « Mildiou de la
  tomate » à 70-98 % avec le modèle `9855aca2`, et 87-100 % avec le modèle
  embarqué ; les trois seuils de l'application sont au vert dans tous les cas,
  donc le diagnostic serait affiché. Ce n'est pas une régression, c'est un
  défaut ancien que la classe de rejet ne couvre pas : elle n'a vu que des
  feuilles. Une image unie n'est pas une photo réelle, et la mesure ne dit pas
  ce que donne une vraie photo de sol ; elle montre seulement que rien
  n'apprend au modèle qu'« aucune feuille » existe. Le dossier
  `Background_without_leaves` de PlantVillage n'est pas dans `raw/color`, et
  le groupe de terrain `sans-plante` compte quelques photos seulement.
  Résolution : photographier au champ sol nu, mains, ciel, outils, murs ;
  les étiqueter `Aucune (sol)`, `Aucune (main)`… (la taxonomie les range dans
  `sans-plante`, donc dans la classe de rejet) ; mesurer le refus sur des
  photos sans feuille jamais vues avec `13_evaluer_terrain.py`.

- **UI-02 (résolue le 10 décembre 2026)** :
  l'application ne connaît pas la classe de rejet ; `lib/` ne mentionne
  nulle part `Autre___hors_perimetre`. Le résultat « Culture non reconnue »
  passe par le même écran qu'une maladie : la fiche de
  `diseases_knowledge.json` est correcte (aucun traitement, gravité
  « aucune », donc pas de badge), mais `ConfidenceExplanation`
  (`lib/features/diagnosis/presentation/widgets/result_widgets.dart`)
  affiche « Correspondance forte » au-dessus de 0,7, avec le texte « Parmi les
  maladies de la tomate et du maïs que l'IA connaît, c'est celle qui ressemble
  le plus à la photo… l'IA ne sait pas reconnaître les autres cultures ». Le
  texte contredit le résultat affiché juste au-dessus. Rien de dangereux —
  aucun produit n'est proposé — mais un refus volontaire présenté comme un
  diagnostic.
  Résolution : `DiagnosisResult.isOutOfScope`, dérivé du label brut déjà
  persisté (aucun changement de schéma Hive), aiguille vers `OutOfScopeResult` :
  « AUCUN DIAGNOSTIC — Culture non reconnue », explication, lecture vocale,
  conseils pour reprendre la photo, sans confiance, sans traitement, sans
  envoi à l'expert. L'explication vocale ne lit ni pourcentage ni « le
  diagnostic est ». Un refus ne demande pas de validation
  (`requestsValidationFor`). L'historique affiche « Aucun diagnostic : ni
  tomate ni maïs » au lieu d'une confiance. 14 tests dans
  `test/unit/features/diagnosis/rejection_class_test.dart`, dont un qui échoue
  si la détection du refus est neutralisée (vérifié).
  Non vérifié : le rendu sur téléphone (aucun test d'écran : le widget dépend
  des services vocaux) et le tableau de bord, qui reçoit un refus synchronisé
  avec le libellé « Culture non reconnue » comme n'importe quel diagnostic ;
  aucune statistique de l'application mobile ne compte les maladies.

- **UI-03 (11 décembre 2026, filet livré, P1 jusqu'à l'essai sur
  téléphone)** : en attendant un modèle qui refuse vraiment les autres cultures
  (ML-02), l'agriculteur choisit « Tomate », « Maïs » ou « Autre plante » avant
  la photo ([ADR 0002](decisions/0002-declaration-de-culture.md)). « Autre
  plante » affiche le refus sans photo ni inférence, et rien n'est enregistré.
  Pour la tomate ou le maïs, `decideOutcome`
  (`lib/features/diagnosis/domain/entities/crop_declaration.dart`) transforme
  en refus tout label `Tomato___*` / `Corn___*` d'une autre culture que celle
  déclarée : « La photo ne ressemble pas à une feuille de maïs. Reprenez la
  photo d'une feuille seule… », sans maladie, confiance, gravité ni traitement,
  à l'écran comme à la voix. Ce n'est pas un détecteur de culture : la culture
  vient de l'agriculteur, jamais d'une sortie du modèle ; le modèle et les
  seuils sont inchangés. La déclaration est le champ Hive nullable 12
  (`declaredCropKey`) ; un enregistrement écrit par l'ancien adaptateur se
  relit sans déclaration (testé). Un refus pour non-correspondance est gardé
  dans l'historique local (« Aucun diagnostic : photo à reprendre ») avec la
  réponse réelle du modèle, mais **n'est pas synchronisé** : le serveur ne
  connaît pas la déclaration (DATA-01) et lirait une maladie jamais montrée.
  37 tests (`crop_declaration_test.dart`, `crop_selector_test.dart`) ; 11
  échouent si la règle de non-correspondance est neutralisée (vérifié).
  Limites : du manioc déclaré « Maïs » et lu « Helminthosporiose du maïs »
  reçoit toujours ce diagnostic — le faux diagnostic d'origine n'est évité que
  si l'agriculteur répond juste ; une erreur à l'intérieur de la bonne culture
  et une image sans feuille (ML-06) ne sont pas couvertes ; les messages
  n'existent qu'en français. Non vérifié : rendu sur téléphone, lisibilité des
  emojis sur les appareils du terrain, compréhension du choix par des
  agriculteurs peu lettrés. ML-02 reste non résolue.

- **ML-07 (P1, non résolue)** : les 14 classes de tomate et de maïs n'ont
  été apprises que sur PlantVillage, des feuilles détachées sur fond uni. Sur
  des feuilles photographiées en conditions réelles, le modèle du 10 décembre
  affiche la mauvaise maladie une fois sur deux (51 % de 851 photos PlantDoc,
  mesure du 11 décembre 2026), avec traitement. C'est la source de faux
  diagnostics qui reste quand la culture est la bonne ; ni la classe de rejet
  ni la déclaration de culture n'y répondent. Le modèle embarqué le
  11 décembre la réduit à 16 % en refusant la plupart de ces photos (73 %) :
  plus sûr, mais il ne diagnostique presque plus au champ (10 % de bonnes
  maladies, 0 maïs sur 4 au Togo). Réserves : PlantDoc vient du web, ses
  étiquettes sont bruitées et une partie des photos sont des images de
  banques d'images ; les pourcentages sont indicatifs, l'écart entre les
  modèles ne l'est pas.
  Résolution : des photos de champ de tomate et de maïs, prises au Togo,
  maladie étiquetée par un agronome — même quelques dizaines par maladie —,
  ajoutées aux 14 classes à l'entraînement, et une part réservée pour la
  mesure. PlantDoc pourrait servir d'appoint pour l'entraînement si sa
  licence le permet (aspiré sur le web : à vérifier image par image).

- **KB-01 (P2, non résolue)** : `assets/data/diseases_knowledge.json` contient
  46 fiches. 14 correspondent aux classes du modèle actif ; une,
  `Autre___hors_perimetre`, prépare la classe de rejet de ML-02 et doit être
  conservée ; les 31 autres sont orphelines — 6 manioc,
  `Background_without_leaves`, et 24 autres cultures PlantVillage. Vérifié dans
  le code : `getDiseaseByLabel` ne peut jamais les atteindre, puisque le modèle
  ne produit aucun de ces labels, donc elles ne sont pas affichées et ne
  peuvent pas provoquer de faux conseil. En revanche `lib/main.dart:112` passe
  `getAllDiseases()` à `translationService.prefetchAll` : les 31 fiches
  orphelines partent donc en traduction NLLB vers Supabase à chaque démarrage à
  froid, pour un contenu jamais lisible. Non corrigé : filtrer cet appel touche
  `lib/`, et supprimer les fiches perdrait du contenu agronomique sourcé en
  ligne le 7 décembre 2026, réutilisable si le périmètre du modèle s'élargit.
  Résolution : préparation des traductions restreinte aux classes du modèle
  chargé, mesurée en nombre d'appels au démarrage.

- **DATA-04 (P2, non vérifiée)** : `data/field_report.json`, relevé comme
  contenant des références aux modules retirés, n'a pas pu être examiné :
  `/data/` est ignoré par git (ligne 21 du `.gitignore`) et absent du clone.
  Même situation pour `data/field_labels.csv` (voir DATA-03) et
  `data/field_photos/`. Toute correction dans `data/` ne serait de toute façon
  pas versionnée. Résolution : vérifier ces fichiers sur le poste du porteur de
  projet, ou décider que `data/` est un artefact de travail dont le contenu
  n'engage pas la documentation.

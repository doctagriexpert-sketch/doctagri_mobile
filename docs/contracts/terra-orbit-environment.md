# Terra-orbit : données régionales du prototype

## Acquisition et états

Les routes GET `nasa-power`, `nasa-rain-history`, `site-properties`, `smap-root-zone` et `satellite-soil-moisture` attendent `lat` et `lon` numériques dans les limites géographiques. Une entrée invalide donne 400 ; un fournisseur indisponible, une réponse inexploitable ou périmée donne 502. Le délai fournisseur est limité à 10 secondes (18 pour l’historique), le délai navigateur à 20 secondes. Seule `smap-root-zone` utilise un secret : le jeton `EARTHDATA_TOKEN`, lu côté serveur, envoyé seulement à OPeNDAP, jamais renvoyé au navigateur ; sans lui, 503. Aucun paiement ni persistance de coordonnées.

`useRegionalEnvironment` charge les cinq sources dès le montage. Chaque état est attaché à la paire de coordonnées. Changement de région : anciennes requêtes annulées et réponses tardives ignorées ; le rendu masque les anciennes données avant même le prochain effet React. Les états sont `loading`, `ready`, `error`, séparés par source.

## NASA POWER

Période UTC de 30 jours inclusifs, terminée cinq jours avant la requête. Chaque date demandée apparaît même si elle manque chez le fournisseur. `rainMm`, `tempMean`, `tempMin`, `tempMax`, `solarRadiation` sont numériques ou `null`. Aucune interpolation. Une date inconnue interrompt une séquence sèche ; les valeurs sous 2 mm sont considérées sèches par l’heuristique existante.

`validDaysCount` compte les jours où les cinq variables sont disponibles. `summary.validRainDaysCount` compte seulement les pluies connues. `summary.totalRainMm` est le cumul sur ces jours ou `null` si aucun ; `maxDrySpellDays` est la plus longue séquence confirmée ou `null`. La pénalité de sécheresse du premier cycle (`web/src/lib/season.ts`) ne compte que les jours de la saison des pluies en cours (`moisPluvieux` par région, d’après `regimePluviometrique`), tous renseignés. En saison sèche habituelle, aucun malus. Le cumul est descriptif, sans projection future.

## Historique de pluie NASA IMERG

`nasa-rain-history` renvoie `provider`, `firstYear`, `lastYear` et `dailyMm` (`IMERG_PRECTOT`, servi par NASA POWER avec `time-standard=UTC` obligatoire, mm de chaque jour, du 1er janvier de la première année au 31 décembre de la dernière, `null` si absent). Vingt années closes ; la dernière n’est demandée qu’à partir d’avril. Moins de dix années complètes : 502. Cache serveur de 30 jours, sans risque de péremption puisque les années sont closes.

`simulateWithContext` reçoit `rainHistory` et `currentMonth`. Chaque culture est semée au mois de la saison des pluies (`moisPluvieux`) donnant le meilleur rendement hydrique moyen, au plus tôt à moins d’un point d’écart ; le choix ignore température, calendrier de travail et variétés. Le bilan d’eau est journalier, rejoué sur chaque année puis moyenné. L’humidité du jour et la sécheresse observée ne comptent que si la première culture est semée ce mois-ci. Stress FAO-56 : sous le seuil (1 − p) du réservoir exploré par les racines, la plante prélève de moins en moins. `seuilTarissement` (p) vient du tableau 22 de FAO-56, sauf l’igname (0,50 supposé) ; racines à 25 % du réservoir au semis puis 100 % à mi-cycle (hypothèse) ; sol supposé sec au semis hors saison.

Choix d’IMERG, mesuré le 11 décembre 2026 sur les jours renseignés des pluviomètres GHCN, mai–octobre 2001–2025, part des jours sous 1 mm (station / PRECTOTCORR / IMERG) : Mango 46 / 7 / 50 %, Niamtougou 46 / 9 / 42 %, Sokodé 43 / 7 / 43 %, Atakpamé 45 / 6 / 45 %, Lomé 63 / 18 / 58 %. Stations incomplètes ; corrélation jour à jour faible (0,19 à 0,32). IMERG a environ trois mois de retard : la route `nasa-power` (30 derniers jours, conseil de semis) reste sur PRECTOTCORR. Maille de 0,1°.

Historique en chargement : estimations suspendues. En erreur : pluie régionale uniforme, annoncée. Une pluie saisie par l’utilisateur remplace l’historique jusqu’à son annulation.

## Open-Meteo

La route conserve son ancien nom mais renvoie un modèle, pas un flux satellitaire. Variables horaires documentées : `soil_moisture_0_to_1cm` et `soil_temperature_0cm`, heure courante en UTC, sélection automatique des modèles. `soilMoistureM3M3` et `surfaceTempC` doivent être finis et plausibles ; zéro est une valeur valide. `asOf` doit dater de moins de deux heures et ne pas être futur. Aucun remplacement par 0,16 ou T2m + 3,2. La réponse n’est jamais mise en cache (`no-store`) : Next servait une entrée ancienne, aussitôt rejetée comme périmée (502).

Le modèle de surface n’est pas validé comme estimation racinaire. Le 11 décembre 2026, près de Dapaong, trois modèles donnaient 0,06, 0,06 et 0,28 m³/m³. Il ne sert plus qu’en secours de SMAP pour l’humidité de surface (température : toujours Open-Meteo). Le verdict de semis vient uniquement de `sowingAdvice` : il exige la saison des pluies, des pluies récentes connues et le seuil hydrique, et signale une contradiction entre sol et pluie. Humidité racinaire SMAP, NDVI, pente et réserve du sol viennent du lieu (voir Propriétés du lieu) ; à défaut, des hypothèses annoncées. Une modification utilisateur bascule l’ensemble des entrées sol en scénario manuel. Sans source sol ni action manuelle explicite, les estimations et décisions simulées sont suspendues.

## Propriétés du lieu

`site-properties` renvoie `slopeDeg`, `soilReserveMm` et `ndvi` (`{ value, dateIso }`), chacun `null` si sa source échoue ; 502 seulement si les trois échouent. Délai de 15 s par source.

- **Pente** : 81 points SRTM 30 m (OpenTopoData) au pas de 90 m, lissés 3 × 3, pente moyenne des 25 cellules centrales, soit environ 500 m autour du point. Cache 30 jours.
- **Réserve** : SoilGrids, somme sur 0–100 cm de (`wv0033` − `wv1500`) × épaisseur × (1 − `cfvo`). Un point non cartographié (ville) est cherché à ±0,02° de latitude. Cache 30 jours. Remplace `reserveUtileSolMm` régional dans le moteur (`soilReserveMm`).
- **Végétation** : MOD13Q1 (ORNL DAAC), carré d’environ 2 km, pixels de fiabilité 0 ou 1, au moins un quart de pixels utilisables, image de moins de 75 jours. Cache 1 jour.

En chargement : estimations suspendues. Valeur absente : NDVI 0,52, pente de la localité, réserve régionale, annoncés comme tels.

## NASA SMAP L4

`smap-root-zone` cherche le dernier fichier SPL4SMGP version 8 dans le catalogue CMR (public, sans jeton), refuse un fichier de plus de 10 jours, puis lit par OPeNDAP `sm_rootzone` et `sm_surface` au pixel EASE-Grid 2.0 de 9 km, et `clsm_wp` (point de flétrissement du modèle, SPL4SMLM). Un pixel seul revient vide en CSV : le carré 3 × 3 est lu et son centre gardé. Valeurs hors de ]0 ; 0,7] ou point de flétrissement hors de ]0 ; 0,5[ : 502. `availableMm` = max(0, `sm_rootzone` − `clsm_wp`) × 1 000 mm.

La page rapporte `availableMm` à la réserve du sol (SoilGrids, sinon régionale), plafonné à 100 % : c'est `pawPercent`, l'eau de départ des simulations et du score de crédit. Elle ne compte que pour un semis dans le mois courant. Le verdict de semis est fondé sur `sm_surface` (0–5 cm, environ 3 jours de retard : une pluie très récente peut manquer, le conseil est alors prudent). Cela lève la contradiction de Dapaong du 11 décembre 2026 (Open-Meteo 0,286, SMAP 0,082 m³/m³ après 30 jours secs) ; le contrôle de contradiction reste actif pour le secours. En chargement : estimations suspendues. Absente ou scénario manuel : réserve et lit de semence déduits de la surface Open-Meteo (ou de la saisie), annoncés comme hypothèses. SMAP L4 est un modèle qui assimile le satellite, non validé au Togo ; son point de flétrissement et la réserve SoilGrids viennent de deux sources différentes.

## Prévision de pluie

La route `satellite-soil-moisture` ajoute `forecast` (pluie quotidienne Open-Meteo sur 16 jours, `null` par jour absent) au même appel. `sowingAdvice` lit la prévision jusqu’au premier trou, au moins 7 jours : si le semis serait conseillé et qu’une séquence de 8 jours sous 2 mm est prévue, il est retenu (faux départ). La prévision n’autorise jamais un semis à elle seule. Fiabilité des prévisions non mesurée au Togo.

## Prix de marché

`web/src/data/marketPrices.json` est un instantané produit par `web/scripts/update-market-prices.cjs` (prix du PAM sur HDX) : médiane des prix de détail au kilo des douze derniers mois, par région et culture, à partir de 30 relevés. `referencePrice` renvoie ce prix (`pam`) ou, à défaut, `valeurCommercialeKgFcfa` (`indicatif`, non vérifié). Un prix saisi par l’utilisateur reste prioritaire. Soja : prix conventionnel. Détail et non prix producteur.

## Finance et compatibilité

`assessRepayment` (`web/src/lib/repayment.ts`) lit `revenusParAnnee` de chaque cycle : revenu brut de chaque année de pluie rejouée (année du semis), même calcul que le revenu moyen affiché. Prêt versé au semis ; récolte au mois de semis + ⌊durée / 30,44 j⌋ ; échéance le mois suivant ; intérêts simples sur cette durée. Une année est difficile si part × revenu < échéance. Montant remboursable : le plus élevé couvert au moins ⌈0,8 × N⌉ années sur N, arrondi par défaut à 5 000 FCFA. Sans historique (pluie uniforme) : `null`, rien n’est évalué. Conditions invalides : erreur. L’eau du sol du jour n’intervient pas : elle ne vaut que pour un semis dans le mois. Revenus bruts, sans coût des intrants ; aucun taux de défaut n’est affiché sans données de remboursement réelles.

Le champ web trompeur `sha256Hash` est remplacé par `auditFingerprint`. Identifiant non cryptographique de scénario incluant capital, anomalies, durée, bénéficiaire, opérateur, montant et date ; aucune preuve de paiement. Les APIs fournisseur changent de contrat uniquement avec leurs consommateurs web dans ce dépôt. Aucun consommateur externe n’est attesté.

Python reste une autre démonstration. Ses messages et payloads d’assurance indiquent `SIMULATION_ONLY` et aucun transfert. La précision des modèles, l’intégration satellitaire et les traductions restent à valider.

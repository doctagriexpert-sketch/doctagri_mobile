# TERRA-ORBIT TOGO

Prototype de comparaison de scénarios agricoles au Togo. Les résultats sont exploratoires et nécessitent une validation terrain. Aucun financement, paiement, contrat d’assurance, SMS ou USSD réel n’est exécuté.

## État actuel

- **Web Next.js** (`web/`) : charge NASA POWER et Open-Meteo dès l’ouverture, indépendamment des onglets. Les réponses d’une ancienne région sont invalidées et les requêtes annulées.
- **Météo** : 30 jours calendaires terminant à J−5. Les valeurs absentes restent `null`, interrompent la courbe et les séquences sèches. La couverture est affichée. La pénalité de sécheresse du premier cycle ne compte que les jours de la saison des pluies en cours, tous renseignés ; la saison sèche normale ne pénalise pas.
- **Sol** : humidité de surface NASA SMAP L4 (0–5 cm) pour le conseil de semis ; température de surface horaire du modèle Open-Meteo. Sans SMAP, l’humidité 0–1 cm d’Open-Meteo sert de secours, annoncée : ce modèle voyait un sol saturé à Dapaong après 30 jours sans pluie. Aucun produit ECOSTRESS ou Sentinel-2 n’est téléchargé.
- **Zone racinaire** : humidité 0–100 cm NASA SMAP L4 (maille de 9 km, environ 3 jours de retard), lue au pixel par OPeNDAP avec un jeton NASA Earthdata. Elle fixe l’eau de départ des simulations. Sans jeton, la réserve de départ est déduite de la surface, annoncée comme hypothèse.
- **Lieu** : végétation NASA MODIS (NDVI moyen sur environ 1 km, composition de 16 jours, environ un mois de retard), pente NASA SRTM (moyenne sur environ 500 m) et eau utile du premier mètre de sol SoilGrids. Une valeur absente est remplacée par l’ancienne hypothèse, annoncée à l’écran.
- **Semis** : la prévision Open-Meteo à 16 jours peut retenir un semis (8 jours secs de suite prévus : faux départ), jamais en conseiller un.
- **Indisponibilité** : aucun remplacement silencieux par des constantes. Sans données sol, les estimations sont suspendues ; l’utilisateur peut explicitement activer un scénario manuel. Toute modification d’un curseur passe en mode manuel.
- **Pluie des saisons simulées** : pluie satellite NASA IMERG jour par jour sur 20 ans, lue par l’API NASA POWER (maille d’environ 11 km). Chaque campagne est rejouée sur chaque année, puis moyennée ; le semis est placé au mois le plus favorable de la saison des pluies. Le stress hydrique suit FAO-56 (seuil de tarissement par culture). IMERG donne à peu près le bon nombre de jours secs, pas toujours au bon jour. Il arrive avec trois mois de retard : les 30 derniers jours, et donc le conseil de semis, restent sur PRECTOTCORR, qui montre trop peu de jours secs. Si l’historique manque, la moyenne régionale uniforme est utilisée et signalée.
- **Rotation** : calculs heuristiques, précédents culturaux, réserve d’eau et hypothèses saisonnières. Le cumul des 30 derniers jours est affiché, sans extrapolation en prévision saisonnière ni ajout à la réserve actuelle (risque de double comptage).
- **Prix** : médiane sur douze mois des prix de détail du PAM (WFP, CC BY-IGO) par région pour le maïs, le soja non biologique, le sorgho et le niébé ; l’agriculteur touche souvent moins. Igname, coton et manioc gardent un prix indicatif non vérifié. Mise à jour depuis `web/` : `node scripts/update-market-prices.cjs`.
- **Crédit** : capacité de remboursement d’un crédit d’intrants, saison par saison. Le revenu brut de chacune des années de pluie IMERG est comparé à l’échéance (mois qui suit la récolte) ; montant, taux et part du revenu consacrée au remboursement sont saisis. Affiche les années où la récolte n’aurait pas suffi et le montant remboursable 4 années sur 5. Ni taux de défaut ni feu vert : l’ancien score (défaut de 22,5 %, taux de 9,5 à 16,5 %, eau du sol du jour) n’avait pas de source.
- **Assurance** : démonstration à curseurs saisis, sans données réelles ni contrat. L’identifiant web `auditFingerprint` est déterministe et non cryptographique ; il ne prouve aucune transaction.
- **Python/Streamlit** (`app.py`) : démonstration distincte, non équivalente au web. Le secours météo est synthétique, le sol utilise des constantes, et les calculs agronomiques diffèrent. Les messages d’assurance sont des aperçus non envoyés. Les traductions financières non validées utilisent un aperçu français.

## Vérification locale

Depuis `terra_orbit/web` :

```sh
npm run typecheck
npm test
npm run build
npm run dev
```

Pour SMAP : copier `web/.env.example` en `web/.env.local` et y mettre un jeton NASA Earthdata (compte gratuit, urs.earthdata.nasa.gov, « Generate Token »). Le jeton expire après 60 jours : le renouveler, et le déclarer aussi chez l’hébergeur en production. Ne jamais le committer.

Depuis la racine du dépôt, le test financier sans dépendance externe :

```sh
python -B -m unittest terra_orbit.tests.test_simulation_disclosure -v
```

Les anciennes suites scientifiques requièrent notamment `pytest`, `numpy`, `pandas` et `requests`. Leur réussite ne constitue pas une validation agronomique.

## Sources et limites

- [NASA POWER](https://power.larc.nasa.gov/docs/methodology/) : produits météorologiques et satellitaires.
- [Open-Meteo](https://open-meteo.com/en/docs) : `soil_moisture_0_to_1cm`, `soil_temperature_0cm`, prévisions horaires.
- [NASA SMAP L4](https://nsidc.org/data/spl4smgp) : `sm_rootzone`, `sm_surface` et point de flétrissement `clsm_wp` (produit SPL4SMLM).
- [Contrat des données](../docs/contracts/terra-orbit-environment.md).
- [Dette et critères de validation](../docs/technical-debt.md).

Les documents de pitch et livres blancs dans `docs/` décrivent une ambition historique ; leurs annonces de certification, de partenariat et de résolution ne constituent pas des preuves de capacités livrées. Aucune nomination NASA n’est attestée par ce dépôt.

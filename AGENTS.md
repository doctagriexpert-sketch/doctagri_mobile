# Travailler sur DoctAgri

DoctAgri est une application agricole Flutter distribuée notamment par APK sur
le terrain. Le diagnostic local doit fonctionner sans réseau ni compte. Le
dashboard React et Supabase complètent ce parcours ; leur intégration est encore
partielle. Lire [l'état réel](docs/project-status.md), pas seulement les anciennes
présentations de l'architecture.

## Avant un changement

- Lire `git status --short` et préserver les modifications en cours.
- Lire [architecture](rules/architecture.md) et [qualité](rules/quality.md).
- Pour données, API ou configuration : lire [données et sécurité](rules/data-security.md).
- Pour livraison, migrations déployées ou APK : lire [livraison](rules/delivery.md).
- Définir le comportement attendu et les critères de réussite avant de coder.
  Pour un changement simple, quelques phrases suffisent ; pas de dossier de
  spécification systématique.

## Skills du dépôt

Ces skills sont versionnés dans `skills/`. Ouvrir le `SKILL.md` correspondant
lorsque le travail entre dans son périmètre ; ne pas charger tous les skills.
Ils ne nécessitent pas d'installation globale et ne remplacent pas la demande
de l'utilisateur.

| Travail | Procédure |
|---|---|
| Fonctionnalité ou correction mobile | [doctagri-mobile](skills/doctagri-mobile/SKILL.md) |
| Inférence, modèle ou qualité des diagnostics | [doctagri-ml](skills/doctagri-ml/SKILL.md) |
| Schéma, RLS, RPC ou synchronisation | [doctagri-supabase](skills/doctagri-supabase/SKILL.md) |
| APK, migration et préparation de livraison | [doctagri-release](skills/doctagri-release/SKILL.md) |

## Repères fiables

- Application effective : `lib/`, avec `data/domain/presentation` par fonctionnalité.
- Dashboard effectif : `doctagri-dashboard/`. `dashboard/` contient un autre
  historique SQL, pas l'application React courante.
- `packages/` est une modularisation amorcée, pas une architecture déjà migrée.
- Les migrations `supabase/` et `dashboard/supabase/` ne sont pas interchangeables.
- **Un seul modèle est embarqué** : `assets/models/tomate_mais/`, 15 classes
  — 14 de tomate et de maïs, plus la classe de rejet `Autre___hors_perimetre` —,
  entrée **float32 normalisée ImageNet**. Ne pas supposer de
  l'uint8 brut : le prétraitement se lit dans le modèle et dans
  `assets/models/tomate_mais/config.json`, qui est la source de vérité. Sa
  sortie inclut déjà un softmax : ne pas lui en appliquer un second. Voir
  `ml/README.md`.
- **Le refus appartient au modèle, et il est partiel.** Le modèle embarqué
  peut répondre `Autre___hors_perimetre` : l'application l'affiche comme un
  refus (« Culture non reconnue »), jamais comme une maladie. Il ne refuse
  bien que ce qui ressemble à ses exemples. Le modèle du 10 décembre 2026,
  appris sur des feuilles de laboratoire, ne refusait que 40 % des photos du
  Togo hors périmètre ; celui du 11 décembre 2026 (`tomate-mais-2026-12-11-731e20fa`) a
  appris aussi 7 460 photos de champ publiques : il refuse les 75 photos du
  Togo hors périmètre, manioc compris, **mais aussi les 4 photos de maïs**, et
  73 % de vraies feuilles de tomate et de maïs (ML-07). Les 14 classes n'ont vu
  que des feuilles de laboratoire : au champ, le diagnostic à l'intérieur de la
  bonne culture reste le défaut principal. Une image sans feuille reçoit
  encore une maladie (ML-02, ML-05, ML-06, ML-07 dans
  `docs/technical-debt.md`). Aucun
  seuil de confiance, de marge ou d'entropie ne corrige cela. Ne pas proposer
  un réglage de seuil comme réponse au défaut hors-domaine, et ne pas
  réintroduire un détecteur de culture, une fusion multi-modèles ou un rejet
  « background » : ils ont été retirés le 8 décembre 2026 parce qu'ils
  arbitraient un résultat sans pouvoir corriger le défaut. La correction passe
  par les données de la classe de rejet.
- **L'agriculteur déclare la plante avant la photo** (Tomate, Maïs ou Autre
  plante), depuis le 11 décembre 2026. Une réponse du modèle d'une autre
  culture que celle déclarée est un refus. La culture vient de l'agriculteur,
  pas de la sortie du modèle : ce n'est pas un détecteur de culture, ne pas le
  retirer à ce titre. Voir `docs/decisions/0002-declaration-de-culture.md`.
- Les variables Flutter sont injectées à la compilation ; `.env` seul ne suffit pas.

## Vérifier et rendre compte

Utiliser `python scripts/quality.py --help` et la matrice de `rules/quality.md`.
Ne pas assouplir un contrôle pour obtenir du vert. Un contrôle non exécuté, une
erreur préexistante et une régression sont trois résultats différents.

À la fin : expliquer le comportement livré, les vérifications réellement
effectuées et les limites restantes. Une compilation ne démontre ni le
fonctionnement hors ligne sur appareil, ni la qualité agronomique du modèle,
ni le déploiement d'une migration.

Ce fichier et `skills/` sont versionnés : un agent qui travaille depuis un
clone ou en intégration continue doit pouvoir les lire. Ils l'ont été, puis
ignorés par git du 15 novembre au 8 décembre 2026 — pendant cette période
aucune de ces règles n'atteignait une session partant d'un clone neuf, et le
contrôle `quality.py repository` était rouge sur `master`. Les remettre dans
`.gitignore` reproduirait les deux effets.

Une décision transversale durable va dans `docs/decisions/` ; un défaut constaté
va dans `docs/technical-debt.md`. Mettre à jour la documentation affectée dans le
même changement. Ne pas créer une abstraction, un package, une file de messages
ou un service séparé sans besoin concret et mesurable.

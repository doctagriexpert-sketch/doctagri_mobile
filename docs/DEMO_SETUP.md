# DoctAgri — Setup Démo

Guide rapide pour faire tourner la démo Phase 3 en local.

## Prérequis

- Flutter SDK >= 3.10.4 (Dart 3)
- Un émulateur Android / device physique (USB debug) ou iOS Simulator
- Supabase CLI (optionnel, pour appliquer les migrations)
- Un fichier `.env` à la racine (copier `.env.example`) avec les clés Supabase et Open-Meteo

## Lancer l'app

```bash
flutter pub get
flutter run
```

Pour un build de démo release :

```bash
flutter run --release
```

## Appliquer les migrations Supabase

### Option A — Supabase CLI (recommandé)

Depuis la racine du projet :

```bash
supabase db push
```

Cela applique en ordre toutes les migrations de `supabase/migrations/`, dont la dernière :
`20260421000000_products_and_orders.sql` (catalogue produits + commandes mobile money).

### Option B — Application manuelle

1. Ouvrir le dashboard Supabase > SQL Editor.
2. Copier-coller le contenu de `supabase/migrations/20260421000000_products_and_orders.sql`.
3. Exécuter. Les tables `products` et `orders` sont créées avec RLS et 3 produits seed.

## Endpoints utilisés

| Service | URL / Source | Usage |
|---|---|---|
| Open-Meteo | `https://api.open-meteo.com/v1/forecast` | Météo locale (pas de clé requise) |
| Supabase | `SUPABASE_URL` depuis `.env` | Auth, diagnoses, orders, storage |
| YouTube | `https://www.youtube.com/watch?v=<id>` | Capsules vidéo conseils (via `youtube_player_flutter`) |
| OpenWeather | `OPEN_WEATHER_API_KEY` depuis `.env` | Fallback météo (legacy, optionnel) |

## Variables d'environnement clés

Dans `.env` :

```
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_ANON_KEY=<anon-key>
OPEN_WEATHER_API_KEY=<optional>
```

## Limitations connues de la démo

- **Paiement simulé** : aucune intégration réelle MTN / Moov / Orange Money. L'ordre est inséré
  en base avec `status = 'pending'` puis passe à `paid` après un délai factice. Ne jamais
  déployer en prod sans gateway réelle.
- **Vidéos YouTube externes** : les capsules conseils pointent vers des URLs YouTube publiques.
  Nécessite connexion internet ; certaines vidéos peuvent être géo-bloquées.
- **Modèle TFLite, tomate et maïs uniquement** : le modèle déployé
  (`assets/models/tomate_mais/`) ne diagnostique que la tomate et le maïs. Sur
  une autre plante il peut répondre « Culture non reconnue », mais ce refus est
  sûr mais peu utile au champ : il refuse les autres plantes, mais aussi la
  plupart des vraies feuilles de tomate et de maïs photographiées au champ
  (ML-07), et une photo sans feuille peut encore recevoir une maladie. Pour une
  démonstration, utiliser des feuilles détachées, bien éclairées, sur fond uni. Pour une démonstration, ne montrer
  que des feuilles de tomate et de maïs, et présenter tout autre résultat comme
  non garanti. Voir ML-02, ML-05 et ML-06 dans
  [la dette technique](technical-debt.md). Depuis le 11 décembre 2026,
  l'application demande la plante avant la photo : choisir « Autre plante »
  pour tout ce qui n'est ni tomate ni maïs affiche un refus sans analyse, et
  une feuille dont la culture ne correspond pas au choix est refusée (voir
  [l'ADR 0002](decisions/0002-declaration-de-culture.md)). La mention de `labels.txt` et d'un
  modèle à 6 classes dans les versions précédentes de ce fichier concernait
  l'ancien modèle manioc, retiré du dépôt le 8 décembre 2026.
- **Open-Meteo** : pas de rate-limit contract ; pour la prod envisager un cache côté serveur.
- **Géoloc** : requiert permission utilisateur runtime ; fallback = coordonnées par défaut
  d'une région agricole témoin si refus.

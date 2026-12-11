/// Auteur d'une ou plusieurs photos ayant servi à entraîner le modèle embarqué.
///
/// Les photos iNaturalist de la classe « Culture non reconnue » sont sous
/// CC0, CC-BY ou CC-BY-SA : CC-BY et CC-BY-SA exigent de créditer leurs
/// auteurs (LIC-01 dans `docs/technical-debt.md`). La liste est produite à
/// partir de `ml/models/tomate_mais/attribution_photos_terrain.csv`.
class PhotoCredit {
  final String author;
  final List<String> licences;

  const PhotoCredit({required this.author, required this.licences});
}

/// Lit `assets/data/credits_photos.txt` : une ligne `nom | licence, licence`,
/// les lignes commençant par `#` et les lignes vides sont ignorées.
List<PhotoCredit> parsePhotoCredits(String text) {
  final credits = <PhotoCredit>[];
  for (final raw in text.split('\n')) {
    final line = raw.trim();
    if (line.isEmpty || line.startsWith('#')) continue;
    final separator = line.lastIndexOf(' | ');
    if (separator <= 0) continue;
    final author = line.substring(0, separator).trim();
    final licences = line
        .substring(separator + 3)
        .split(',')
        .map((l) => l.trim())
        .where((l) => l.isNotEmpty)
        .toList();
    if (author.isEmpty || licences.isEmpty) continue;
    credits.add(PhotoCredit(author: author, licences: licences));
  }
  return credits;
}

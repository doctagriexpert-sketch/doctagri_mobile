import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:doctagri/features/about/domain/photo_credit.dart';
import 'package:doctagri/features/about/presentation/pages/about_page.dart';

/// Les licences CC-BY et CC-BY-SA des photos iNaturalist ayant servi au modèle
/// embarqué exigent de créditer leurs auteurs (LIC-01). Ces tests vérifient que
/// l'application les affiche bien tous.
void main() {
  group('parsePhotoCredits', () {
    test('lit nom et licences, ignore commentaires et lignes vides', () {
      final credits = parsePhotoCredits(
        '# en-tête\n\nAda Lovelace | CC-BY\nJean | Dupont | CC0, CC-BY-SA\n',
      );
      expect(credits.length, 2);
      expect(credits[0].author, 'Ada Lovelace');
      expect(credits[0].licences, ['CC-BY']);
      // Un « | » dans un nom n'est pas pris pour le séparateur final.
      expect(credits[1].author, 'Jean | Dupont');
      expect(credits[1].licences, ['CC0', 'CC-BY-SA']);
    });

    test('ignore une ligne sans séparateur ou sans licence', () {
      expect(parsePhotoCredits('sans separateur\nNom | \n'), isEmpty);
    });
  });

  test('chaque auteur CC-BY ou CC-BY-SA du modèle embarqué est crédité', () {
    final credits = parsePhotoCredits(
      File(AboutPage.creditsAsset).readAsStringSync(),
    ).map((c) => c.author).toSet();
    final csv = File(
      'ml/models/tomate_mais/attribution_photos_terrain.csv',
    ).readAsLinesSync();
    final header = csv.first.split(',');
    final licence = header.indexOf('licence');
    final auteur = header.indexOf('auteur');
    expect(licence, greaterThanOrEqualTo(0));
    expect(auteur, greaterThanOrEqualTo(0));
    final missing = <String>{};
    for (final line in csv.skip(1)) {
      final fields = _csvFields(line);
      if (fields.length <= auteur) continue;
      if (!fields[licence].startsWith('CC-BY')) continue;
      final name = fields[auteur].trim().split(RegExp(r'\s+')).join(' ');
      if (name.isNotEmpty && !credits.contains(name)) missing.add(name);
    }
    expect(missing, isEmpty);
  });

  testWidgets('la page cite PlantVillage, iNaturalist et les auteurs', (
    tester,
  ) async {
    await tester.pumpWidget(const MaterialApp(home: AboutPage()));
    // Le chargement de l'asset est une vraie entrée-sortie : la laisser finir.
    final loaded = find.textContaining('Merci à leurs 1650 auteurs');
    for (var i = 0; i < 50 && loaded.evaluate().isEmpty; i++) {
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 20)),
      );
      await tester.pump();
    }
    expect(find.text('À propos'), findsOneWidget);
    expect(find.textContaining('PlantVillage'), findsWidgets);
    expect(find.textContaining('iNaturalist'), findsWidgets);
    expect(loaded, findsOneWidget);
    // Les auteurs suivent l'introduction : faire défiler jusqu'à eux.
    await tester.drag(find.byType(ListView), const Offset(0, -900));
    await tester.pump();
    expect(find.textContaining(' — CC'), findsWidgets);
  });
}

/// Champs d'une ligne CSV, guillemets doubles compris (« "Nom, Prénom" »).
List<String> _csvFields(String line) {
  final fields = <String>[];
  final current = StringBuffer();
  var quoted = false;
  for (var i = 0; i < line.length; i++) {
    final c = line[i];
    if (c == '"') {
      if (quoted && i + 1 < line.length && line[i + 1] == '"') {
        current.write('"');
        i++;
      } else {
        quoted = !quoted;
      }
    } else if (c == ',' && !quoted) {
      fields.add(current.toString());
      current.clear();
    } else {
      current.write(c);
    }
  }
  fields.add(current.toString());
  return fields;
}

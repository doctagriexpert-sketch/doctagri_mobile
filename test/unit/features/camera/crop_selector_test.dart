import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:doctagri/features/camera/presentation/widgets/crop_selector.dart';
import 'package:doctagri/features/diagnosis/domain/entities/crop_declaration.dart';

void main() {
  Future<List<DeclaredCrop>> pumpSelector(
    WidgetTester tester, {
    VoidCallback? onListen,
  }) async {
    final chosen = <DeclaredCrop>[];
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: CropSelector(onSelected: chosen.add, onListen: onListen),
        ),
      ),
    );
    return chosen;
  }

  testWidgets('chaque bouton déclare sa plante', (tester) async {
    final chosen = await pumpSelector(tester);

    await tester.tap(find.byKey(const Key('crop-choice-tomato')));
    await tester.tap(find.byKey(const Key('crop-choice-maize')));
    await tester.tap(find.byKey(const Key('crop-choice-other')));

    expect(chosen, [
      DeclaredCrop.tomato,
      DeclaredCrop.maize,
      DeclaredCrop.other,
    ]);
  });

  testWidgets('image et mot court sur chaque bouton', (tester) async {
    await pumpSelector(tester);

    for (final (emoji, word) in [
      ('🍅', 'Tomate'),
      ('🌽', 'Maïs'),
      ('🌿', 'Autre plante'),
    ]) {
      expect(find.text(emoji), findsOneWidget);
      expect(find.text(word), findsOneWidget);
    }
  });

  testWidgets('les boutons sont de grandes cibles', (tester) async {
    await pumpSelector(tester);

    for (final key in ['tomato', 'maize', 'other']) {
      final size = tester.getSize(find.byKey(Key('crop-choice-$key')));
      expect(size.height, greaterThanOrEqualTo(96));
    }
  });

  testWidgets('le haut-parleur lit la question', (tester) async {
    var listened = 0;
    await pumpSelector(tester, onListen: () => listened++);

    await tester.tap(find.byKey(const Key('crop-question-listen')));
    expect(listened, 1);
  });

  testWidgets('pas de haut-parleur sans lecture vocale', (tester) async {
    await pumpSelector(tester);
    expect(find.byKey(const Key('crop-question-listen')), findsNothing);
  });
}

import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:doctagri/features/diagnosis/data/repositories/diagnosis_repository_impl.dart';
import 'package:doctagri/features/diagnosis/domain/entities/diagnosis_explanation.dart';
import 'package:doctagri/features/diagnosis/domain/entities/diagnosis_result.dart';
import 'package:doctagri/features/diagnosis/domain/entities/disease_info.dart';

/// La classe de rejet `Autre___hors_perimetre` est un REFUS de diagnostiquer,
/// jamais une maladie (ML-02, UI-02 dans docs/technical-debt.md).
///
/// Ces tests verrouillent ce que l'agriculteur voit et entend quand le modèle
/// refuse : pas de pourcentage, pas de « le diagnostic est », pas de
/// traitement, pas de demande de validation d'un diagnostic inexistant.
void main() {
  final knowledge =
      (jsonDecode(
                File('assets/data/diseases_knowledge.json').readAsStringSync(),
              )
              as List)
          .cast<Map<String, dynamic>>();
  final sheet = DiseaseInfo.fromJson(
    knowledge.firstWhere((e) => e['model_label'] == kRejectionModelLabel),
  );

  DiagnosisResult refusal({double confidence = 0.93}) => DiagnosisResult(
    label: sheet.displayName,
    confidence: confidence,
    imagePath: '/tmp/feuille.jpg',
    diseaseName: sheet.displayName,
    diseaseDescription: sheet.description,
    severity: sheet.severity,
    rawModelLabel: kRejectionModelLabel,
  );

  group('Modèle embarqué et fiches de connaissances', () {
    final labels =
        (jsonDecode(
                  File(
                    'assets/models/tomate_mais/class_names.json',
                  ).readAsStringSync(),
                )
                as List)
            .cast<String>();

    test('toutes les fiches se chargent comme dans l\'application', () {
      // Le chargeur s'arrête à la première fiche illisible. Du 8 au
      // 10 décembre 2026, la fiche de rejet (la dernière) portait `name` au
      // lieu de `method` : elle n'était jamais chargée, sans aucune erreur
      // visible hors du mode debug.
      final failures = <String>[];
      for (final entry in knowledge) {
        try {
          DiseaseInfo.fromJson(entry);
        } catch (e) {
          failures.add('${entry['model_label']}: $e');
        }
      }
      expect(failures, isEmpty);
    });

    test('le modèle embarqué porte la classe de rejet', () {
      expect(labels, contains(kRejectionModelLabel));
    });

    test('chaque classe du modèle a sa fiche', () {
      final sheets = knowledge.map((e) => e['model_label']).toSet();
      expect(labels.where((l) => !sheets.contains(l)), isEmpty);
    });

    test('la fiche de rejet ne propose ni produit ni gravité', () {
      expect(sheet.products, isEmpty);
      expect(sheet.severity, 'aucune');
      expect(sheet.displayName, 'Culture non reconnue');
    });

    test('la fiche de rejet est accentuée pour la lecture vocale', () {
      // Sans tréma, la synthèse vocale lit « mais » comme la conjonction.
      expect(sheet.description, contains('maïs'));
      expect(sheet.description, isNot(contains(' mais ')));
      expect(sheet.localizedPlainExplanation('fr'), contains('maïs'));
    });
  });

  group('DiagnosisResult.isOutOfScope', () {
    test('vrai pour la classe de rejet', () {
      expect(refusal().isOutOfScope, isTrue);
    });

    test(
      'faux pour une maladie et pour un ancien résultat sans label brut',
      () {
        final disease = DiagnosisResult(
          label: 'Mildiou de la tomate',
          confidence: 0.9,
          imagePath: '/tmp/x.jpg',
          rawModelLabel: 'Tomato___Late_blight',
        );
        final legacy = DiagnosisResult(
          label: 'Mildiou',
          confidence: 0.9,
          imagePath: '/tmp/x.jpg',
        );
        expect(disease.isOutOfScope, isFalse);
        expect(legacy.isOutOfScope, isFalse);
      },
    );
  });

  group('requestsValidationFor', () {
    test('un refus ne demande jamais de validation, même hésitant', () {
      expect(
        requestsValidationFor(
          rawLabel: kRejectionModelLabel,
          confidence: 0.35,
          margin: 0.02,
          entropy: 0.9,
        ),
        isFalse,
      );
    });

    test('une maladie hésitante demande toujours une validation', () {
      expect(
        requestsValidationFor(
          rawLabel: 'Corn___Northern_Leaf_Blight',
          confidence: 0.35,
          margin: 0.02,
          entropy: 0.9,
        ),
        isTrue,
      );
    });

    test('une maladie franche ne demande pas de validation', () {
      expect(
        requestsValidationFor(
          rawLabel: 'Corn___Northern_Leaf_Blight',
          confidence: 0.95,
          margin: 0.9,
          entropy: 0.1,
        ),
        isFalse,
      );
    });
  });

  group('Explication d\'un refus', () {
    const builder = DiagnosisExplanationBuilder();

    test('ne lit ni pourcentage ni « le diagnostic est »', () {
      final e = builder.build(result: refusal(), info: sheet, langCode: 'fr');
      for (final text in [e.plainText, e.detailedText]) {
        expect(text, isNot(contains('%')));
        expect(text, isNot(contains('pourcent')));
        expect(text, isNot(contains('93')));
        expect(text, isNot(contains('Confiance')));
        expect(text, isNot(contains('Le diagnostic est')));
      }
    });

    test('dit qu\'aucune maladie n\'est annoncée et comment reprendre', () {
      final e = builder.build(result: refusal(), info: sheet, langCode: 'fr');
      expect(e.plainText, startsWith('Culture non reconnue.'));
      expect(e.plainText, contains('Aucune maladie'));
      expect(e.plainText, contains('reprendre la photo'));
    });

    test('reste un refus sans fiche de connaissances', () {
      final e = builder.build(result: refusal(), info: null, langCode: 'fr');
      expect(e.plainText, isNot(contains('%')));
      expect(e.plainText, isNot(contains('Confiance')));
      expect(e.plainText, startsWith('Culture non reconnue.'));
    });

    test('une maladie garde son explication habituelle', () {
      final disease = DiagnosisResult(
        label: 'Mildiou de la tomate',
        confidence: 0.9,
        imagePath: '/tmp/x.jpg',
        rawModelLabel: 'Tomato___Late_blight',
      );
      final e = builder.build(result: disease, info: null, langCode: 'fr');
      expect(e.plainText, startsWith('Le diagnostic est'));
      expect(e.plainText, contains('Confiance'));
    });
  });
}

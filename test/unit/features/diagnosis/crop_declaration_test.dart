import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';

import 'package:doctagri/features/diagnosis/domain/entities/crop_declaration.dart';
import 'package:doctagri/features/diagnosis/domain/entities/diagnosis_explanation.dart';
import 'package:doctagri/features/diagnosis/domain/entities/diagnosis_result.dart';
import 'package:doctagri/features/diagnosis/domain/entities/disease_info.dart';

/// L'agriculteur déclare la plante avant la photo (décision 0002 dans
/// `docs/decisions/`). Une réponse du modèle d'une autre culture que celle
/// déclarée devient un refus : c'est le filet contre le manioc lu
/// « Helminthosporiose du maïs » (ML-02 dans `docs/technical-debt.md`).
void main() {
  final knowledge =
      (jsonDecode(
                File('assets/data/diseases_knowledge.json').readAsStringSync(),
              )
              as List)
          .cast<Map<String, dynamic>>();
  DiseaseInfo sheetFor(String label) => DiseaseInfo.fromJson(
    knowledge.firstWhere((e) => e['model_label'] == label),
  );
  final rejectionSheet = sheetFor(kRejectionModelLabel);
  final maizeBlightSheet = sheetFor('Corn___Northern_Leaf_Blight');
  final modelLabels =
      (jsonDecode(
                File(
                  'assets/models/tomate_mais/class_names.json',
                ).readAsStringSync(),
              )
              as List)
          .cast<String>();

  /// Ce que le dépôt de diagnostic renvoie pour une maladie connue.
  DiagnosisResult modelAnswer(DiseaseInfo sheet, {double confidence = 0.77}) =>
      DiagnosisResult(
        label: sheet.displayName,
        confidence: confidence,
        imagePath: '/tmp/feuille.jpg',
        treatmentAdvice: 'Fongicide triazole/strobilurine',
        diseaseName: sheet.displayName,
        diseaseDescription: sheet.description,
        severity: sheet.severity,
        needsValidation: true,
        rawModelLabel: sheet.modelLabel,
      );

  group('decideOutcome : déclaration × label du modèle', () {
    const cases = <(DeclaredCrop?, String?, DiagnosisOutcome)>[
      // Culture déclarée et culture du label concordent.
      (DeclaredCrop.tomato, 'Tomato___Late_blight', DiagnosisOutcome.diagnosis),
      (DeclaredCrop.tomato, 'Tomato___healthy', DiagnosisOutcome.diagnosis),
      (
        DeclaredCrop.maize,
        'Corn___Northern_Leaf_Blight',
        DiagnosisOutcome.diagnosis,
      ),
      (DeclaredCrop.maize, 'Corn___healthy', DiagnosisOutcome.diagnosis),
      // Elles divergent : refus.
      (
        DeclaredCrop.tomato,
        'Corn___Northern_Leaf_Blight',
        DiagnosisOutcome.cropMismatch,
      ),
      (DeclaredCrop.tomato, 'Corn___healthy', DiagnosisOutcome.cropMismatch),
      (
        DeclaredCrop.maize,
        'Tomato___Late_blight',
        DiagnosisOutcome.cropMismatch,
      ),
      (DeclaredCrop.maize, 'Tomato___healthy', DiagnosisOutcome.cropMismatch),
      // Culture du label inconnue : elle ne peut pas confirmer la déclaration.
      (
        DeclaredCrop.maize,
        'Cassava___bacterial_blight',
        DiagnosisOutcome.cropMismatch,
      ),
      (DeclaredCrop.tomato, null, DiagnosisOutcome.cropMismatch),
      // Classe de rejet : refus du modèle, quelle que soit la déclaration.
      (
        DeclaredCrop.tomato,
        kRejectionModelLabel,
        DiagnosisOutcome.modelRefusal,
      ),
      (DeclaredCrop.maize, kRejectionModelLabel, DiagnosisOutcome.modelRefusal),
      // Autre plante : refus, même si un label était présent.
      (DeclaredCrop.other, null, DiagnosisOutcome.declaredOutOfScope),
      (
        DeclaredCrop.other,
        'Corn___Northern_Leaf_Blight',
        DiagnosisOutcome.declaredOutOfScope,
      ),
      (
        DeclaredCrop.other,
        kRejectionModelLabel,
        DiagnosisOutcome.declaredOutOfScope,
      ),
      // Diagnostic enregistré avant la déclaration : comportement d'origine.
      (null, 'Corn___Northern_Leaf_Blight', DiagnosisOutcome.diagnosis),
      (null, kRejectionModelLabel, DiagnosisOutcome.modelRefusal),
      (null, null, DiagnosisOutcome.diagnosis),
    ];

    for (final (declared, label, expected) in cases) {
      test('${declared?.name ?? 'sans déclaration'} × $label → '
          '${expected.name}', () {
        expect(
          decideOutcome(declaredCrop: declared, rawModelLabel: label),
          expected,
        );
      });
    }

    test('chaque classe du modèle embarqué se rattache à une culture', () {
      // Un nouveau modèle dont les labels changeraient de préfixe (par
      // exemple `Corn_(maize)___`) ferait refuser tous ses résultats.
      final unattached = modelLabels.where(
        (l) => l != kRejectionModelLabel && cropOfModelLabel(l) == null,
      );
      expect(unattached, isEmpty);
      expect(
        modelLabels.where((l) => cropOfModelLabel(l) == DeclaredCrop.tomato),
        hasLength(10),
      );
      expect(
        modelLabels.where((l) => cropOfModelLabel(l) == DeclaredCrop.maize),
        hasLength(4),
      );
    });
  });

  group('applyCropDeclaration', () {
    test('manioc déclaré tomate et lu maïs : refus sans maladie', () {
      final result = applyCropDeclaration(
        modelAnswer(maizeBlightSheet),
        DeclaredCrop.tomato,
      );

      expect(result.isRefusal, isTrue);
      expect(result.outcome, DiagnosisOutcome.cropMismatch);
      expect(result.label, 'Feuille de tomate non reconnue');
      expect(result.diseaseName, 'Feuille de tomate non reconnue');
      expect(result.severity, 'aucune');
      expect(result.needsValidation, isFalse);
      for (final text in [
        result.label,
        result.diseaseName!,
        result.diseaseDescription!,
        result.treatmentAdvice,
      ]) {
        expect(text, isNot(contains('Helminthosporiose')));
        expect(text, isNot(contains('ongicide')));
      }
      expect(
        result.diseaseDescription,
        startsWith('La photo ne ressemble pas à une feuille de tomate.'),
      );
      // La réponse réelle du modèle reste mesurable.
      expect(result.rawModelLabel, 'Corn___Northern_Leaf_Blight');
      expect(result.declaredCrop, DeclaredCrop.tomato);
    });

    test('maïs déclaré et lu maïs : résultat du modèle inchangé', () {
      final answer = modelAnswer(maizeBlightSheet);
      final result = applyCropDeclaration(answer, DeclaredCrop.maize);

      expect(result.isRefusal, isFalse);
      expect(result.declaredCrop, DeclaredCrop.maize);
      expect(result, answer.copyWith(declaredCropKey: 'mais'));
      expect(result.label, 'Helminthosporiose du maïs');
    });

    test('classe de rejet : refus du modèle, texte de la fiche conservé', () {
      final answer = modelAnswer(rejectionSheet);
      final result = applyCropDeclaration(answer, DeclaredCrop.maize);

      expect(result.outcome, DiagnosisOutcome.modelRefusal);
      expect(result.label, 'Culture non reconnue');
    });
  });

  group('persistenceFor', () {
    test('diagnostic et refus du modèle : historique et synchronisation', () {
      expect(
        persistenceFor(DiagnosisOutcome.diagnosis),
        DiagnosisPersistence.saveAndSync,
      );
      expect(
        persistenceFor(DiagnosisOutcome.modelRefusal),
        DiagnosisPersistence.saveAndSync,
      );
    });

    test('non-correspondance : historique local seulement', () {
      expect(
        persistenceFor(DiagnosisOutcome.cropMismatch),
        DiagnosisPersistence.saveLocalOnly,
      );
    });

    test('autre plante : rien n\'est enregistré', () {
      expect(
        persistenceFor(DiagnosisOutcome.declaredOutOfScope),
        DiagnosisPersistence.none,
      );
    });
  });

  group('Explication vocale d\'un refus pour non-correspondance', () {
    const builder = DiagnosisExplanationBuilder();
    final mismatch = applyCropDeclaration(
      modelAnswer(maizeBlightSheet, confidence: 0.93),
      DeclaredCrop.tomato,
    );

    void expectNoDiagnosisSpoken(DiagnosisExplanation e) {
      for (final text in [e.plainText, e.detailedText]) {
        expect(text, isNot(contains('%')));
        expect(text, isNot(contains('pourcent')));
        expect(text, isNot(contains('93')));
        expect(text, isNot(contains('Confiance')));
        expect(text, isNot(contains('Le diagnostic est')));
        expect(text, isNot(contains('Helminthosporiose')));
        expect(text, isNot(contains('Gravité')));
        // Sans tréma, la synthèse vocale lit la conjonction « mais ».
        expect(text, isNot(contains(' mais ')));
      }
    }

    test('dit la plante attendue et comment reprendre la photo', () {
      final e = builder.build(
        result: mismatch,
        info: rejectionSheet,
        langCode: 'fr',
      );
      expectNoDiagnosisSpoken(e);
      expect(e.plainText, startsWith('Feuille de tomate non reconnue.'));
      expect(
        e.plainText,
        contains('La photo ne ressemble pas à une feuille de tomate.'),
      );
      expect(e.plainText, contains('Reprenez la photo d\'une feuille seule'));
      expect(e.plainText, contains('ICAT'));
      // La version détaillée ajoute les conseils de prise de vue.
      expect(e.detailedText, contains('20 cm'));
    });

    test('ne nomme pas la maladie même si sa fiche est passée', () {
      final e = builder.build(
        result: mismatch,
        info: maizeBlightSheet,
        langCode: 'fr',
      );
      expectNoDiagnosisSpoken(e);
      expect(e.plainText, startsWith('Feuille de tomate non reconnue.'));
    });

    test('maïs déclaré, tomate lue : parle du maïs', () {
      final e = builder.build(
        result: applyCropDeclaration(
          modelAnswer(sheetFor('Tomato___Late_blight')),
          DeclaredCrop.maize,
        ),
        info: rejectionSheet,
        langCode: 'fr',
      );
      expectNoDiagnosisSpoken(e);
      expect(e.plainText, startsWith('Feuille de maïs non reconnue.'));
      expect(e.plainText, isNot(contains('Mildiou')));
    });
  });

  group('Autre plante déclarée', () {
    const builder = DiagnosisExplanationBuilder();
    final refusal = otherCropRefusal();

    test('est un refus sans photo ni confiance', () {
      expect(refusal.isRefusal, isTrue);
      expect(refusal.outcome, DiagnosisOutcome.declaredOutOfScope);
      expect(refusal.imagePath, isEmpty);
      expect(refusal.confidence, 0);
      expect(refusal.rawModelLabel, isNull);
    });

    test('l\'explication dit le périmètre et vers qui se tourner', () {
      final e = builder.build(
        result: refusal,
        info: rejectionSheet,
        langCode: 'fr',
      );
      expect(e.plainText, startsWith('Autre plante.'));
      expect(e.plainText, contains('seulement la tomate et le maïs'));
      expect(e.plainText, contains('ICAT'));
      for (final text in [e.plainText, e.detailedText]) {
        expect(text, isNot(contains('Confiance')));
        expect(text, isNot(contains('Le diagnostic est')));
        expect(text, isNot(contains(' mais ')));
        // Aucune photo n'a été prise : pas de conseil de prise de vue.
        expect(text, isNot(contains('20 cm')));
      }
    });
  });

  group('Historique Hive', () {
    late Directory dir;

    setUp(() async {
      dir = await Directory.systemTemp.createTemp('declared_crop_hive_');
      Hive.init(dir.path);
    });

    tearDown(() async {
      await Hive.close();
      if (dir.existsSync()) dir.deleteSync(recursive: true);
    });

    test(
      'un diagnostic enregistré avant la déclaration reste lisible',
      () async {
        // Écrit comme le faisait l'adaptateur jusqu'au 10 décembre 2026.
        Hive.registerAdapter(_AdapterBefore20261211(), override: true);
        var box = await Hive.openBox<DiagnosisResult>('historique');
        await box.add(modelAnswer(maizeBlightSheet));
        await box.add(modelAnswer(rejectionSheet));
        await box.close();

        Hive.registerAdapter(DiagnosisResultAdapter(), override: true);
        box = await Hive.openBox<DiagnosisResult>('historique');
        final disease = box.getAt(0)!;
        final refusal = box.getAt(1)!;

        expect(disease.declaredCropKey, isNull);
        expect(disease.outcome, DiagnosisOutcome.diagnosis);
        expect(disease.label, 'Helminthosporiose du maïs');
        expect(refusal.outcome, DiagnosisOutcome.modelRefusal);
      },
    );

    test('un refus pour non-correspondance reste un refus relu', () async {
      Hive.registerAdapter(DiagnosisResultAdapter(), override: true);
      var box = await Hive.openBox<DiagnosisResult>('historique');
      await box.add(
        applyCropDeclaration(
          modelAnswer(maizeBlightSheet),
          DeclaredCrop.tomato,
        ),
      );
      await box.close();

      box = await Hive.openBox<DiagnosisResult>('historique');
      final stored = box.getAt(0)!;
      expect(stored.declaredCrop, DeclaredCrop.tomato);
      expect(stored.isRefusal, isTrue);
      expect(stored.outcome, DiagnosisOutcome.cropMismatch);
      expect(stored.label, 'Feuille de tomate non reconnue');
    });
  });
}

/// Copie de l'adaptateur généré avant l'ajout du champ 12 : 12 champs.
class _AdapterBefore20261211 extends TypeAdapter<DiagnosisResult> {
  @override
  final int typeId = 0;

  @override
  DiagnosisResult read(BinaryReader reader) =>
      throw UnimplementedError('écriture seulement');

  @override
  void write(BinaryWriter writer, DiagnosisResult obj) {
    writer
      ..writeByte(12)
      ..writeByte(0)
      ..write(obj.label)
      ..writeByte(1)
      ..write(obj.confidence)
      ..writeByte(2)
      ..write(obj.imagePath)
      ..writeByte(3)
      ..write(obj.treatmentAdvice)
      ..writeByte(4)
      ..write(obj.timestamp)
      ..writeByte(5)
      ..write(obj.diseaseName)
      ..writeByte(6)
      ..write(obj.diseaseDescription)
      ..writeByte(7)
      ..write(obj.severity)
      ..writeByte(8)
      ..write(obj.needsValidation)
      ..writeByte(9)
      ..write(obj.validationStatus)
      ..writeByte(10)
      ..write(obj.rawModelLabel)
      ..writeByte(11)
      ..write(obj.pendingSync);
  }
}

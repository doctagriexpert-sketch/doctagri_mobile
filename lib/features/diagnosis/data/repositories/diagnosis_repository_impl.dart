import 'dart:math' as math;
import 'dart:typed_data';
import 'package:dartz/dartz.dart';
import 'package:flutter/foundation.dart';
import 'package:injectable/injectable.dart';
import 'package:tflite_flutter/tflite_flutter.dart';

import '../../../../core/errors/failures.dart';
import '../../../../core/ml/model_manager.dart';
import '../../../../core/ml/image_preprocessor.dart';
import '../../domain/entities/diagnosis_result.dart';
import '../../domain/entities/disease_info.dart';
import '../../domain/repositories/diagnosis_repository.dart';
import '../../domain/repositories/disease_knowledge_repository.dart';

const double kConfidenceThreshold = 0.5;

/// Marge minimale top-1 − top-2 (en probabilité softmax) en dessous de
/// laquelle on considère le diagnostic comme ambigu. Au-dessus du seuil
/// de confiance brut [kConfidenceThreshold], un top-1 à 60% face à un
/// top-2 à 55% reste statistiquement fragile → on demande quand même
/// une validation humaine.
const double kAmbiguityMargin = 0.1;

/// Entropie de Shannon NORMALISÉE maximale tolérée pour un diagnostic
/// considéré comme fiable. Au-dessus, on demande une validation humaine.
///
/// L'entropie (∈ [0, 1] après normalisation) mesure l'étalement GLOBAL de la
/// distribution sur toutes les classes, là où [kConfidenceThreshold] et
/// [kAmbiguityMargin] ne regardent que les deux premières. C'est précisément
/// le signal utile face au risque hors-distribution : PlantVillage est
/// entraîné en laboratoire (feuilles détachées, fond uniforme) et, sur une
/// photo de terrain éloignée de ce domaine, le modèle répartit souvent sa
/// probabilité sur de nombreuses classes — un top-1 à 0.55 « gagne » avec une
/// marge correcte mais une distribution diffuse derrière. L'entropie attrape
/// ce cas que les seuils locaux laissent passer.
///
/// 0.6 est volontairement CONSERVATEUR (on n'abstient que sur des
/// distributions vraiment étalées) et n'a pas été calibré empiriquement —
/// à affiner avec un jeu de photos terrain étiquetées. Le sens du compromis
/// est sûr : au pire on demande une validation experte de trop.
const double kMaxEntropyForConfidentDiagnosis = 0.6;

/// Entropie de Shannon normalisée d'une distribution de probabilités, dans
/// [0, 1]. `0` = certitude (one-hot), `1` = ignorance totale (uniforme).
///
/// Normalisée par `log(n)` pour être comparable entre modèles au nombre de
/// classes différent (cassava 6 vs plantvillage 39). Retourne `0` pour une
/// distribution dégénérée (< 2 classes).
double normalizedEntropy(List<double> probs) {
  if (probs.length < 2) return 0.0;
  double h = 0.0;
  for (final p in probs) {
    if (p > 0) h -= p * math.log(p);
  }
  return (h / math.log(probs.length)).clamp(0.0, 1.0);
}

/// Règle pure de décision de validation, extraite pour pouvoir être
/// testée sans avoir à monter tout le pipeline d'inférence.
///
/// Une validation humaine est demandée si :
///   - la confiance du top-1 est en dessous de [kConfidenceThreshold], OU
///   - la marge top-1 − top-2 est en dessous de [kAmbiguityMargin]
///     (le modèle hésite entre deux classes proches), OU
///   - l'entropie normalisée dépasse [kMaxEntropyForConfidentDiagnosis]
///     (distribution diffuse, signal d'entrée hors-distribution).
///
/// [entropy] est optionnel (défaut 0.0 = jamais déclenchant) pour préserver
/// les appelants historiques ; le pipeline réel passe l'entropie mesurée.
bool shouldRequestValidation({
  required double confidence,
  required double margin,
  double entropy = 0.0,
}) =>
    confidence < kConfidenceThreshold ||
    margin < kAmbiguityMargin ||
    entropy > kMaxEntropyForConfidentDiagnosis;

/// Validation demandée pour une sortie du modèle : jamais pour un refus
/// ([kRejectionModelLabel]), qui n'a pas de diagnostic à faire confirmer ;
/// sinon la règle de [shouldRequestValidation].
bool requestsValidationFor({
  required String rawLabel,
  required double confidence,
  required double margin,
  double entropy = 0.0,
}) =>
    rawLabel != kRejectionModelLabel &&
    shouldRequestValidation(
      confidence: confidence,
      margin: margin,
      entropy: entropy,
    );

/// Heuristique : la sortie brute d'un modèle ressemble-t-elle à une
/// distribution de probabilités (toutes valeurs ≥ ~0 et somme ≈ 1) plutôt
/// qu'à des logits ?
///
/// Utilisé en repli quand [ModelProfile.outputsProbabilities] est `null`
/// (profil n'ayant pas déclaré explicitement le type de sortie). Empêche le
/// bug de double softmax de réapparaître silencieusement si un nouveau modèle
/// à softmax intégré est ajouté sans configuration.
///
/// La tolérance sur la somme (0.9–1.1) absorbe le bruit de quantification
/// (une sortie uint8 somme typiquement à 255/256 ≈ 0.996).
bool looksLikeProbabilities(List<double> values) {
  if (values.isEmpty) return false;
  double sum = 0.0;
  for (final v in values) {
    if (v < -1e-3) return false;
    sum += v;
  }
  return sum > 0.9 && sum < 1.1;
}

/// Format de tampon utilisé pour lire la sortie d'un modèle TFLite.
enum TensorBufferKind { uint8, float32, nestedList }

TensorBufferKind tensorBufferKindFor(TensorType outputType) {
  if (outputType == TensorType.uint8) return TensorBufferKind.uint8;
  if (outputType == TensorType.float32) return TensorBufferKind.float32;
  return TensorBufferKind.nestedList;
}

/// Alloue le tampon de sortie adapté au type de tenseur TFLite.
///
/// Pour `uint8` et `float32`, on utilise un `ByteBuffer` plat (`Uint8List` /
/// `Float32List`) afin d'éviter les conversions et listes `List<dynamic>` dans
/// `tflite_flutter`.
Object createOutputBuffer(TensorBufferKind kind, int numClasses) {
  switch (kind) {
    case TensorBufferKind.uint8:
      return Uint8List(numClasses).buffer;
    case TensorBufferKind.float32:
      return Float32List(numClasses).buffer;
    case TensorBufferKind.nestedList:
      return List<List<double>>.generate(
        1,
        (_) => List<double>.filled(numClasses, 0.0),
      );
  }
}

/// Extrait un `List<double>` typé depuis le tampon de sortie TFLite.
List<double> readRawOutputValues(
  Object output,
  TensorBufferKind kind,
  int numClasses, {
  int zeroPoint = 0,
  double scale = 0.0,
}) {
  switch (kind) {
    case TensorBufferKind.uint8:
      final rawOutput = (output as ByteBuffer).asUint8List(0, numClasses);
      return List<double>.generate(
        numClasses,
        (i) => (rawOutput[i] - zeroPoint) * scale,
      );
    case TensorBufferKind.float32:
      return List<double>.from(
        (output as ByteBuffer).asFloat32List(0, numClasses),
      );
    case TensorBufferKind.nestedList:
      final row = (output as List)[0] as List;
      return List<double>.generate(
        numClasses,
        (i) => (row[i] as num).toDouble(),
      );
  }
}

@LazySingleton(as: DiagnosisRepository)
class DiagnosisRepositoryImpl implements DiagnosisRepository {
  final DiseaseKnowledgeRepository knowledgeRepository;

  DiagnosisRepositoryImpl({required this.knowledgeRepository});

  @override
  Future<Either<Failure, DiagnosisResult>> analyzeImage(
    String imagePath,
  ) async {
    try {
      final modelManager = ModelManager.instance;
      if (!modelManager.isReady) {
        // Le chargement des modèles est différé en background depuis main.dart.
        // On attend jusqu'à 6 s pour couvrir la race condition rare où
        // l'utilisateur lance un diagnostic très rapidement après le démarrage.
        const step = Duration(milliseconds: 250);
        const maxWait = Duration(seconds: 6);
        var waited = Duration.zero;
        while (!modelManager.isReady && waited < maxWait) {
          await Future.delayed(step);
          waited += step;
        }
        if (!modelManager.isReady) {
          return const Left(
            ModelFailure(
              'Le modèle IA est encore en cours de chargement. '
              'Veuillez patienter un instant et réessayer.',
            ),
          );
        }
      }

      // ── Chemin unique ──
      // Une image, un modele, un resultat.
      //
      // Il n'y a volontairement plus de fusion multi-modeles, de detecteur
      // de culture, de filtre de domaine ni de rejet "background". Ces
      // couches avaient ete ecrites pour un pipeline a plusieurs modeles
      // qui n'existe plus : avec le modele actuel elles etaient toutes
      // inertes, tout en rendant le comportement impossible a predire.
      // Ce que l'ecran affiche est ce que le modele a repondu, sans
      // arbitrage intermediaire.
      //
      // Le rejet des plantes hors perimetre n'est donc PAS decide ici : il
      // appartient au modele, via sa classe [kRejectionModelLabel]. Ce code
      // ne fait que la reconnaitre pour la presenter comme un refus, jamais
      // comme une maladie (cf. ML-02 et UI-02 dans docs/technical-debt.md).
      final loaded = modelManager.active;
      if (loaded == null) {
        return const Left(ModelFailure('Aucun modele charge.'));
      }

      final preprocessed = await preprocessImage(
        imagePath,
        inputSize: loaded.profile.inputSize,
        mean: loaded.profile.mean,
        std: loaded.profile.std,
      );

      final output = _runInferenceFor(loaded, preprocessed);
      if (output == null) {
        return const Left(ModelFailure('Aucun resultat concluant.'));
      }

      final rawLabel = output.topLabel;
      final confidence = output.topConfidence;
      final isRejection = rawLabel == kRejectionModelLabel;

      // Signal d'incertitude unique. Il ne remplace jamais le diagnostic :
      // il demande une confirmation humaine. Le resultat reste celui du
      // modele. Un refus n'a pas de diagnostic a faire confirmer.
      final needsValidation = requestsValidationFor(
        rawLabel: rawLabel,
        confidence: confidence,
        margin: output.margin,
        entropy: output.entropy,
      );

      final info = knowledgeRepository.getDiseaseByLabel(rawLabel);
      if (isRejection && info == null) {
        // Fiche absente : le refus reste un refus, jamais un libelle brut
        // presente comme une maladie.
        return Right(
          DiagnosisResult(
            label: 'Culture non reconnue',
            confidence: confidence,
            imagePath: imagePath,
            treatmentAdvice:
                "Aucun traitement proposé : aucune maladie n'a été "
                'identifiée. Si la plante est une tomate ou un maïs, '
                'reprenez la photo sur une feuille seule et bien éclairée.',
            diseaseName: 'Culture non reconnue',
            diseaseDescription:
                'DoctAgri ne reconnaît ni une tomate ni un maïs sur cette '
                'photo et ne se prononce pas.',
            severity: 'aucune',
            rawModelLabel: rawLabel,
          ),
        );
      }
      if (info != null) {
        return Right(
          DiagnosisResult(
            label: info.displayName,
            confidence: confidence,
            imagePath: imagePath,
            treatmentAdvice: _buildTreatmentText(info),
            diseaseName: info.displayName,
            diseaseDescription: info.description,
            severity: info.severity,
            needsValidation: needsValidation,
            rawModelLabel: rawLabel,
          ),
        );
      }

      final formattedLabel = _formatLabel(rawLabel);
      return Right(
        DiagnosisResult(
          label: formattedLabel,
          confidence: confidence,
          imagePath: imagePath,
          treatmentAdvice:
              "Diagnostic identifie : $formattedLabel.\n\n"
              "Consultez un agronome ou un agent agricole pour confirmer ce "
              "diagnostic et obtenir un traitement adapte.",
          diseaseName: formattedLabel,
          diseaseDescription:
              "Resultat du modele, pas encore documente dans la base de "
              "connaissances.",
          severity: 'inconnu',
          needsValidation: true,
          rawModelLabel: rawLabel,
        ),
      );
    } catch (e) {
      if (kDebugMode) debugPrint('Erreur analyse: $e');
      return Left(CacheFailure('Erreur lors de l\'analyse: ${e.toString()}'));
    }
  }

  _InferenceOutput? _runInferenceFor(
    LoadedModel loaded,
    PreprocessedImage preprocessed,
  ) {
    final interpreter = loaded.interpreter;
    final labels = loaded.labels;
    final outputTensor = interpreter.getOutputTensor(0);
    final outputShape = outputTensor.shape;
    final outputKind = tensorBufferKindFor(outputTensor.type);
    final numClasses = outputShape.last;

    final Object output = createOutputBuffer(outputKind, numClasses);

    final inputTensor = interpreter.getInputTensor(0);
    final inputType = inputTensor.type;

    final Object input = inputType == TensorType.uint8
        ? preprocessed.uint8Pixels.buffer
        : preprocessed.float32Input.buffer;

    interpreter.run(input, output);

    final quantParams = outputTensor.params;
    final List<double> rawValues = readRawOutputValues(
      output,
      outputKind,
      numClasses,
      zeroPoint: quantParams.zeroPoint,
      scale: quantParams.scale,
    );

    // Les modèles embarqués exportent une couche softmax finale : leur sortie
    // est DÉJÀ une distribution de probabilités. Leur ré-appliquer un softmax
    // (calibratedSoftmax) serait un double softmax qui écrase la confiance
    // (99 % → ~35 % sur 6 classes, ~7 % sur 39). On route donc selon le type
    // de sortie déclaré par le profil, avec auto-détection en repli.
    final outputsProbabilities =
        loaded.profile.outputsProbabilities ??
        looksLikeProbabilities(rawValues);
    final probs = outputsProbabilities
        ? temperatureScaleProbabilities(
            rawValues,
            temperature: loaded.profile.temperature,
          )
        : calibratedSoftmax(rawValues, temperature: loaded.profile.temperature);
    if (probs.isEmpty) return null;

    // Top-1 et top-2 en un seul passage (O(n)) plutôt que de trier.
    int topIdx = 0;
    double topProb = probs[0];
    double secondProb = 0.0;

    for (int i = 1; i < probs.length; i++) {
      final p = probs[i];
      if (p > topProb) {
        secondProb = topProb;
        topProb = p;
        topIdx = i;
      } else if (p > secondProb) {
        secondProb = p;
      }
    }

    if (topIdx < 0 || topIdx >= labels.length) {
      if (kDebugMode) {
        debugPrint(
          '⚠️ Model ${loaded.profile.id}: index $topIdx hors labels (${labels.length})',
        );
      }
      return null;
    }

    final entropy = normalizedEntropy(probs);

    final rawLabel = labels[topIdx];
    if (kDebugMode) {
      final marginPct = ((topProb - secondProb) * 100).toStringAsFixed(1);
      debugPrint(
        '🏷️ ${loaded.profile.id}: $rawLabel '
        '(${(topProb * 100).toStringAsFixed(1)}%, marge $marginPct pts, '
        'H ${entropy.toStringAsFixed(2)})',
      );
    }
    return _InferenceOutput(
      topLabel: rawLabel,
      topConfidence: topProb,
      secondConfidence: secondProb,
      entropy: entropy,
    );
  }

  String _buildTreatmentText(DiseaseInfo info) {
    final buffer = StringBuffer();

    if (info.isHealthy) {
      buffer.writeln(info.description);
      if (info.treatments.isNotEmpty) {
        buffer.writeln();
        for (final step in info.treatments.first.steps) {
          buffer.writeln('• $step');
        }
      }
      return buffer.toString().trim();
    }

    for (final treatment in info.treatments) {
      buffer.writeln('${treatment.method} :');
      for (final step in treatment.steps) {
        buffer.writeln('  • $step');
      }
      buffer.writeln();
    }

    if (info.products.isNotEmpty) {
      buffer.writeln('Produits recommandés :');
      for (final product in info.products) {
        buffer.writeln('  • ${product.name}');
        buffer.writeln('    Dosage : ${product.dosage}');
      }
    }

    return buffer.toString().trim();
  }

  String _formatLabel(String rawLabel) {
    return rawLabel
        .replaceAll('___', ' - ')
        .replaceAll('_', ' ')
        .replaceAll(' healthy', ' (Sain)')
        .trim();
  }
}

/// Sortie structurée d'une inférence sur un modèle donné. Conserve à la
/// fois le top-1, le top-2 et la probabilité de la classe "Background"
/// (si le modèle en possède une) pour permettre l'aval de :
///   - calculer la marge top-1 − top-2 (QW3)
///   - rejeter l'image dès que le modèle voit beaucoup de background,
///     même si Background n'est pas top-1 (QW4)
/// sans avoir à re-trier les probabilités.
class _InferenceOutput {
  final String topLabel;
  final double topConfidence;
  final double secondConfidence;

  /// Entropie normalisée de la distribution complète (cf. [normalizedEntropy]).
  /// Signal d'incertitude global, complémentaire de [margin].
  final double entropy;

  const _InferenceOutput({
    required this.topLabel,
    required this.topConfidence,
    required this.secondConfidence,
    required this.entropy,
  });

  double get margin => topConfidence - secondConfidence;
}

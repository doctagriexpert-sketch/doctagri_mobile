import 'package:equatable/equatable.dart';
import 'package:hive/hive.dart';

import 'crop_declaration.dart';

part 'diagnosis_result.g.dart';

/// Classe de rejet entraînée dans le modèle embarqué : le modèle la choisit
/// quand la photo ne montre ni une tomate ni un maïs.
///
/// Ce n'est pas une maladie. Un résultat portant ce label est un REFUS de
/// diagnostiquer : aucun nom de maladie, aucun traitement, aucune confiance
/// présentée comme une fiabilité. Voir ML-02 et UI-02 dans
/// `docs/technical-debt.md`.
const String kRejectionModelLabel = 'Autre___hors_perimetre';

@HiveType(typeId: 0)
class DiagnosisResult extends Equatable {
  @HiveField(0)
  final String label;

  @HiveField(1)
  final double confidence;

  @HiveField(2)
  final String imagePath;

  @HiveField(3)
  final String treatmentAdvice;

  @HiveField(4)
  final DateTime timestamp;

  // ── Nouveaux champs enrichis ──

  /// Nom lisible de la maladie (depuis la base de connaissances)
  @HiveField(5)
  final String? diseaseName;

  /// Description claire du problème pour l'agriculteur
  @HiveField(6)
  final String? diseaseDescription;

  /// Niveau de gravité: aucune, faible, modéré, grave, critique
  @HiveField(7)
  final String? severity;

  /// Si true, le score de confiance est sous le seuil — validation recommandée
  @HiveField(8)
  final bool needsValidation;

  /// Statut de validation humaine: null, pending, validated, rejected
  @HiveField(9)
  final String? validationStatus;

  /// Label brut retourné par le modèle TFLite (ex: "Tomato___Early_Blight")
  @HiveField(10)
  final String? rawModelLabel;

  /// Flag indiquant que ce diagnostic est en attente de synchronisation
  @HiveField(11)
  final bool pendingSync;

  /// Plante déclarée par l'agriculteur avant la photo
  /// ([DeclaredCrop.storageKey]). `null` pour un diagnostic enregistré avant
  /// le 11 décembre 2026 : il garde alors son comportement d'origine. Champ
  /// local, jamais envoyé au serveur (contrat incertain, DATA-01).
  @HiveField(12)
  final String? declaredCropKey;

  DiagnosisResult({
    required this.label,
    required this.confidence,
    required this.imagePath,
    this.treatmentAdvice = '',
    DateTime? timestamp,
    this.diseaseName,
    this.diseaseDescription,
    this.severity,
    this.needsValidation = false,
    this.validationStatus,
    this.rawModelLabel,
    this.pendingSync = false,
    this.declaredCropKey,
  }) : timestamp = timestamp ?? DateTime.now();

  /// Le modèle a refusé de se prononcer : la photo ne relève ni de la tomate
  /// ni du maïs. Dérivé de [rawModelLabel], déjà persisté : les diagnostics
  /// enregistrés avant l'arrivée de la classe de rejet restent lisibles.
  bool get isOutOfScope => rawModelLabel == kRejectionModelLabel;

  DeclaredCrop? get declaredCrop =>
      DeclaredCrop.fromStorageKey(declaredCropKey);

  /// Ce que l'application montre, selon la déclaration et le label du modèle
  /// ([decideOutcome]).
  DiagnosisOutcome get outcome =>
      decideOutcome(declaredCrop: declaredCrop, rawModelLabel: rawModelLabel);

  /// Aucun diagnostic n'est présenté : refus du modèle, culture qui ne
  /// correspond pas à la déclaration, ou autre plante déclarée. Ni nom de
  /// maladie, ni confiance, ni traitement.
  bool get isRefusal => outcome != DiagnosisOutcome.diagnosis;

  DiagnosisResult copyWith({
    String? label,
    double? confidence,
    String? imagePath,
    String? treatmentAdvice,
    DateTime? timestamp,
    String? diseaseName,
    String? diseaseDescription,
    String? severity,
    bool? needsValidation,
    String? validationStatus,
    String? rawModelLabel,
    bool? pendingSync,
    String? declaredCropKey,
  }) {
    return DiagnosisResult(
      label: label ?? this.label,
      confidence: confidence ?? this.confidence,
      imagePath: imagePath ?? this.imagePath,
      treatmentAdvice: treatmentAdvice ?? this.treatmentAdvice,
      timestamp: timestamp ?? this.timestamp,
      diseaseName: diseaseName ?? this.diseaseName,
      diseaseDescription: diseaseDescription ?? this.diseaseDescription,
      severity: severity ?? this.severity,
      needsValidation: needsValidation ?? this.needsValidation,
      validationStatus: validationStatus ?? this.validationStatus,
      rawModelLabel: rawModelLabel ?? this.rawModelLabel,
      pendingSync: pendingSync ?? this.pendingSync,
      declaredCropKey: declaredCropKey ?? this.declaredCropKey,
    );
  }

  @override
  List<Object?> get props => [
    label,
    confidence,
    imagePath,
    treatmentAdvice,
    timestamp,
    diseaseName,
    diseaseDescription,
    severity,
    needsValidation,
    validationStatus,
    rawModelLabel,
    pendingSync,
    declaredCropKey,
  ];
}

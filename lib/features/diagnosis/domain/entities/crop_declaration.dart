import 'diagnosis_result.dart';

/// Plante que l'agriculteur DÉCLARE photographier, avant la photo.
///
/// C'est sa réponse, pas une déduction : aucune sortie du modèle ne sert à
/// la choisir. Elle sert de filet tant que la classe de rejet du modèle ne
/// refuse pas assez les autres cultures (ML-02 dans
/// `docs/technical-debt.md`, décision 0002 dans `docs/decisions/`).
///
/// [storageKey] est la valeur persistée dans Hive : ne jamais la changer pour
/// une valeur existante, les diagnostics déjà enregistrés la portent.
enum DeclaredCrop {
  tomato('tomate'),
  maize('mais'),
  other('autre');

  const DeclaredCrop(this.storageKey);

  final String storageKey;

  /// `null` pour un diagnostic enregistré avant la déclaration de culture,
  /// ou pour une valeur inconnue.
  static DeclaredCrop? fromStorageKey(String? key) {
    for (final crop in values) {
      if (crop.storageKey == key) return crop;
    }
    return null;
  }
}

/// Culture à laquelle appartient un label du modèle embarqué, d'après son
/// préfixe : `Tomato___*` → tomate, `Corn___*` → maïs. `null` pour la classe
/// de rejet, un label absent ou tout autre préfixe.
DeclaredCrop? cropOfModelLabel(String? rawModelLabel) {
  if (rawModelLabel == null) return null;
  if (rawModelLabel.startsWith('Tomato___')) return DeclaredCrop.tomato;
  if (rawModelLabel.startsWith('Corn___')) return DeclaredCrop.maize;
  return null;
}

/// Ce que l'application montre pour un couple (déclaration, réponse du
/// modèle).
enum DiagnosisOutcome {
  /// Résultat normal : maladie ou plante saine de la culture déclarée.
  diagnosis,

  /// Le modèle a répondu sa classe de rejet [kRejectionModelLabel].
  modelRefusal,

  /// Le modèle a nommé une classe d'une autre culture que celle déclarée,
  /// ou une classe dont la culture est inconnue. Refus : jamais de nom de
  /// maladie, de confiance ni de traitement.
  cropMismatch,

  /// L'agriculteur a déclaré une autre plante que la tomate et le maïs :
  /// aucune inférence n'est faite.
  declaredOutOfScope,
}

/// Règle de décision, pure.
///
/// - Déclaration « autre plante » : refus, quel que soit le label.
/// - Classe de rejet du modèle : refus du modèle.
/// - Pas de déclaration (diagnostic enregistré avant le 11 décembre 2026) :
///   comportement antérieur, le label du modèle fait foi.
/// - Culture du label différente de la culture déclarée, ou inconnue :
///   refus pour non-correspondance. Une culture qu'on ne sait pas rattacher à
///   la déclaration ne peut pas la confirmer.
/// - Sinon : résultat normal.
///
/// La déclaration ne fait jamais apparaître une maladie que le modèle n'a
/// pas nommée : elle ne peut que refuser.
DiagnosisOutcome decideOutcome({
  required DeclaredCrop? declaredCrop,
  required String? rawModelLabel,
}) {
  if (declaredCrop == DeclaredCrop.other) {
    return DiagnosisOutcome.declaredOutOfScope;
  }
  if (rawModelLabel == kRejectionModelLabel) {
    return DiagnosisOutcome.modelRefusal;
  }
  if (declaredCrop == null) return DiagnosisOutcome.diagnosis;
  if (cropOfModelLabel(rawModelLabel) != declaredCrop) {
    return DiagnosisOutcome.cropMismatch;
  }
  return DiagnosisOutcome.diagnosis;
}

/// Ce qui est conservé d'un résultat.
enum DiagnosisPersistence {
  /// Historique local et file de synchronisation, comme avant.
  saveAndSync,

  /// Historique local seulement. Un refus pour non-correspondance garde le
  /// label de la maladie que le modèle a répondu ; le serveur ne connaît pas
  /// la déclaration (contrat incertain, DATA-01), il lirait donc une maladie
  /// qui n'a jamais été montrée.
  saveLocalOnly,

  /// Rien : sans photo ni réponse du modèle, il n'y a rien à revoir.
  none,
}

DiagnosisPersistence persistenceFor(DiagnosisOutcome outcome) {
  switch (outcome) {
    case DiagnosisOutcome.diagnosis:
    case DiagnosisOutcome.modelRefusal:
      return DiagnosisPersistence.saveAndSync;
    case DiagnosisOutcome.cropMismatch:
      return DiagnosisPersistence.saveLocalOnly;
    case DiagnosisOutcome.declaredOutOfScope:
      return DiagnosisPersistence.none;
  }
}

/// Titre d'un refus pour non-correspondance, selon la culture déclarée.
String cropMismatchTitle(DeclaredCrop declared) => switch (declared) {
  DeclaredCrop.tomato => 'Feuille de tomate non reconnue',
  DeclaredCrop.maize => 'Feuille de maïs non reconnue',
  DeclaredCrop.other => kOtherCropTitle,
};

/// Message d'un refus pour non-correspondance. Rédigé pour la lecture à
/// voix haute : phrases courtes, « maïs » toujours accentué (sans tréma, la
/// synthèse vocale lit la conjonction « mais »).
String cropMismatchMessage(DeclaredCrop declared) {
  final leaf = switch (declared) {
    DeclaredCrop.tomato => 'une feuille de tomate',
    DeclaredCrop.maize => 'une feuille de maïs',
    DeclaredCrop.other => 'une feuille',
  };
  return 'La photo ne ressemble pas à $leaf. Aucune maladie n\'est '
      'annoncée. Reprenez la photo d\'une feuille seule, à plat, bien '
      'éclairée. Si la plante n\'est ni une tomate ni du maïs, DoctAgri ne '
      'peut pas la diagnostiquer : demandez conseil à un agent agricole de '
      'l\'ICAT.';
}

const String kOtherCropTitle = 'Autre plante';

const String kOtherCropMessage =
    'DoctAgri diagnostique seulement la tomate et le maïs. Pour cette '
    'plante, il ne peut rien dire. Demandez conseil à un agent agricole de '
    'l\'ICAT ou à un agronome.';

/// Applique la déclaration de l'agriculteur à la réponse du modèle.
///
/// Le résultat porte toujours la déclaration. En cas de non-correspondance,
/// le libellé, la description, la gravité et le conseil sont remplacés par
/// le refus, et aucune validation n'est demandée ; [DiagnosisResult.rawModelLabel]
/// garde la réponse réelle du modèle, pour pouvoir mesurer ce qu'il a dit.
/// Dans les autres cas, le résultat du modèle est inchangé.
DiagnosisResult applyCropDeclaration(
  DiagnosisResult modelResult,
  DeclaredCrop declared,
) {
  final declaredResult = modelResult.copyWith(
    declaredCropKey: declared.storageKey,
  );
  if (declaredResult.outcome != DiagnosisOutcome.cropMismatch) {
    return declaredResult;
  }
  final title = cropMismatchTitle(declared);
  final message = cropMismatchMessage(declared);
  return declaredResult.copyWith(
    label: title,
    diseaseName: title,
    diseaseDescription: message,
    severity: 'aucune',
    treatmentAdvice: message,
    needsValidation: false,
  );
}

/// Résultat affiché quand l'agriculteur déclare une autre plante : aucune
/// photo, aucune inférence, aucune confiance. N'est jamais enregistré
/// ([persistenceFor]).
DiagnosisResult otherCropRefusal({DateTime? timestamp}) => DiagnosisResult(
  label: kOtherCropTitle,
  confidence: 0,
  imagePath: '',
  treatmentAdvice: kOtherCropMessage,
  timestamp: timestamp,
  diseaseName: kOtherCropTitle,
  diseaseDescription: kOtherCropMessage,
  severity: 'aucune',
  declaredCropKey: DeclaredCrop.other.storageKey,
);

/// Ce que l'agriculteur a demandé : une plante déclarée et, sauf pour une
/// autre plante, une photo. Argument de navigation vers l'écran de résultat.
class DiagnosisRequest {
  final DeclaredCrop declaredCrop;
  final String? imagePath;

  const DiagnosisRequest.photo({
    required this.declaredCrop,
    required String this.imagePath,
  }) : assert(declaredCrop != DeclaredCrop.other);

  const DiagnosisRequest.otherCrop()
    : declaredCrop = DeclaredCrop.other,
      imagePath = null;
}

import 'package:flutter/material.dart';

import '../../../../core/constants/colors.dart';
import '../../../../core/constants/radius.dart';
import '../../../../core/constants/spacing.dart';
import '../../../diagnosis/domain/entities/crop_declaration.dart';

/// Question posée à voix haute par le bouton haut-parleur du sélecteur.
const String kCropQuestionSpeech =
    'Quelle plante voulez-vous photographier ? Touchez la tomate, le maïs, '
    'ou autre plante.';

/// Choix de la plante photographiée, avant la photo.
///
/// Trois grands boutons utilisables sans savoir lire : l'image (les mêmes
/// emojis que les fiches de conseils par culture) porte le sens, le mot court
/// le confirme. La réponse est la déclaration de l'agriculteur ; elle n'est
/// déduite d'aucune sortie du modèle.
class CropSelector extends StatelessWidget {
  final ValueChanged<DeclaredCrop> onSelected;

  /// Lit la question à voix haute. Bouton masqué si `null`.
  final VoidCallback? onListen;

  const CropSelector({super.key, required this.onSelected, this.onListen});

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: SingleChildScrollView(
        padding: Spacing.pagePadding,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Expanded(
                  child: Text(
                    'Quelle plante ?',
                    style: TextStyle(
                      color: AppColors.bark,
                      fontSize: 24,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                if (onListen != null)
                  IconButton.filledTonal(
                    key: const Key('crop-question-listen'),
                    tooltip: 'Écouter la question',
                    iconSize: 30,
                    onPressed: onListen,
                    icon: const Icon(
                      Icons.volume_up_rounded,
                      color: AppColors.primary,
                    ),
                  ),
              ],
            ),
            Gaps.v21,
            _CropButton(
              key: const Key('crop-choice-tomato'),
              emoji: '🍅',
              label: 'Tomate',
              color: AppColors.danger,
              onTap: () => onSelected(DeclaredCrop.tomato),
            ),
            Gaps.v14,
            _CropButton(
              key: const Key('crop-choice-maize'),
              emoji: '🌽',
              label: 'Maïs',
              color: AppColors.warning,
              onTap: () => onSelected(DeclaredCrop.maize),
            ),
            Gaps.v14,
            _CropButton(
              key: const Key('crop-choice-other'),
              emoji: '🌿',
              label: 'Autre plante',
              color: AppColors.fog,
              onTap: () => onSelected(DeclaredCrop.other),
            ),
          ],
        ),
      ),
    );
  }
}

class _CropButton extends StatelessWidget {
  final String emoji;
  final String label;
  final Color color;
  final VoidCallback onTap;

  const _CropButton({
    super.key,
    required this.emoji,
    required this.label,
    required this.color,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: label,
      excludeSemantics: true,
      child: Material(
        color: AppColors.card,
        borderRadius: AppRadius.cardMain,
        child: InkWell(
          onTap: onTap,
          borderRadius: AppRadius.cardMain,
          child: Container(
            constraints: const BoxConstraints(minHeight: 104),
            padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
            decoration: BoxDecoration(
              borderRadius: AppRadius.cardMain,
              border: Border.all(color: color, width: 3),
            ),
            child: Row(
              children: [
                Text(emoji, style: const TextStyle(fontSize: 56)),
                Gaps.h21,
                Expanded(
                  child: Text(
                    label,
                    style: const TextStyle(
                      color: AppColors.bark,
                      fontSize: 26,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

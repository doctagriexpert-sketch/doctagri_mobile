import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;

import '../../../../core/constants/colors.dart';
import '../../../../core/constants/radius.dart';
import '../../../../core/constants/spacing.dart';
import '../../../../core/constants/typography.dart';
import '../../domain/photo_credit.dart';

/// À propos : ce que DoctAgri sait faire, et d'où viennent les données de son
/// modèle. Les crédits sont une obligation des licences CC-BY et CC-BY-SA
/// (LIC-01) et la citation PlantVillage est demandée par ses auteurs.
class AboutPage extends StatefulWidget {
  const AboutPage({super.key});

  static const creditsAsset = 'assets/data/credits_photos.txt';

  @override
  State<AboutPage> createState() => _AboutPageState();
}

class _AboutPageState extends State<AboutPage> {
  late final Future<List<PhotoCredit>> _credits = rootBundle
      .loadString(AboutPage.creditsAsset)
      .then(parsePhotoCredits);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.surface,
      appBar: AppBar(
        backgroundColor: AppColors.card,
        foregroundColor: AppColors.bark,
        elevation: 0,
        title: Text('À propos', style: AppTypography.h2Dark),
      ),
      body: FutureBuilder<List<PhotoCredit>>(
        future: _credits,
        builder: (context, snapshot) {
          final credits = snapshot.data ?? const <PhotoCredit>[];
          return ListView.builder(
            padding: Spacing.pagePadding,
            itemCount: 1 + credits.length,
            itemBuilder: (context, index) {
              if (index == 0) return _Intro(creditsCount: credits.length);
              final credit = credits[index - 1];
              return Padding(
                padding: const EdgeInsets.symmetric(vertical: 2),
                child: Text(
                  '${credit.author} — ${credit.licences.join(', ')}',
                  style: AppTypography.caption,
                ),
              );
            },
          );
        },
      ),
    );
  }
}

class _Intro extends StatelessWidget {
  final int creditsCount;

  const _Intro({required this.creditsCount});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const _Section(
          title: 'Ce que fait DoctAgri',
          body:
              'DoctAgri aide à reconnaître les maladies de la tomate et du '
              'maïs sur une photo de feuille, sans connexion. Pour toute autre '
              'plante, il ne se prononce pas. Quand la photo ne lui suffit pas, '
              'il le dit et demande une nouvelle photo. Ses résultats ne '
              "remplacent pas l'avis d'un agent agricole de l'ICAT ou d'un "
              'agronome.',
        ),
        const _Section(
          title: 'Photos de laboratoire',
          body:
              'Les maladies ont été apprises sur les photos PlantVillage : '
              'Hughes, D. P., Salathé, M. (2015). An open access repository of '
              'images on plant health to enable the development of mobile '
              'disease diagnostics. arXiv:1511.08060. Mohanty, S. P., '
              'Hughes, D. P., Salathé, M. (2016). Using deep learning for '
              'image-based plant disease detection. Frontiers in Plant '
              'Science 7:1419.',
        ),
        _Section(
          title: 'Photos de champ',
          body:
              'Pour apprendre à refuser les autres plantes, le modèle a vu '
              '7 460 photos de champ publiées sur iNaturalist '
              '(www.inaturalist.org) sous licences CC0, CC-BY et CC-BY-SA. '
              "Merci à leurs ${creditsCount > 0 ? '$creditsCount ' : ''}auteurs, "
              'cités ci-dessous avec la licence de leurs photos.',
        ),
        Gaps.v11,
      ],
    );
  }
}

class _Section extends StatelessWidget {
  final String title;
  final String body;

  const _Section({required this.title, required this.body});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 14),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppColors.card,
        borderRadius: AppRadius.medium,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: AppTypography.h3),
          Gaps.v7,
          Text(
            body,
            style: TextStyle(fontSize: 13, color: AppColors.bark, height: 1.45),
          ),
        ],
      ),
    );
  }
}

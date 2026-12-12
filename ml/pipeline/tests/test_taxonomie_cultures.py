"""Tests de la taxonomie des cultures (ml/pipeline/taxonomie_cultures.py).

Les libellés testés sont ceux réellement relevés dans le dépôt
(script 12, rapports P07), plus les variantes que la taxonomie doit absorber.
"""

import importlib.util
from pathlib import Path
import sys
import unittest

SPEC = importlib.util.spec_from_file_location(
    "taxonomie_cultures", Path(__file__).parents[1] / "taxonomie_cultures.py"
)
taxonomie = importlib.util.module_from_spec(SPEC)
# Une dataclass retrouve son module par sys.modules : l'y inscrire avant.
sys.modules[SPEC.name] = taxonomie
SPEC.loader.exec_module(taxonomie)
classer = taxonomie.classer


class MaisEtTomateDansLePerimetre(unittest.TestCase):
    """Tout ce qui est du maïs s'appelle Mais, tout ce qui est de la tomate Tomate."""

    def test_toutes_les_ecritures_du_mais(self):
        for libelle in ["Mais", "Maïs", "MAIS", "mais", "Mais (jeune)", "Mais_jeune",
                        "Maïs-jeune", "MaisJeune", "Mais jeune plant", "Mais (plantule)", "  Mais  ",
                        "Maize", "Corn"]:
            with self.subTest(libelle=libelle):
                c = classer(libelle)
                self.assertEqual((c.nom, c.statut, c.groupe), ("Mais", "perimetre", "mais"))

    def test_toutes_les_ecritures_de_la_tomate(self):
        for libelle in ["Tomate", "tomates", "Tomate (jeune)", "Tomate_plantule", "Tomato"]:
            with self.subTest(libelle=libelle):
                c = classer(libelle)
                self.assertEqual((c.nom, c.statut), ("Tomate", "perimetre"))

    def test_le_perimetre_n_entre_jamais_dans_autre(self):
        for libelle in ["Mais", "Mais (jeune) / graminee (a confirmer)", "Piment/Tomate (plantule",
                        "Tomate/Piment", "Mixte (mais + manioc)", "Tomate ?"]:
            with self.subTest(libelle=libelle):
                self.assertNotEqual(classer(libelle).statut, "autre")


class CasAmbigus(unittest.TestCase):
    def test_perimetre_avec_doute_ou_autre_plante(self):
        self.assertEqual(classer("Mais (jeune) / graminee (a confirmer)").statut, "ambigu")
        self.assertEqual(classer("Piment/Tomate (plantule").statut, "ambigu")
        # Ce libellé partait dans « autre » avec la correspondance exacte.
        self.assertEqual(classer("Tomate/Piment").statut, "ambigu")

    def test_plantule_indeterminee(self):
        c = classer("Indetermine (plantule)")
        self.assertEqual((c.statut, c.groupe), ("ambigu", "indetermine"))
        self.assertEqual(classer("").statut, "ambigu")


class HorsPerimetre(unittest.TestCase):
    def test_manioc_seul_et_manioc_incertain(self):
        for libelle in ["Manioc", "Manioc (jeune plant)", "Manioc (jeune)", "manioc_jeune"]:
            with self.subTest(libelle=libelle):
                c = classer(libelle)
                self.assertEqual((c.nom, c.statut, c.groupe), ("Manioc", "autre", "manioc"))
        for libelle in ["Manioc (jeune) / Cleome (a confirmer)", "Mixte (laitue + manioc)"]:
            with self.subTest(libelle=libelle):
                c = classer(libelle)
                self.assertEqual((c.statut, c.groupe), ("autre", "manioc-incertain"))

    def test_cultures_connues(self):
        attendus = {
            "Laitue": ("Laitue", "laitue"),
            "Oignon / ciboule": ("Oignon", "oignon"),
            "Sorgho": ("Sorgho", "sorgho"),
            "Petit mil": ("Mil", "mil"),
            "Riz (jeune)": ("Riz", "riz"),
            "Gboma": ("Gboma", "gboma"),
            "Aubergine": ("Aubergine", "aubergine"),
            "Ornemental/aromatique (Plectranthus": ("Plectranthus", "plectranthus"),
        }
        for libelle, (nom, groupe) in attendus.items():
            with self.subTest(libelle=libelle):
                c = classer(libelle)
                self.assertEqual((c.nom, c.statut, c.groupe, c.connu), (nom, "autre", groupe, True))

    def test_sans_plante(self):
        for libelle in ["Aucune (hors-sujet: animal)", "Aucune (hors-sujet: debris)"]:
            with self.subTest(libelle=libelle):
                c = classer(libelle)
                self.assertEqual((c.nom, c.statut, c.groupe), ("Sans plante", "autre", "sans-plante"))

    def test_plante_inconnue_signalee_mais_refusee(self):
        c = classer("Moringa (jeune)")
        self.assertEqual((c.nom, c.statut, c.groupe, c.connu), ("Moringa", "autre", "moringa", False))

    def test_maison_n_est_pas_du_mais(self):
        self.assertNotEqual(classer("Plante de maison").statut, "perimetre")

    def test_aucun_groupe_ne_ressemble_au_perimetre(self):
        # Le notebook écarte tout groupe dont le nom évoque la tomate ou le
        # maïs : un groupe « autre » ne doit jamais porter un tel nom.
        mots = ("tomat", "mais", "ma-s", "maize", "corn")
        for libelle in ["Laitue", "Manioc", "Sorgho", "Graminee", "Aucune (x)", "Moringa",
                        "Mixte (laitue + manioc)", "Oignon / ciboule"]:
            with self.subTest(libelle=libelle):
                c = classer(libelle)
                self.assertEqual(c.statut, "autre")
                self.assertFalse(any(m in c.groupe for m in mots), c.groupe)


if __name__ == "__main__":
    unittest.main()

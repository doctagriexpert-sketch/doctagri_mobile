"""Taxonomie des cultures : un nom canonique par culture, un statut par photo.

Pourquoi ce module existe
-------------------------
Les libellés de culture de `data/field_labels.csv` ont été écrits librement
(par `08_vlm_label.py`, puis retouchés à la main) : le même maïs apparaît
sous `Mais`, `Maïs`, `Mais (jeune)`, `Mais_jeune`... Le script 12 décidait
du périmètre par correspondance exacte avec `Mais` : toute autre écriture du
maïs partait dans la classe de rejet et apprenait au modèle à refuser ce
qu'il doit diagnostiquer.

Ce module ramène chaque libellé à :

- un **nom canonique** sans accent (`Mais`, `Tomate`, `Manioc`, `Laitue`...) :
  tout ce qui est du maïs s'appelle `Mais`, quel que soit le stade ou
  l'écriture ; de même pour `Tomate` ;
- un **statut** face au périmètre du modèle actif (tomate et maïs) :
  `perimetre` (à diagnostiquer), `autre` (à refuser : classe
  `Autre___hors_perimetre`) ou `ambigu` (ni l'un ni l'autre tant qu'un
  agronome n'a pas tranché) ;
- un **groupe** : le nom du sous-dossier dans l'archive de la classe de rejet,
  par lequel le notebook mesure le refus culture par culture.

Règles, dans l'ordre
--------------------
1. On compare sans accent, sans casse, `_` et `-` lus comme des espaces.
2. Aucune plante dans le cadre (`Aucune (...)`) : `Sans plante`, statut `autre`.
3. Si le libellé nomme le maïs ou la tomate :
   - seul, avec ou sans stade (`jeune`, `plantule`...) : statut `perimetre` ;
   - avec une autre plante (`Piment/Tomate`) ou un doute (`a confirmer`) :
     statut `ambigu`. Une photo qui est peut-être du maïs ne doit pas
     apprendre au modèle à refuser le maïs.
4. Sinon, toutes les plantes nommées sont hors périmètre : statut `autre`.
   - Le manioc a deux groupes : `manioc` (manioc seul, la mesure de ML-02) et
     `manioc-incertain` (mélangé ou douteux, entraîné mais pas mesuré).
   - Une plante connue de la taxonomie prend son nom canonique.
   - Une plante inconnue garde son libellé nettoyé et est signalée
     (`connu=False`) : elle va quand même dans « autre », parce qu'elle ne
     nomme ni la tomate ni le maïs, mais il faut l'ajouter à `ALIAS`.
5. Rien d'identifiable et un doute (`Indetermine (plantule)`) : statut
   `ambigu`. Une plantule indéterminée peut être une jeune tomate.

Ajouter une culture : une ligne dans `ALIAS`, puis un cas dans
`ml/pipeline/tests/test_taxonomie_cultures.py`.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Périmètre du modèle actif (assets/models/tomate_mais/). Un nom de cette
# liste n'entre JAMAIS dans la classe de rejet.
PERIMETRE = ("Mais", "Tomate")

# Nom canonique -> expression reconnue dans un libellé normalisé (sans
# accent, minuscules, `_` et `-` remplacés par des espaces). L'ordre ne
# compte pas : un libellé peut nommer plusieurs plantes.
#
# `mais(?!on)` : « mais » est aussi une conjonction française, mais elle ne
# figure pas dans un nom de culture ; on exclut seulement « maison ».
ALIAS = {
    # Périmètre
    "Mais": r"\bmais(?!on)|\bmaize\b|\bcorn\b",
    "Tomate": r"\btomat",
    # Graminées : les plus proches du maïs, donc les plus utiles à refuser
    "Sorgho": r"\bsorgh",
    "Mil": r"\bmil\b|\bmillet\b|\bpetit mil\b",
    "Riz": r"\briz\b|\brice\b",
    "Canne a sucre": r"\bcanne\b",
    "Graminee": r"\bgramin",
    # Solanacées : les plus proches de la tomate
    "Piment": r"\bpiment|\bpepper\b|\bpoivron",
    "Aubergine": r"\baubergine|\beggplant\b",
    "Gboma": r"\bgboma\b|\bmacrocarpon\b",
    "Pomme de terre": r"\bpomme de terre\b|\bpotato\b",
    # Autres cultures du Togo
    "Manioc": r"\bmanioc\b|\bcassava\b",
    "Igname": r"\bigname|\byam\b",
    "Patate douce": r"\bpatate",
    "Arachide": r"\barachide|\bpeanut\b|\bgroundnut\b",
    "Niebe": r"\bniebe\b|\bcowpea\b",
    "Haricot": r"\bharicot|\bbean\b",
    "Soja": r"\bsoja\b|\bsoybean\b",
    "Gombo": r"\bgombo|\bokra\b",
    "Coton": r"\bcoton|\bcotton\b",
    "Laitue": r"\blaitue|\bsalade|\blettuce\b",
    "Oignon": r"\boignon|\bciboule|\bonion\b",
    "Basilic": r"\bbasilic|\bbasil\b",
    "Amarante": r"\bamarante|\bamaranth",
    "Plectranthus": r"\bplectranthus\b",
    "Cleome": r"\bcleome\b",
    "Adventice": r"\badventice|\bweed",
}

_DOUTE = re.compile(r"a confirmer|\?|incertain|indetermine|inconnu|non identifie")
_SANS_PLANTE = re.compile(r"^aucune\b|^sans plante\b")
_STADE = re.compile(r"\((?:[^)]*)\)?|\b(?:jeunes?|plants?|plantules?|adultes?|feuilles?|stade \w+)\b")


@dataclass(frozen=True)
class Culture:
    libelle: str  # libellé d'origine, intact
    nom: str  # nom canonique
    statut: str  # "perimetre", "autre" ou "ambigu"
    groupe: str  # sous-dossier dans l'archive de la classe de rejet
    connu: bool  # False : plante absente de ALIAS, à ajouter


def normaliser(texte: str) -> str:
    """Minuscules, sans accent, `_` et `-` lus comme des espaces."""
    decompose = unicodedata.normalize("NFKD", texte)
    sans_accent = "".join(c for c in decompose if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[_\-]", " ", sans_accent.lower())).strip()


def slug(texte: str) -> str:
    """Nom de dossier sûr : minuscules sans accent, un tiret pour le reste."""
    return re.sub(r"[^a-z0-9]+", "-", normaliser(texte)).strip("-") or "inconnu"


def plantes_nommees(cle: str) -> list[str]:
    """Noms canoniques reconnus dans un libellé normalisé, dans l'ordre de ALIAS."""
    return [nom for nom, motif in ALIAS.items() if re.search(motif, cle)]


def _nettoyer(libelle: str) -> str:
    """Libellé inconnu sans ses indications de stade, pour nommer son groupe."""
    reste = _STADE.sub(" ", normaliser(libelle))
    reste = re.sub(r"[^a-z0-9 ]+", " ", reste)
    reste = re.sub(r"\s+", " ", reste).strip()
    return reste.capitalize() if reste else "Inconnu"


def classer(libelle: str) -> Culture:
    """Nom canonique, statut et groupe d'un libellé de culture."""
    brut = (libelle or "").strip()
    cle = normaliser(brut)
    doute = bool(_DOUTE.search(cle))

    if _SANS_PLANTE.search(cle):
        return Culture(brut, "Sans plante", "autre", "sans-plante", True)

    plantes = plantes_nommees(cle)
    dans_perimetre = [p for p in plantes if p in PERIMETRE]

    if dans_perimetre:
        nom = dans_perimetre[0]
        if doute or len(plantes) > 1:
            return Culture(brut, nom, "ambigu", slug(nom) + "-incertain", True)
        return Culture(brut, nom, "perimetre", slug(nom), True)

    if not plantes:
        if doute or not cle:
            return Culture(brut, "Indetermine", "ambigu", "indetermine", True)
        nom = _nettoyer(brut)
        return Culture(brut, nom, "autre", slug(nom), False)

    if "Manioc" in plantes:
        if doute or len(plantes) > 1:
            return Culture(brut, "Manioc", "autre", "manioc-incertain", True)
        return Culture(brut, "Manioc", "autre", "manioc", True)

    nom = plantes[0]
    if doute or len(plantes) > 1:
        # Toutes les plantes nommées sont hors périmètre : refuser reste juste.
        return Culture(brut, nom, "autre", slug(nom) + "-incertain", True)
    return Culture(brut, nom, "autre", slug(nom), True)

# DoctAgri ML Pipeline
#
# ETAT AU 8 DECEMBRE 2026 — lire avant de lancer une cible.
#
# Les cibles export / quantize / validate / benchmark / package / all
# appartiennent a la chaine de quantification INT8 qui a produit l'ancien
# modele manioc. Cette chaine n'est plus rejouable depuis le depot :
#
#   - son point de depart `plant_disease_model.keras` (~395 Mo) est exclu
#     par .gitignore et n'est pas heberge ;
#   - son espace de labels `assets/models/labels.txt` a ete retire du depot
#     (docs/technical-debt.md, ML-03) ;
#   - son produit `assets/models/model.tflite` a ete retire aussi.
#
# Ces cibles refusent donc de s'executer, avec le detail de ce qui manque,
# plutot que de nourrir les scripts avec des chemins morts. Les scripts 01 a
# 06 eux-memes restent generiques : les appeler directement avec des chemins
# valides fonctionne.
#
# Le seul modele embarque, `assets/models/tomate_mais/`, ne vient pas de
# cette chaine. Il est entraine et exporte par
# `ml/notebooks/doctagri_tomate_mais_notebook.ipynb` dans Google Colab, en
# float32 normalise ImageNet et non en INT8. Procedure : `ml/README.md`.
#
# Les deux cibles encore utiles sont annotate-ensemble et evaluate-field.
# Elles exigent `/data/`, ignore par git : sans ces fichiers les scripts
# s'arretent avec un message explicite.

.PHONY: help export quantize validate benchmark package all clean \
        annotate-ensemble evaluate-field _chaine-int8-retiree

help:
	@echo "DoctAgri ML Pipeline"
	@echo "==================="
	@echo "Cibles actives :"
	@echo "  annotate-ensemble - Annotation par comite des photos de terrain (09)"
	@echo "  evaluate-field    - Evaluation du modele embarque sur photos terrain (10)"
	@echo ""
	@echo "Cibles historiques, desactivees (chaine INT8 de l'ancien modele manioc) :"
	@echo "  export quantize validate benchmark package all"
	@echo "  Lire l'en-tete de ce Makefile et docs/technical-debt.md (ML-03)."
	@echo ""
	@echo "Modele embarque : assets/models/tomate_mais/ (float32, 14 classes)."
	@echo "Son entrainement se fait dans Colab : voir ml/README.md."

# `export` est aussi une directive GNU Make : la cible porte donc sa recette
# en propre plutot qu'une dependance, qui n'etait pas executee.
export: _chaine-int8-retiree
quantize: _chaine-int8-retiree
validate: _chaine-int8-retiree
benchmark: _chaine-int8-retiree
package: _chaine-int8-retiree
all: _chaine-int8-retiree

_chaine-int8-retiree:
	@echo "REFUS : cible de la chaine de quantification INT8 historique."
	@echo ""
	@echo "Fichiers absents du depot, necessaires pour la rejouer :"
	@echo "  - plant_disease_model.keras (~395 Mo, exclu par .gitignore)"
	@echo "  - assets/models/labels.txt  (retire : docs/technical-debt.md, ML-03)"
	@echo "  - un jeu de test etiquete"
	@echo ""
	@echo "Le modele embarque actuel, assets/models/tomate_mais/, est en"
	@echo "float32 normalise ImageNet et vient du notebook Colab"
	@echo "ml/notebooks/doctagri_tomate_mais_notebook.ipynb. Le quantifier en"
	@echo "INT8 par cette chaine produirait un modele que l'application"
	@echo "prepare autrement."
	@echo ""
	@echo "Pour utiliser quand meme un script sur un autre modele, l'appeler"
	@echo "directement : chacun prend tous ses chemins en argument."
	@exit 1

annotate-ensemble:
	python 09_ensemble_annotate.py \
		--images_dir ../../data/field_photos \
		--output_csv ../../data/ensemble_annotations.csv

evaluate-field:
	python 10_evaluate_field_accuracy.py

clean:
	rm -rf ../savedmodel
	rm -f ../models/*.tflite
	rm -f ../models/registry.json

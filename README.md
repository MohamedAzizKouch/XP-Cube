# XP-Cube : ML et cubes OLAP pour l'analyse prédictive

Mini-projet SSAS, sujet 1. Auteurs : Syrine Maaref et Mohamed Aziz Kouch, ITBS Nabeul.

On intègre un modèle d'attrition des employés dans un cube SSAS Multidimensionnel. On pose ensuite la question de recherche suivante : **une fois additionnées le long des hiérarchies du cube, les probabilités individuelles donnent-elles le bon nombre de départs dans chaque cellule ?**

## Contenu

| Dossier | Contenu |
|---|---|
| `scripts/` | Entrepôt SQL Server (schéma, chargement, vérifications), requêtes MDX, chargement des scores, bancs d'essai (SQL contre MDX, temps de traitement du cube), audit par cellule (scripts 15 à 18), étude d'échelle (19 et 20), scores MLOps dans le cube (21) |
| `SSAS/` | Projet SSAS Multidimensionnel (Visual Studio / SSDT) |
| `data/` | Jeu IBM HR Analytics, scores et résultats de la première étude |
| `mlops/` | Lien avec le projet MLOps (modèle champion, API de scoring) |
| `compte_rendu_xpcube.tex` | Compte rendu de la première étude |
| `etude2/` | Étude de recherche : protocole préenregistré, code, résultats, article |
| `article/` | Article scientifique unique (LaTeX), résultats bruts des protocoles A, B et C |

## Étude 2 : audit et réparation de la calibration par cellule


- `etude2/PROTOCOLE.md` : le protocole, les hypothèses H1 à H5 et les tests, écrits avant les calculs de confirmation. Il n'a pas été déposé dans un registre externe : l'article parle donc d'hypothèses « fixées à l'avance » et non « préenregistrées ». Une section datée du 25/12/2026 liste les écarts et les compléments ajoutés après les résultats.
- `etude2/etude.py` : validation croisée imbriquée (5 plis, répétée), trois algorithmes (LR-lin, LR-cat, GBM) et des recalibrateurs (Platt, isotonique, CMC, MCB). Cinq jeux de données réels ou publics et des mondes semi-synthétiques (W-lin, W-cat, W-int, W-gbm, W-gbm-oof).
- `etude2/analyse.py` : tests des hypothèses, par bootstrap apparié et tests t appariés, avec correction de Holm. L'audit est calculé de trois façons : *groupé* (celle du protocole, biaisée), *par pli* (version principale) et *par pli sur des cellules communes* à toutes les méthodes (analyse de sensibilité).
- `etude2/tables.py` : tableaux LaTeX, données des figures et nombres cités dans le texte (`article/gen/nums.tex`).
- `etude2/test_etude.py` : 11 tests unitaires (roll-up exact, conditions de CMC, biais de l'audit groupé, cellules communes, etc.).
- `etude2/article/` : article au format IEEE sur deux colonnes (sources, `main.pdf`, figures générées par `tools/make_figures.py` et `tools/xpdiag.py`) et matériel supplémentaire (`supplement.pdf`).
- `etude2/out/run/` : sorties de la première exécution et scores hors échantillon. `etude2/out/run2/` : seconde exécution (mêmes graines, mesures supplémentaires, jeux Credit et Adult) et analyse finale dans `out/run2/analyse/` (2 000 tirages de bootstrap). `out/run/analyse/` garde l'analyse de la première version de l'article.
- `etude2/litterature.md` et `etude2/refs_guide.md` : état de l'art et vérification des références ; `etude2/crossref/` : notices Crossref des références.


### Reproduire

```bash
pip install numpy pandas scipy scikit-learn pytest
cd etude2
python -m pytest -q test_etude.py
python etude.py real --data comma --reps 1 --start 0 --out out/run
python etude.py sim  --data ibm --world cat --reps 5 --start 0 --bases LR-lin,LR-cat --out out/run
python vague.py 600     # exécute tous les lots de jobs.txt pas encore faits
python analyse.py out/run 2000
python tables.py out/run
cd article && tectonic main.tex
```

Les empreintes SHA-256 des jeux de données sont vérifiées au chargement.

### Principaux résultats

- **Les métriques globales cachent de grosses erreurs par cellule.** Sur HR_comma_sep, LR-lin a un ECE de 0,038. Pourtant, ses effectifs attendus sont faux de 7,5 points en moyenne sur les membres du cube, avec une dispersion φ = 22.
- **Une recalibration globale ne répare rien.** Platt et isotonique laissent ces écarts presque inchangés (φ = 22 et 20).
- **CMC répare l'essentiel.** CMC est un décalage log-cote régularisé par membre du cube : il divise l'erreur par cinq et rejoint presque un modèle réentraîné. MCB répare aussi les croisements, mais seulement quand les cellules sont assez grandes.
- **L'audit groupé est biaisé.** Additionner les scores hors échantillon des différents plis annule mécaniquement l'écart sur les cellules que le modèle a apprises. La proposition 3 de l'article le démontre, et la solution est d'auditer pli par pli.
- **8 hypothèses préenregistrées sur 10 sont confirmées.** H2 échoue sur HR_comma_sep (+12 %, pour une marge de 10 %) et H3 échoue sur IBM HR, où les cellules sont trop petites.
- **Jeu réel saoudien (exploratoire, ajouté après le préenregistrement).** Les modèles y sont déjà presque calibrés par cellule (φ entre 1,1 et 1,3) et les réparations changent peu. Le biais de l'audit groupé y apparaît nettement : φ = 0,05 en groupé contre 1,30 pli par pli pour LR-cat.

## Cube SSAS

- **Scores du projet MLOps.** Le cube utilise les scores du pipeline MLOps (dépôt `syrinemrf/mlops-cours-2026`, commit 8eaeec6 du 24/12/2026), réentraîné sur la partition d'apprentissage du cube (découpage 70/30). Le script `scripts/21_cube_scores_mlops_70_30.sql` les charge. Il sauvegarde d'abord les anciennes tables (`Sauv_*`) et contient le retour arrière en commentaire. Une requête MDX retrouve exactement les totaux de SQL.
- **Exactitude de l'audit.** Calculés en SQL dans l'entrepôt, N, O, E, V et z sont égaux aux valeurs de Python à 1e-8 près (script 15).
- **Passage à l'échelle.** `scripts/19_echelle_dw.sql` et `scripts/20_cloner_cube_echelle.ps1` créent des copies de l'entrepôt et du cube où chaque employé est répliqué 10, 100 ou 1 000 fois, jusqu'à 1,47 million de lignes de faits. `scripts/16_benchmark_traitement_cube.ps1` mesure les temps de traitement, enregistrés dans `data/benchmark_traitement_x*.csv` (médianes en ms) :

| Lignes | Base complète | Groupe descriptif | Groupe prédictif | Rafraîchissement des scores |
|---|---|---|---|---|
| 1 470 | 1 252 | 251 | 233 | 115 |
| 14 700 | 1 266 | 273 | 271 | 144 |
| 147 000 | 1 606 | 612 | 626 | 499 |
| 1 470 000 | 6 128 | 3 712 | 4 425 | 4 019 |

## Données

- **IBM HR Analytics Employee Attrition** : données fictives créées par IBM, diffusées sur Kaggle.
- **HR_comma_sep** : jeu Kaggle `giripujar/hr-analytics`, sous licence CC0, avec des données simulées. Les doublons exacts sont retirés avant tout découpage.
- **Saudi Employee Attrition** : vraie enquête menée auprès de 1 191 employés en Arabie saoudite, diffusée sur Mendeley Data (DOI 10.17632/6z2hty8php.1, licence CC BY 4.0). Le fichier `etude2/data/saudi.csv` en est une version nettoyée (espaces et casse normalisés), produite par `etude2/prepare_saudi.py` à partir du fichier « Original Dataset of Employee Attrition.xlsx ». Les données sont anonymes.

Les deux premiers jeux sont fictifs ou simulés ; le jeu saoudien est réel, mais anonyme (aucun identifiant personnel).

## Article scientifique : fiabilité de l'agrégation OLAP de probabilités d'attrition

Le document final est `article/XP-Cube_article.tex` (IEEEtran, pdfLaTeX deux fois ; `fig_fiabilite.pdf` à côté du `.tex`), avec un aperçu PDF. Question de recherche : comment intégrer des probabilités d'attrition calibrées dans un cube OLAP SSAS multidimensionnel, tout en garantissant la cohérence de leur agrégation et en évaluant la fiabilité statistique des indicateurs obtenus à différents niveaux organisationnels ?

Le jeu IBM HR Analytics est synthétique et transversal : le cube agrège des probabilités d'appartenance à la classe `Attrition=Yes`, pas des prévisions à un horizon futur.

| Étape | Fichier | Rôle |
|---|---|---|
| Protocole A | `scripts/protocole_A_jia.py` | reproduction du protocole de Jia (2026) : quatre modèles, SMOTE dans les plis |
| Protocole B | `scripts/protocole_B_xpcube.py` | 36 candidats, règle de sélection figée avant lecture du test, évaluation unique |
| Incertitude | `scripts/protocole_B2_incertitude.py` | bootstrap sur les employés, p-valeurs exactes (Poisson-binomiale), courbe de fiabilité |
| Explicabilité | `scripts/protocole_C_shap.py` | SHAP exact pour le modèle linéaire, table d'attribution (13 230 lignes) |
| Scores du cube | `scripts/export_scores_protocoleB.py`, `scripts/26_cube_scores_protocoleB.sql` | export puis chargement des 1 470 scores (1 029 `INSAMPLE`, 441 `FINAL`) |
| Attribution SHAP | `scripts/27_charger_attribution.sql`, `scripts/28_vue_attribution.sql` | `DimFacteurRisque`, `FactAttribution`, vue `vFactAttribution` |
| Matériel | `scripts/29_fiche_materiel.ps1` | fiche matérielle de la machine qui mesure les performances |

La procédure complète (commandes, ordre des scripts, droits du compte de service SSAS) est dans `article/README.md`.

**Résultats, à lire comme exploratoires (71 départs dans le test).** Les huit valeurs de ROC-AUC et de PR-AUC reproduites tombent dans les intervalles publiés par Jia. Le rééquilibrage (SMOTE, pondération) gonfle les probabilités moyennes ; la régression logistique sans rééquilibrage est presque calibrée. Sur le test, la calibration n'a pas d'effet démontrable (tous les intervalles de confiance incluent zéro). Les valeurs lues dans le cube déployé coïncident avec le calcul Python (test : 441 employés, 71 départs observés, 68,3 estimés calibrés).

**Données.** Le jeu IBM HR Analytics provient de Kaggle (licence affichée : « Database: Open Database, Contents: Database Contents ») ; relire le texte juridique avant toute redistribution de données dérivées. `Age`, `Gender` et `MaritalStatus` sont des attributs sensibles : ils ne servent qu'à un audit, avec accès restreint.

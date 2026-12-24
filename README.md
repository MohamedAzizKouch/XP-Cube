# XP-Cube : ML et cubes OLAP pour l'analyse prédictive

Mini-projet SSAS, sujet 1. Auteurs : Syrine Maaref et Mohamed Aziz Kouch, ITBS Nabeul.

On intègre un modèle d'attrition des employés dans un cube SSAS Multidimensionnel. On pose ensuite la question de recherche suivante : **une fois additionnées le long des hiérarchies du cube, les probabilités individuelles donnent-elles le bon nombre de départs dans chaque cellule ?**

## Contenu

| Dossier | Contenu |
|---|---|
| `scripts/` | Entrepôt SQL Server (schéma, chargement, vérifications), requêtes MDX, chargement des scores, bancs d'essai (SQL contre MDX, temps de traitement du cube), audit par cellule (scripts 15 à 18) |
| `SSAS/` | Projet SSAS Multidimensionnel (Visual Studio / SSDT) |
| `data/` | Jeu IBM HR Analytics, scores et résultats de la première étude |
| `mlops/` | Lien avec le projet MLOps (modèle champion, API de scoring) |
| `compte_rendu_xpcube.tex` | Compte rendu de la première étude |
| `etude2/` | Étude de recherche : protocole préenregistré, code, résultats, article |

## Étude 2 : audit et réparation de la calibration par cellule

- `etude2/PROTOCOLE.md` : le protocole, les hypothèses H1 à H5 et les tests, figés avant les calculs de confirmation.
- `etude2/etude.py` : validation croisée imbriquée (5 plis, répétée), trois algorithmes (LR-lin, LR-cat, GBM) et des recalibrateurs (Platt, isotonique, CMC, MCB). L'étude utilise des données réelles et des mondes semi-synthétiques (W-lin, W-cat, W-int, W-gbm).
- `etude2/analyse.py` : tests des hypothèses, par bootstrap apparié et tests t appariés, avec correction de Holm. L'audit est calculé de deux façons : *groupé* (préenregistré) et *par pli* (corrigé).
- `etude2/tables.py` : génération des tableaux LaTeX et des données des figures.
- `etude2/test_etude.py` : 8 tests unitaires (roll-up exact, conditions de CMC, biais de l'audit groupé, etc.).
- `etude2/article/` : article au format LNCS (sources et `main.pdf`).
- `etude2/out/` : sorties brutes (une ligne par réplication) et analyses. `out/run/analyse/` contient l'analyse finale (2 000 tirages de bootstrap) ; `analyse_B1000/` contient une version à 1 000 tirages, avec les mêmes verdicts.
- `etude2/litterature.md` et `etude2/refs_guide.md` : état de l'art et vérification des références.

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

Les empreintes SHA-256 des deux jeux de données sont vérifiées au chargement.

### Principaux résultats

- **Les métriques globales cachent de grosses erreurs par cellule.** Sur HR_comma_sep, LR-lin a un ECE de 0,038. Pourtant, ses effectifs attendus sont faux de 7,5 points en moyenne sur les membres du cube, avec une dispersion φ = 22.
- **Une recalibration globale ne répare rien.** Platt et isotonique laissent ces écarts presque inchangés (φ = 22 et 20).
- **CMC répare l'essentiel.** CMC est un décalage log-cote régularisé par membre du cube : il divise l'erreur par cinq et rejoint presque un modèle réentraîné. MCB répare aussi les croisements, mais seulement quand les cellules sont assez grandes.
- **L'audit groupé est biaisé.** Additionner les scores hors échantillon des différents plis annule mécaniquement l'écart sur les cellules que le modèle a apprises. La proposition 3 de l'article le démontre, et la solution est d'auditer pli par pli.
- **8 hypothèses préenregistrées sur 10 sont confirmées.** H2 échoue sur HR_comma_sep (+12 %, pour une marge de 10 %) et H3 échoue sur IBM HR, où les cellules sont trop petites.

## Données

- **IBM HR Analytics Employee Attrition** : données fictives créées par IBM, diffusées sur Kaggle.
- **HR_comma_sep** : jeu Kaggle `giripujar/hr-analytics`, sous licence CC0, avec des données simulées. Les doublons exacts sont retirés avant tout découpage.
- **Saudi Employee Attrition** : vraie enquête menée auprès de 1 191 employés en Arabie saoudite, diffusée sur Mendeley Data (DOI 10.17632/6z2hty8php.1, licence CC BY 4.0). Le fichier `etude2/data/saudi.csv` en est une version nettoyée (espaces et casse normalisés), produite par `etude2/prepare_saudi.py` à partir du fichier « Original Dataset of Employee Attrition.xlsx ». Les données sont anonymes.

Les deux premiers jeux sont fictifs ou simulés ; le jeu saoudien est réel, mais anonyme (aucun identifiant personnel).

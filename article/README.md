# Article scientifique XP-Cube (document unique)

- `XP-Cube_article.tex` : source LaTeX (IEEEtran, pdfLaTeX x2 sur Overleaf). Placer `fig_fiabilite.pdf` a cote du `.tex`.
- `XP-Cube_article.pdf` : apercu (gabarit IEEE approche ; la version finale se compile sur Overleaf).
- `resultats/` : sorties brutes des protocoles, d'ou viennent les tableaux de l'article.

## Reproduire les resultats (depuis la racine du depot)

```
pip install numpy pandas scikit-learn imbalanced-learn xgboost lightgbm shap matplotlib scipy
python scripts/protocole_A_jia.py data/WA_Fn-UseC_-HR-Employee-Attrition.csv article/resultats/outA
python scripts/protocole_B_xpcube.py data/WA_Fn-UseC_-HR-Employee-Attrition.csv article/resultats/outB
python scripts/protocole_B2_incertitude.py data/WA_Fn-UseC_-HR-Employee-Attrition.csv article/resultats/outB article/resultats/outB2
python scripts/protocole_C_shap.py data/WA_Fn-UseC_-HR-Employee-Attrition.csv article/resultats/outB article/resultats/outC
python scripts/export_scores_protocoleB.py data/WA_Fn-UseC_-HR-Employee-Attrition.csv article/resultats/outB/protocoleB_final.json data/scores_70_30_protocoleB.csv
```

Le protocole B est long (36 candidats, validation croisee repetee). Versions utilisees : Python 3.13, scikit-learn 1.9.1, xgboost 3.5.0, lightgbm 4.7.0, shap (voir `outC/shap_controles.json`).

## Charger le cube avec ces scores (ordre)

1. `scripts/01_schema.sql`, `02_import_ibm.py`, `03_remplir_dw.sql`, `06_ajouter_dimjeu.sql`, `07_tables_prediction.sql` (existants).
2. `scripts/26_cube_scores_protocoleB.sql` : scores du protocole B (remplace 11 et 21) ; attendu : 1029 / 441, test N=441, O=71, E brut 76,17, E calibre 68,30.
3. `scripts/27_charger_attribution.sql` : table SHAP (13 230 lignes, 441 employes, 30 variables).
4. `scripts/28_vue_attribution.sql` : vue `vFactAttribution` pour le cube.
5. Dans Visual Studio : ajouter la vue au DSV, la dimension `Dim Facteur Risque` (hierarchie Famille - Variable, cle `FacteurKey` seule), le groupe de mesures `Fact Attribution`, puis les mesures calculees (voir l'annexe A de l'article) ; deployer et traiter.

Note : le service SSAS (`NT Service\MSSQLServerOLAPService` sur une instance par defaut) doit avoir le droit de lecture sur `XP_Cube_DW` (`db_datareader`), sinon le traitement echoue avec « Impossible d'ouvrir la base de donnees ».
`scripts/29_fiche_materiel.ps1` : fiche materielle a lancer sur la machine qui execute les mesures de performance.

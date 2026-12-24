# Réponse du projet MLOps (attrition IBM HR) au projet XP-Cube

Le 24 décembre 2026. Dépôt `github.com/syrinemrf/mlops-cours-2026`, commit `8eaeec6` (branche `main`).
Script unique et reproductible : `C:\XP-Cube\mlops\export_scores_mlops.py`, lancé depuis la racine
du dépôt MLOps sous WSL (`.venv/bin/python /mnt/c/XP-Cube/mlops/export_scores_mlops.py`). Il ne
modifie ni le registre MLflow ni l'API.

## 1. Fait / pas fait

| Point | Statut | Détail |
|---|---|---|
| Empreinte du jeu IBM | **ÉTABLI** | `WA_Fn-UseC_-HR-Employee-Attrition.csv` : `a5c31e38…7659`, identique au `source.sha256` de `dataset.yaml` (le script s'arrête sinon). L'export du dépôt dérivé de ce fichier (`data/raw/dataset.csv`, 32 colonnes) a l'empreinte `27e7bebd…2a78`, recalculée et identique. |
| A. Scores 70/30 | **ÉTABLI** | Split lu dans `split_70_30_cr3.csv`, jamais recréé : 1029 Apprentissage, 441 Test (370 No / 71 Yes, vérifié). |
| A. Choix des hyperparamètres | **ÉTABLI** | Par CV 5 plis sur l'apprentissage seul. |
| A. Calibration | **ÉTABLI** | Sigmoïde, CV interne 5 plis, sur l'apprentissage seul. |
| B. OOF 10 × 5 | **ÉTABLI** | 14 700 lignes, sélection et calibration refaites dans chaque pli d'entraînement. |
| C. Sorties API et registre | **ÉTABLI** | Relevées le 24/12 vers 00 h 00 UTC, en lecture seule. |
| D. Parité ONNX | **ÉTABLI** | Pour la v9 servie : 9,06e-08 (ta valeur 9,97e-08 concernait la v7, au Lab 4). |
| Enregistrement du nouveau modèle comme `challenger` | **PAS FAIT, volontairement** | L'alias `@challenger` pointe déjà sur la v9 (voir C) et sert au pipeline de ré-entraînement continu. Le déplacer changerait l'état du projet MLOps. À décider avec Mohamed Aziz Kouch (question 1 ci-dessous). Le `run_70_30.json` indique donc « non enregistré ». |

## 2. Fichiers livrés

Dans `C:\XP-Cube\data\` (aucun fichier existant écrasé, sauf ceux de ce livrable lors des relances) :

- `scores_70_30.csv` : `EmployeeNumber,ScoreOrigine,ProbBrute,ProbCalibree`, 1470 lignes, sans doublon, valeurs dans [0 ; 1]. `FINAL` = 441 employés du Test ; `INSAMPLE` = 1029 de l'apprentissage (prédictions du modèle sur ses propres lignes d'entraînement : à ne jamais utiliser pour évaluer).
- `run_70_30.json` : algorithme, hyperparamètres, graine, versions, empreintes du jeu et du split, encodage, date, commit Git, statut du registre.
- `metrics_70_30.json` : résultats de toute la grille en CV (apprentissage) et métriques du test (brutes et calibrées).
- `scores_oof.csv` : `EmployeeNumber,Repetition,ProbBrute,ProbCalibree`, 14 700 lignes (1470 × 10).
- `oof_plis.csv` : hyperparamètres choisis dans chacun des 50 plis, AUC de CV interne, AUC du pli.
- `oof_resume.json` : protocole, AUC, Brier et ECE par répétition, moyenne et écart-type.

Dans `C:\XP-Cube\mlops\api\` : `health.json`, `metadata.json`, `version.json`, `openapi.json`,
`predict_request.json`, `predict_response.json`, `registre_mlflow.json`, `parite_onnx.txt`.

## 3. A. Split 70/30 (FINAL)

**Fait sur l'apprentissage (1029 lignes) uniquement :**
- Modèle : régression logistique scikit-learn (`max_iter=1000`, `random_state=42`) dans le Pipeline du dépôt. Numériques : imputation par la médiane puis `StandardScaler`. Catégorielles : imputation par le mode puis `OneHotEncoder` complet (pas de `drop_first`).
- Grille : C ∈ {0,001 ; 0,01 ; 0,1 ; 1 ; 10 ; 100} × `class_weight` ∈ {aucun, balanced}, `GridSearchCV`, `StratifiedKFold(5, shuffle=True, random_state=42)`, critère ROC AUC.
- **Retenu : C = 0,1, sans poids de classe.** AUC de CV 0,8466 ± 0,0412. C = 1 suit de près (0,8462) : la différence est dans le bruit.
- Calibration : `CalibratedClassifierCV(method="sigmoid", cv=StratifiedKFold 5 plis)`.
- Seuil : 0,5, donné par la règle du dépôt (`src.train.decision_threshold` : coûts 1:1 de `dataset.yaml`, sans poids de classe). Il est fixé avant le test, jamais optimisé.

**Fait sur le test (441 lignes) : une seule évaluation, aucune sélection.**

| Seuil 0,5 | ProbBrute | ProbCalibree |
|---|---|---|
| Accuracy | 0,8798 | 0,8934 |
| Précision | 0,8000 | 0,8158 |
| Rappel | 0,3380 | 0,4366 |
| F1 | 0,4752 | 0,5688 |
| ROC AUC | 0,8273 | 0,8267 |
| PR-AUC (précision moyenne) | 0,6450 | 0,6449 |
| PR-AUC (trapèzes) | 0,6429 | 0,6427 |
| Brier | 0,0922 | 0,0913 |
| Matrice (tn, fp, fn, tp) | 364, 6, 47, 24 | 363, 7, 40, 31 |

Valeurs arrondies à 4 décimales ; valeurs exactes dans `metrics_70_30.json`.

## 4. B. Hors échantillon (OOF)

- `RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=42)` sur les 1470 employés.
- Dans chaque pli d'entraînement : même grille et même `GridSearchCV` 5 plis, puis calibration sigmoïde par CV interne 5 plis. Le pli de test n'entre ni dans la sélection ni dans la calibration.
- Hyperparamètres retenus dans les 50 plis : C = 0,1 (33 fois), C = 1 (13), C = 100 (3), C = 10 (1), toujours sans poids de classe. Le détail par pli est dans `oof_plis.csv`.
- Moyenne sur 10 répétitions (écart-type entre répétitions) :
  - ROC AUC brute 0,8435 (0,0034), calibrée 0,8455 (0,0027) ;
  - Brier brute 0,0918 (0,0006), calibrée 0,0910 (0,0007) ;
  - ECE brute 0,0332 (0,0033), calibrée 0,0317 (0,0018).
- L'ECE est calculée sur 10 classes de largeur égale sur [0 ; 1] : moyenne pondérée de |probabilité moyenne − taux observé|. Ce n'est peut-être pas la même définition que ton ECE de 0,029 : **à comparer avec prudence**.
- **Non fait :** la calibration par cellule (niveau hiérarchique, ancienneté). Je n'ai pas recalculé tes écarts par cellule.

## 5. C. API et registre (lecture seule)

**API en ligne** (Google Cloud Run), relevée le 24/12 :
- `GET /health` → `{"status":"ok","model_loaded":true}` ; premier appel en 10,1 s (démarrage à froid, aucune instance sans trafic), puis environ 0,25 s.
- `GET /version` → `{"version":"2.1.8","model_version":"9"}`.
- `GET /metadata` : voir `metadata.json`. Modèle `scoring-model`, alias `champion`, version 9, run `06f69bed9bc447d3a257cb6b98a65141`, empreinte ONNX `5bfddac9…a943`, seuil 0,5, classe positive `Yes`.
- Schéma complet : `openapi.json` (pages `/docs` et `/openapi.json` publiques).

**`POST /predict`** (corps JSON) :
- Requête : `{"instances": [ {…27 champs…}, … ]}`, entre 1 et 1000 instances (`maxItems: 1000`, variable `MAX_BATCH` côté serveur). Les 27 champs sont tous obligatoires, et `null` est accepté (valeur imputée par le modèle).
- Champs numériques (nombre) : DailyRate, DistanceFromHome, HourlyRate, MonthlyIncome, MonthlyRate, NumCompaniesWorked, PercentSalaryHike, TotalWorkingYears, TrainingTimesLastYear, YearsAtCompany, YearsInCurrentRole, YearsSinceLastPromotion, YearsWithCurrManager.
- Champs catégoriels (chaîne non vide) : BusinessTravel, Department, EducationField, JobRole, OverTime, Education, EnvironmentSatisfaction, JobInvolvement, JobLevel, JobSatisfaction, PerformanceRating, RelationshipSatisfaction, StockOptionLevel, WorkLifeBalance.
- **Attention, format des 9 ordinaux** : l'API attend les libellés du dépôt, par exemple `"2: College"`, `"4: Very High"`, `"1: Level 1"`, `"3: Excellent"` (StockOptionLevel commence à `"0: …"`). Elle n'attend pas les entiers du CSV Kaggle. Correspondances : `src/download.py`, `ORDINAL_LEVELS`. **SUPPOSÉ, non testé** : un entier envoyé à la place donnerait une catégorie inconnue, ignorée par l'encodeur, donc une probabilité fausse sans aucune erreur.
- Âge, genre et situation familiale ne sont pas des entrées du modèle.
- Exemple réel (employés 1495 et 1246 du test 80/20 du dépôt, tous deux « No ») : requête dans `predict_request.json`, réponse :
  `{"model_version":"9","positive_class":"Yes","threshold":0.5,"predictions":[{"probability":0.047590941190719604,"prediction":0},{"probability":0.007236897945404053,"prediction":0}]}`

**URL** : rien n'est fixé côté MLOps pour le cube. Le dépôt donne l'adresse par `PROJECT=<id> ./deploy/gcp/cloud-run.sh url`, et le README la publie. Côté SSAS, c'est à toi de choisir où la configurer (variable d'environnement ou fichier de configuration). Adresse actuelle : `https://scoring-api-652468440725.europe-west1.run.app`. Elle restera en ligne au moins jusqu'à la publication des notes.

**Probabilité servie : brute, non calibrée.** Le modèle servi est la v9, sortie directe de la régression logistique exportée en ONNX, sans calibration.

**Registre MLflow `scoring-model`** (fichier `registre_mlflow.json`) : **ton journal est à corriger**.
- Aujourd'hui `@champion` = **v9** et `@challenger` = **v9**. La v7 n'est plus champion, la v8 n'est pas challenger.
- 9 versions :
  - v1 à v8 : régression logistique C = 1 sans poids, sauf v2 (modèle naïf, AUC 0,5) et v3 (C = 0,1, AUC 0,8361) ;
  - v1 et v4 à v8 : ROC AUC 0,8369 sur le test 80/20 ;
  - v9 : régression logistique C = 1, entraînée par le ré-entraînement continu sur un lot dérivé. ROC AUC du run 0,8020 (mesurée sur ce lot dérivé). Sur le test 80/20 habituel, son AUC est 0,817 (`reports/metrics-served.json` du dépôt).
- Ces AUC sont celles des runs MLflow, chacune mesurée sur le jeu de son run : **elles ne sont pas toutes comparables**.

## 6. D. Reproductibilité

- `packaging/app/verify_onnx.py` (dépôt), version exportée v9, 294 lignes de test : max |p_sklearn − p_onnx| = **9,06e-08**, mêmes décisions à 100 % au seuil 0,5.
- API en ligne contre ONNX local, sur les 2 lignes de l'exemple : écart de 0. API contre scikit-learn v9 : 4,2e-09.

## 7. Écarts avec tes chiffres (non alignés)

- **AUC test de la régression logistique : 0,8273 chez moi, contre 0,819 chez toi**, même split. Causes probables :
  - variables différentes : 27 prédicteurs chez moi (âge, genre et situation familiale exclus du modèle par choix d'équité, ADR-0002 du dépôt) ;
  - encodage différent : one-hot complet de 14 catégorielles, dont les 9 ordinaux, ce qui donne **72 variables** ;
  - les 44 variables chez toi viennent de `drop_first` et sans doute d'ordinaux gardés en numérique. **Non vérifié** : je n'ai pas ton code.
- **C = 0,1 : même choix que toi**, mais avec une marge très faible sur C = 1. Dans l'OOF, C = 0,1 est choisi 33 fois sur 50.
- **49 variables chez Jia** : écart non élucidé ici. L'étude de reproduction du dépôt (`research/jia2026`, PR #13) en compte 49 avec l'encodage de l'article.
- scikit-learn 1.9.1, comme toi. Pandas : 2.3.3 ici, contre 3.0.5 noté dans ton `run.json`.

## 8. Questions (non bloquantes, je n'ai rien fait de ce côté)

1. Faut-il vraiment enregistrer ce modèle 70/30 comme `@challenger` dans le registre MLflow du projet MLOps ? Cet alias pointe sur la v9 et sert au ré-entraînement continu. Je propose plutôt de ne rien enregistrer, ou de créer un modèle séparé (par exemple `scoring-model-cr3`). Accord de Mohamed Aziz Kouch requis dans les deux cas.
2. Veux-tu des scores servis par l'API (v9, split 80/20) en plus des fichiers ? Ils diffèrent de `scores_70_30.csv` : autre split, et C = 1.

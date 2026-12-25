-- 26 - Passage du cube aux scores du protocole B (article XP-Cube) : regression logistique a 49 variables, C = 0,1, sigmoide.
-- Remplace les scores MLOps du script 21 par data\scores_70_30_protocoleB.csv (export_scores_protocoleB.py).
-- Sauvegarde d'abord l'etat precedent (tables Sauv_*_mlops), une seule fois ; retour arriere en bas du fichier.
-- Usage : sqlcmd -S localhost -E -i 26_cube_scores_protocoleB.sql   puis retraiter le cube (ProcessFull).
USE XP_Cube_DW;
GO
SET NOCOUNT ON; SET XACT_ABORT ON;
-- Correctif : la colonne ScoreOrigine du script 07 est char(5), trop courte pour 'INSAMPLE' (8 caracteres).
IF EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID(N'dbo.FactPrediction') AND name = N'ScoreOrigine' AND max_length < 8)
BEGIN
  DECLARE @ck sysname, @cmd nvarchar(400);
  SELECT @ck = cc.name FROM sys.check_constraints cc WHERE cc.parent_object_id = OBJECT_ID(N'dbo.FactPrediction') AND cc.definition LIKE N'%ScoreOrigine%';
  IF @ck IS NOT NULL BEGIN SET @cmd = N'ALTER TABLE dbo.FactPrediction DROP CONSTRAINT ' + QUOTENAME(@ck); EXEC(@cmd); END
  ALTER TABLE dbo.FactPrediction ALTER COLUMN ScoreOrigine varchar(8) NOT NULL;
  ALTER TABLE dbo.FactPrediction ADD CONSTRAINT CK_FactPrediction_ScoreOrigine CHECK (ScoreOrigine IN ('OOF','FINAL','INSAMPLE'));
END
GO
IF OBJECT_ID(N'dbo.Sauv_FactPrediction_mlops', N'U') IS NULL SELECT * INTO dbo.Sauv_FactPrediction_mlops FROM dbo.FactPrediction;
IF OBJECT_ID(N'dbo.Sauv_ModelRun_mlops', N'U') IS NULL SELECT * INTO dbo.Sauv_ModelRun_mlops FROM dbo.ModelRun;
IF OBJECT_ID(N'dbo.Sauv_Jeu_avant_protocoleB', N'U') IS NULL SELECT EmployeeKey, JeuKey INTO dbo.Sauv_Jeu_avant_protocoleB FROM dbo.FactWorkforce;
GO
CREATE TABLE #split (EmployeeNumber int, Jeu nvarchar(20));
BULK INSERT #split FROM 'C:\XP-Cube\data\split_70_30_cr3.csv' WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001');
UPDATE #split SET Jeu = REPLACE(Jeu, CHAR(13), '');
CREATE TABLE #sc (EmployeeNumber int, ScoreOrigine varchar(8), ProbBrute float, ProbCalibree float);
BULK INSERT #sc FROM 'C:\XP-Cube\data\scores_70_30_protocoleB.csv' WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001');
IF (SELECT COUNT(*) FROM #split) <> 1470 OR (SELECT COUNT(*) FROM #sc) <> 1470 THROW 50001, 'fichiers incomplets', 1;
BEGIN TRANSACTION;
UPDATE w SET JeuKey = j.JeuKey
FROM dbo.FactWorkforce w JOIN #split s ON s.EmployeeNumber = w.EmployeeNumber JOIN dbo.DimJeu j ON j.Jeu = s.Jeu;
DELETE FROM dbo.FactPrediction;
DELETE FROM dbo.ModelRun;
INSERT INTO dbo.ModelRun (ModelRunId, Algorithme, Calibration, ParametresJson, Graine, Versions, EmpreinteDonnees, DateExecution, Statut)
VALUES (1, N'LogisticRegression', N'sigmoide',
 N'{"modele": "standardisation, 49 variables (encodage de Jia), L2, sans traitement du desequilibre", "C": 0.1, "penalty": "l2", "class_weight": null, "solver": "liblinear", "random_state": 42, "selection": "regle 1 ET sur PR-AUC, ROC-AUC puis Brier, simplicite", "split": "train_test_split 70/30 stratifie, graine 42", "calibration": "CalibratedClassifierCV sigmoide 5 plis"}',
 42, N'{"python": "3.13", "scikit-learn": "1.9.1", "pandas": "3.0.5", "numpy": "2.5.3", "scripts": "protocole_B_xpcube.py, export_scores_protocoleB.py"}',
 'a5c31e38bd7fafc9bc333884eb181b06b41b8e5e488e8f7ccb27199fb3be7659', '2026-12-25T16:00:00', N'final');
INSERT INTO dbo.FactPrediction (EmployeeKey, ModelRunId, ScoreOrigine, ProbBrute, ProbCalibree)
SELECT w.EmployeeKey, 1, s.ScoreOrigine, ROUND(s.ProbBrute, 9), ROUND(s.ProbCalibree, 9)
FROM #sc s JOIN dbo.FactWorkforce w ON w.EmployeeNumber = s.EmployeeNumber;
COMMIT;
GO
-- Contrôles (attendu : 1029 / 441 ; 1470 et 1 ; 0 incohérence jeu/origine)
SELECT j.Jeu, COUNT(*) AS N, SUM(w.AttritionObservee) AS O, SUM(p.ProbBrute) AS E_brut, SUM(p.ProbCalibree) AS E_cal
FROM dbo.FactWorkforce w JOIN dbo.DimJeu j ON j.JeuKey = w.JeuKey JOIN dbo.FactPrediction p ON p.EmployeeKey = w.EmployeeKey
GROUP BY j.Jeu;
SELECT COUNT(*) AS NbPrediction, COUNT(DISTINCT ModelRunId) AS NbModelRun FROM dbo.FactPrediction;
SELECT COUNT(*) AS IncoherencesJeuOrigine FROM dbo.FactPrediction p JOIN dbo.FactWorkforce w ON w.EmployeeKey = p.EmployeeKey
JOIN dbo.DimJeu j ON j.JeuKey = w.JeuKey WHERE (j.Jeu = N'Test' AND p.ScoreOrigine <> 'FINAL') OR (j.Jeu <> N'Test' AND p.ScoreOrigine = 'FINAL');
GO
/* Retour à l'état précédent :
BEGIN TRANSACTION;
DELETE FROM dbo.FactPrediction; DELETE FROM dbo.ModelRun;
INSERT dbo.ModelRun SELECT * FROM dbo.Sauv_ModelRun_mlops; INSERT dbo.FactPrediction SELECT * FROM dbo.Sauv_FactPrediction_mlops;
UPDATE w SET JeuKey = s.JeuKey FROM dbo.FactWorkforce w JOIN dbo.Sauv_Jeu_avant_protocoleB s ON s.EmployeeKey = w.EmployeeKey;
COMMIT;
*/



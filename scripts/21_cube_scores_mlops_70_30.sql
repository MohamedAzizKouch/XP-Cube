-- 21 - Passage du cube aux scores MLOps du 24/12/2026 (commit 8eaeec6 du dépôt MLOps, split 70/30 du CR3).
-- Remplace les scores provisoires (champion v7 reproduit, split 80/20, commit 3f5c357) par ceux de
-- data\scores_70_30.csv (export_scores_mlops.py) et aligne Dim Jeu sur data\split_70_30_cr3.csv.
-- Sauvegarde d'abord l'état précédent (tables Sauv_*), une seule fois ; retour arrière en bas du fichier.
-- Usage : sqlcmd -S localhost -E -i 21_cube_scores_mlops_70_30.sql   puis retraiter le cube (ProcessFull).
USE XP_Cube_DW;
GO
SET NOCOUNT ON; SET XACT_ABORT ON;
IF OBJECT_ID(N'dbo.Sauv_FactPrediction_v7', N'U') IS NULL SELECT * INTO dbo.Sauv_FactPrediction_v7 FROM dbo.FactPrediction;
IF OBJECT_ID(N'dbo.Sauv_ModelRun_v7', N'U') IS NULL SELECT * INTO dbo.Sauv_ModelRun_v7 FROM dbo.ModelRun;
IF OBJECT_ID(N'dbo.Sauv_Jeu_80_20', N'U') IS NULL SELECT EmployeeKey, JeuKey INTO dbo.Sauv_Jeu_80_20 FROM dbo.FactWorkforce;
GO
CREATE TABLE #split (EmployeeNumber int, Jeu nvarchar(20));
BULK INSERT #split FROM 'C:\XP-Cube\data\split_70_30_cr3.csv' WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001');
UPDATE #split SET Jeu = REPLACE(Jeu, CHAR(13), '');
CREATE TABLE #sc (EmployeeNumber int, ScoreOrigine varchar(8), ProbBrute float, ProbCalibree float);
BULK INSERT #sc FROM 'C:\XP-Cube\data\scores_70_30.csv' WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001');
IF (SELECT COUNT(*) FROM #split) <> 1470 OR (SELECT COUNT(*) FROM #sc) <> 1470 THROW 50001, 'fichiers incomplets', 1;
BEGIN TRANSACTION;
UPDATE w SET JeuKey = j.JeuKey
FROM dbo.FactWorkforce w JOIN #split s ON s.EmployeeNumber = w.EmployeeNumber JOIN dbo.DimJeu j ON j.Jeu = s.Jeu;
DELETE FROM dbo.FactPrediction;
DELETE FROM dbo.ModelRun;
INSERT INTO dbo.ModelRun (ModelRunId, Algorithme, Calibration, ParametresJson, Graine, Versions, EmpreinteDonnees, DateExecution, Statut)
VALUES (1, N'LogisticRegression (pipeline du dépôt MLOps, réentraînée sur l''apprentissage 70/30)', N'sigmoide',
 N'{"C": 0.1, "class_weight": null, "max_iter": 1000, "random_state": 42, "selection": "GridSearchCV 5 plis sur l''apprentissage", "split": "split_70_30_cr3.csv", "seuil_decision": 0.5}',
 42, N'{"scikit-learn": "1.9.1", "pandas": "2.3.3", "numpy": "2.5.3", "mlflow": "3.16.1", "origine": "depot syrinemrf/mlops-cours-2026, commit 8eaeec6 (24/12/2026)", "registre": "champion = v9 inchangé (modèle servi) ; ce modèle n''est pas enregistré"}',
 'a5c31e38bd7fafc9bc333884eb181b06b41b8e5e488e8f7ccb27199fb3be7659', '2026-12-24T00:41:24', N'final');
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
INSERT dbo.ModelRun SELECT * FROM dbo.Sauv_ModelRun_v7; INSERT dbo.FactPrediction SELECT * FROM dbo.Sauv_FactPrediction_v7;
UPDATE w SET JeuKey = s.JeuKey FROM dbo.FactWorkforce w JOIN dbo.Sauv_Jeu_80_20 s ON s.EmployeeKey = w.EmployeeKey;
COMMIT;
*/



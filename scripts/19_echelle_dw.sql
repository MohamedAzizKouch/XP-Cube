-- 19 - Étude d'échelle : copie de l'entrepôt XP_Cube_DW avec des faits multipliés par $(K).
-- Usage : sqlcmd -S localhost -E -v K=10 -i 19_echelle_dw.sql
-- Crée la base XP_Cube_DW_x$(K) (supprimée puis recréée si elle existe). La base d'origine n'est que lue.
-- Les dimensions sont copiées telles quelles ; chaque employé est répliqué K fois avec une nouvelle clé,
-- ses attributs et ses scores, ce qui garde les cardinalités des dimensions et multiplie les faits.
SET NOCOUNT ON;
IF DB_ID(N'XP_Cube_DW_x$(K)') IS NOT NULL
BEGIN
    ALTER DATABASE [XP_Cube_DW_x$(K)] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE [XP_Cube_DW_x$(K)];
END
GO
CREATE DATABASE [XP_Cube_DW_x$(K)];
GO
ALTER DATABASE [XP_Cube_DW_x$(K)] SET RECOVERY SIMPLE;
GO
USE [XP_Cube_DW_x$(K)];
GO
SELECT * INTO dbo.DimPoste       FROM XP_Cube_DW.dbo.DimPoste;
SELECT * INTO dbo.DimAnciennete  FROM XP_Cube_DW.dbo.DimAnciennete;
SELECT * INTO dbo.DimNiveau      FROM XP_Cube_DW.dbo.DimNiveau;
SELECT * INTO dbo.DimHeuresSup   FROM XP_Cube_DW.dbo.DimHeuresSup;
SELECT * INTO dbo.DimDeplacement FROM XP_Cube_DW.dbo.DimDeplacement;
SELECT * INTO dbo.DimJeu         FROM XP_Cube_DW.dbo.DimJeu;
SELECT * INTO dbo.ModelRun       FROM XP_Cube_DW.dbo.ModelRun;
-- table des réplications 0..K-1
;WITH n AS (SELECT TOP ($(K)) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS r FROM sys.all_objects a CROSS JOIN sys.all_objects b)
SELECT r INTO #rep FROM n;
SELECT ISNULL(CAST(w.EmployeeKey + 10000 * r.r AS int), 0) AS EmployeeKey, CAST(w.EmployeeNumber + 10000 * r.r AS int) AS EmployeeNumber,
       w.PosteKey, w.AncienneteKey, w.NiveauKey, w.HeuresSupKey, w.DeplacementKey, w.Effectif, w.AttritionObservee, w.RevenuMensuel, w.JeuKey
INTO dbo.FactWorkforce
FROM XP_Cube_DW.dbo.FactWorkforce w CROSS JOIN #rep r;
SELECT ISNULL(CAST(p.EmployeeKey + 10000 * r.r AS int), 0) AS EmployeeKey, p.ModelRunId, p.ScoreOrigine, p.ProbBrute, p.ProbCalibree
INTO dbo.FactPrediction
FROM XP_Cube_DW.dbo.FactPrediction p CROSS JOIN #rep r;
ALTER TABLE dbo.FactWorkforce ADD CONSTRAINT PK_FW PRIMARY KEY (EmployeeKey);
ALTER TABLE dbo.FactPrediction ADD CONSTRAINT PK_FP PRIMARY KEY (EmployeeKey, ModelRunId);
GO
DECLARE @v nvarchar(max) = (SELECT m.definition FROM XP_Cube_DW.sys.sql_modules m JOIN XP_Cube_DW.sys.views v ON v.object_id = m.object_id WHERE v.name = N'vFactPrediction');
EXEC (@v);
GO
-- lecture seule pour le compte du service SSAS (comme sur XP_Cube_DW)
IF USER_ID(N'NT SERVICE\MSOLAP$SSASDEV') IS NULL CREATE USER [NT SERVICE\MSOLAP$SSASDEV] FOR LOGIN [NT SERVICE\MSOLAP$SSASDEV];
ALTER ROLE db_datareader ADD MEMBER [NT SERVICE\MSOLAP$SSASDEV];
GO
SELECT (SELECT COUNT(*) FROM dbo.FactWorkforce) AS FactWorkforce, (SELECT COUNT(*) FROM dbo.FactPrediction) AS FactPrediction,
       (SELECT COUNT(*) FROM dbo.vFactPrediction) AS vFactPrediction;

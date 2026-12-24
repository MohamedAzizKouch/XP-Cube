-- 07 - XP-Cube : tables de prediction (ModelRun, FactPrediction, vFactPrediction)
-- Adapte au schema reel de C:\XP-Cube\scripts\01_schema.sql. Prerequis : 03 puis 06_ajouter_dimjeu.sql.
-- Non execute (pas d'acces a SQL Server depuis l'assistant) : a valider dans SSMS.
-- ScoreOrigine : 'FINAL' = employe du Test non vu par le modele ; 'OOF' = score hors echantillon (protocole B, plus tard) ;
-- 'INSAMPLE' = employe d'apprentissage score par un modele qui l'a vu (modele MLOps provisoire) : jamais a valider.
-- Remplacer XP_Cube_DW par le nom reel de la base.
USE XP_Cube_DW;
GO

IF OBJECT_ID(N'dbo.ModelRun', N'U') IS NULL
CREATE TABLE dbo.ModelRun (
    ModelRunId       smallint      NOT NULL PRIMARY KEY,
    Algorithme       nvarchar(30)  NOT NULL,
    Calibration      nvarchar(12)  NOT NULL,   -- 'aucune' | 'sigmoide' | 'isotonique'
    ParametresJson   nvarchar(max) NOT NULL,
    Graine           int           NOT NULL,
    Versions         nvarchar(max) NOT NULL,
    EmpreinteDonnees char(64)      NOT NULL,   -- SHA-256 du fichier IBM
    DateExecution    datetime2     NOT NULL,
    Statut           nvarchar(20)  NOT NULL DEFAULT N'provisoire', -- 'provisoire' | 'final'
    CONSTRAINT CK_ModelRun_UneLigne CHECK (ModelRunId = 1)         -- table a une seule ligne (CR3)
);
GO

IF OBJECT_ID(N'dbo.FactPrediction', N'U') IS NULL
CREATE TABLE dbo.FactPrediction (
    EmployeeKey  int          NOT NULL PRIMARY KEY
                 REFERENCES dbo.FactWorkforce(EmployeeKey),
    ModelRunId   smallint     NOT NULL REFERENCES dbo.ModelRun(ModelRunId),
    ScoreOrigine char(5)      NOT NULL CHECK (ScoreOrigine IN ('OOF','FINAL','INSAMPLE')),
    ProbBrute    decimal(10,9) NOT NULL CHECK (ProbBrute    BETWEEN 0 AND 1),
    ProbCalibree decimal(10,9) NOT NULL CHECK (ProbCalibree BETWEEN 0 AND 1)
);
GO

CREATE OR ALTER VIEW dbo.vFactPrediction AS
SELECT p.EmployeeKey, w.PosteKey, w.AncienneteKey, w.NiveauKey,
       w.HeuresSupKey, w.DeplacementKey, w.JeuKey,
       p.ScoreOrigine, p.ProbBrute, p.ProbCalibree
FROM dbo.FactPrediction p
JOIN dbo.FactWorkforce w ON w.EmployeeKey = p.EmployeeKey;
GO

-- ===== Controles anti double comptage (attendu : 1470 ; 1470 et 1 ; 0) =====
SELECT COUNT(*) AS NbWorkforce FROM dbo.FactWorkforce;
SELECT COUNT(*) AS NbPrediction, COUNT(DISTINCT ModelRunId) AS NbModelRun FROM dbo.FactPrediction;
SELECT COUNT(*) AS IncoherencesJeuOrigine
FROM dbo.FactPrediction p
JOIN dbo.FactWorkforce w ON w.EmployeeKey = p.EmployeeKey
JOIN dbo.DimJeu j ON j.JeuKey = w.JeuKey
WHERE (j.Jeu = N'Test' AND p.ScoreOrigine <> 'FINAL') OR (j.Jeu <> N'Test' AND p.ScoreOrigine = 'FINAL');

-- Controle de coherence : SUM(E) et SUM(O) par jeu (comparer au fichier controle_python_N_O_E.csv)
SELECT j.Jeu, COUNT(*) AS N, SUM(CAST(w.AttritionObservee AS int)) AS O,
       SUM(p.ProbBrute) AS E_brut, SUM(p.ProbCalibree) AS E_cal
FROM dbo.FactPrediction p
JOIN dbo.FactWorkforce w ON w.EmployeeKey = p.EmployeeKey
JOIN dbo.DimJeu j ON j.JeuKey = w.JeuKey
GROUP BY j.Jeu;
GO

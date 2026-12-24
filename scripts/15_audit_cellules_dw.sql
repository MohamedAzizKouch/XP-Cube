-- 15 - XP-Cube, étude 2 : scores par politique de recalibration + mesure de variance pour l'audit par cellule
-- Prérequis : 01 à 07 exécutés (FactWorkforce, FactPrediction, vFactPrediction).
-- Charge data\scores_etude2.csv (produit par 17_exporter_scores_etude2.py) : un score hors échantillon par employé
-- et par politique (répétition 0 de la CV 5 plis, LR-lin), chaque score venant d'un modèle qui n'a pas vu l'employé.
-- Exécution : sqlcmd -S localhost -E -i 15_audit_cellules_dw.sql (ou SSMS). Le pli permet l'audit pli par pli (biais de l'audit groupé).
USE XP_Cube_DW;
GO

IF OBJECT_ID(N'dbo.DimPolitique', N'U') IS NULL
CREATE TABLE dbo.DimPolitique (
    PolitiqueKey  tinyint      NOT NULL PRIMARY KEY,
    Politique     nvarchar(20) NOT NULL UNIQUE,   -- 'LR brute' | 'Platt' | 'Isotonique' | 'CMC' | 'MCB' | 'LR-cat' | 'GBM' | 'B1 MDX'
    Description   nvarchar(200) NOT NULL
);
GO
MERGE dbo.DimPolitique AS t
USING (VALUES
 (1, N'LR brute',   N'Régression logistique, ordinaux codés en entiers, sans recalibration'),
 (2, N'Platt',      N'Recalibration sigmoïde globale, apprise sur les scores hors échantillon internes'),
 (3, N'Isotonique', N'Recalibration isotonique globale'),
 (4, N'CMC',        N'Décalage de log-cotes par modalité des dimensions du cube, rétrécissement L2'),
 (5, N'MCB',        N'Multicalibration par boosting sur les cellules du cube et leurs croisements'),
 (6, N'LR-cat',     N'Régression logistique réentraînée avec les attributs du cube en indicatrices'),
 (7, N'GBM',        N'Gradient boosting (HistGradientBoosting), sans recalibration'),
 (8, N'B1 MDX',     N'Référence sans ML : taux de départ du département sur le pli d''entraînement')
) AS s(PolitiqueKey, Politique, Description)
ON t.PolitiqueKey = s.PolitiqueKey
WHEN MATCHED THEN UPDATE SET Politique = s.Politique, Description = s.Description
WHEN NOT MATCHED THEN INSERT VALUES (s.PolitiqueKey, s.Politique, s.Description);
GO

IF OBJECT_ID(N'dbo.FactScoreEtude', N'U') IS NOT NULL AND COL_LENGTH(N'dbo.FactScoreEtude', N'Pli') IS NULL
    DROP TABLE dbo.FactScoreEtude;   -- ancienne version sans pli (table propre à l'étude 2)
IF OBJECT_ID(N'dbo.FactScoreEtude', N'U') IS NULL
CREATE TABLE dbo.FactScoreEtude (
    EmployeeKey   int     NOT NULL REFERENCES dbo.FactWorkforce(EmployeeKey),
    PolitiqueKey  tinyint NOT NULL REFERENCES dbo.DimPolitique(PolitiqueKey),
    Pli           tinyint NOT NULL CHECK (Pli BETWEEN 0 AND 4),   -- pli de test qui a produit le score (OOF)
    Prob          float   NOT NULL CHECK (Prob BETWEEN 0 AND 1),
    CONSTRAINT PK_FactScoreEtude PRIMARY KEY (EmployeeKey, PolitiqueKey)   -- une seule prédiction par clé
);
GO

-- Chargement (adapter le chemin si besoin) : colonnes EmployeeNumber,PolitiqueKey,Pli,Prob
IF OBJECT_ID('tempdb..#s') IS NOT NULL DROP TABLE #s;
CREATE TABLE #s (EmployeeNumber int, PolitiqueKey tinyint, Pli tinyint, Prob float);
BULK INSERT #s FROM 'C:\XP-Cube\data\scores_etude2.csv' WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001');
DELETE FROM dbo.FactScoreEtude;
INSERT dbo.FactScoreEtude (EmployeeKey, PolitiqueKey, Pli, Prob)
SELECT w.EmployeeKey, s.PolitiqueKey, s.Pli, s.Prob
FROM #s s JOIN dbo.FactWorkforce w ON w.EmployeeNumber = s.EmployeeNumber;
GO

-- Vue de faits de l'audit : N, O, E et V = p(1 - p) sont tous ADDITIFS, donc z = (O - E) / racine(V)
-- se calcule exactement à n'importe quel niveau d'agrégation du cube.
CREATE OR ALTER VIEW dbo.vFactAudit AS
SELECT f.EmployeeKey, w.PosteKey, w.AncienneteKey, w.NiveauKey, w.HeuresSupKey, w.DeplacementKey, w.JeuKey,
       f.PolitiqueKey, f.Pli,
       CAST(1 AS int)                 AS Effectif,
       w.AttritionObservee            AS Observe,
       f.Prob                         AS Attendu,
       f.Prob * (1.0 - f.Prob)        AS VarianceAttendue
FROM dbo.FactScoreEtude f
JOIN dbo.FactWorkforce w ON w.EmployeeKey = f.EmployeeKey;
GO

-- Contrôles (attendu : 1470 lignes par politique ; 0 doublon ; O identique pour toutes les politiques)
SELECT PolitiqueKey, COUNT(*) AS N, SUM(Observe) AS O, SUM(Attendu) AS E, SUM(VarianceAttendue) AS V
FROM dbo.vFactAudit GROUP BY PolitiqueKey ORDER BY PolitiqueKey;
SELECT COUNT(*) AS Doublons FROM (SELECT EmployeeKey, PolitiqueKey FROM dbo.FactScoreEtude
  GROUP BY EmployeeKey, PolitiqueKey HAVING COUNT(*) > 1) d;

-- Audit en SQL (référence pour vérifier le MDX) : niveau Niveau hiérarchique
SELECT p.Politique, n.NiveauKey, SUM(a.Effectif) N, SUM(a.Observe) O, SUM(a.Attendu) E,
       (SUM(a.Observe) - SUM(a.Attendu)) / SQRT(SUM(a.VarianceAttendue)) AS z
FROM dbo.vFactAudit a JOIN dbo.DimPolitique p ON p.PolitiqueKey = a.PolitiqueKey
JOIN dbo.DimNiveau n ON n.NiveauKey = a.NiveauKey
GROUP BY p.Politique, n.NiveauKey ORDER BY p.Politique, n.NiveauKey;

-- Audit pli par pli (Sect. « pooled out-of-fold » de l'article) : z par pli, puis moyenne de z² sur les plis
SELECT p.Politique, AVG(t.z * t.z) AS phi_niveau_par_pli
FROM (SELECT a.PolitiqueKey, a.Pli, a.NiveauKey,
             (SUM(a.Observe) - SUM(a.Attendu)) / SQRT(SUM(a.VarianceAttendue)) AS z
      FROM dbo.vFactAudit a GROUP BY a.PolitiqueKey, a.Pli, a.NiveauKey
      HAVING COUNT(*) >= 30 AND SUM(a.Attendu) >= 5) t
JOIN dbo.DimPolitique p ON p.PolitiqueKey = t.PolitiqueKey
GROUP BY p.Politique ORDER BY p.Politique;

-- Captures à réaliser pour le CR4 : les sorties SQL ci-dessous.
USE XP_Cube_DW;
GO
SELECT COUNT(*) AS Employes,
       SUM(Effectif) AS Effectif,
       SUM(AttritionObservee) AS AttritionYes,
       CAST(SUM(AttritionObservee)*1.0/NULLIF(SUM(Effectif),0) AS DECIMAL(8,4)) AS TauxObserve
FROM dbo.FactWorkforce;

SELECT p.Departement,
       SUM(f.Effectif) AS Effectif,
       SUM(f.AttritionObservee) AS AttritionYes,
       CAST(SUM(f.AttritionObservee)*1.0/NULLIF(SUM(f.Effectif),0) AS DECIMAL(8,4)) AS TauxObserve
FROM dbo.FactWorkforce AS f
JOIN dbo.DimPoste AS p ON p.PosteKey = f.PosteKey
GROUP BY p.Departement
ORDER BY p.Departement;

SELECT p.Departement, p.Poste, COUNT(*) AS Effectif,
       SUM(f.AttritionObservee) AS AttritionYes
FROM dbo.FactWorkforce AS f
JOIN dbo.DimPoste AS p ON p.PosteKey = f.PosteKey
GROUP BY p.Departement, p.Poste
ORDER BY p.Departement, p.Poste;

SELECT 'Staging' AS TableName, COUNT(*) AS Nb FROM dbo.StgEmployee
UNION ALL SELECT 'FactWorkforce', COUNT(*) FROM dbo.FactWorkforce
UNION ALL SELECT 'DimPoste', COUNT(*) FROM dbo.DimPoste
UNION ALL SELECT 'DimAnciennete', COUNT(*) FROM dbo.DimAnciennete
UNION ALL SELECT 'DimNiveau', COUNT(*) FROM dbo.DimNiveau
UNION ALL SELECT 'DimHeuresSup', COUNT(*) FROM dbo.DimHeuresSup
UNION ALL SELECT 'DimDeplacement', COUNT(*) FROM dbo.DimDeplacement;
GO

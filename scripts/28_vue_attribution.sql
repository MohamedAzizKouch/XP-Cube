-- 28 - Vue d'attribution pour le cube : meme principe que vFactPrediction (les cles des dimensions sont portees par la vue).
-- Prerequis : script 27. Usage : sqlcmd -S localhost -E -i 28_vue_attribution.sql
USE XP_Cube_DW;
GO
CREATE OR ALTER VIEW dbo.vFactAttribution AS
SELECT a.EmployeeKey, a.FacteurKey, w.PosteKey, w.AncienneteKey, w.NiveauKey,
       w.HeuresSupKey, w.DeplacementKey, w.JeuKey,
       a.PhiLogOdds, a.AbsPhi
FROM dbo.FactAttribution a
JOIN dbo.FactWorkforce w ON w.EmployeeKey = a.EmployeeKey;
GO
-- Controle (attendu : 13230 lignes ; 441 employes ; 30 variables ; tous du jeu Test)
SELECT COUNT(*) AS Lignes, COUNT(DISTINCT v.EmployeeKey) AS Employes, COUNT(DISTINCT v.FacteurKey) AS Variables,
       SUM(CASE WHEN j.Jeu = N'Test' THEN 1 ELSE 0 END) AS LignesTest
FROM dbo.vFactAttribution v JOIN dbo.DimJeu j ON j.JeuKey = v.JeuKey;
GO

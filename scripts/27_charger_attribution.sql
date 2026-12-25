-- 27 - Charge la table d'attribution SHAP (test final) dans l'entrepot : DimFacteurRisque + FactAttribution.
-- Prerequis : data\FactAttribution.csv (protocole_C_shap.py) ; scripts 01 a 07 et 26 deja executes.
-- Usage : sqlcmd -S localhost -E -i 27_charger_attribution.sql   puis ajouter le groupe de mesures dans le cube (voir le guide).
USE XP_Cube_DW;
GO
SET NOCOUNT ON; SET XACT_ABORT ON;
IF OBJECT_ID(N'dbo.FactAttribution', N'U') IS NOT NULL DROP TABLE dbo.FactAttribution;
IF OBJECT_ID(N'dbo.DimFacteurRisque', N'U') IS NOT NULL DROP TABLE dbo.DimFacteurRisque;
CREATE TABLE dbo.DimFacteurRisque (
  FacteurKey tinyint NOT NULL PRIMARY KEY,
  Variable nvarchar(40) NOT NULL UNIQUE,
  Famille nvarchar(40) NOT NULL);
CREATE TABLE dbo.FactAttribution (
  EmployeeKey int NOT NULL REFERENCES dbo.FactWorkforce(EmployeeKey),
  FacteurKey tinyint NOT NULL REFERENCES dbo.DimFacteurRisque(FacteurKey),
  PhiLogOdds float NOT NULL,
  AbsPhi float NOT NULL,
  EchelleSortie nvarchar(60) NOT NULL,
  CONSTRAINT PK_FactAttribution PRIMARY KEY (EmployeeKey, FacteurKey));
CREATE TABLE #attr (EmployeeNumber int, Variable nvarchar(40), PhiLogOdds float, AbsPhi float, Famille nvarchar(40), EchelleSortie nvarchar(60));
BULK INSERT #attr FROM 'C:\XP-Cube\data\FactAttribution.csv' WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001');
UPDATE #attr SET EchelleSortie = REPLACE(EchelleSortie, CHAR(13), '');
IF (SELECT COUNT(*) FROM #attr) <> 13230 THROW 50002, 'FactAttribution.csv incomplet (13230 lignes attendues)', 1;
BEGIN TRANSACTION;
INSERT INTO dbo.DimFacteurRisque (FacteurKey, Variable, Famille)
SELECT ROW_NUMBER() OVER (ORDER BY Famille, Variable), Variable, Famille
FROM (SELECT Variable, MIN(Famille) AS Famille FROM #attr GROUP BY Variable) v;
INSERT INTO dbo.FactAttribution (EmployeeKey, FacteurKey, PhiLogOdds, AbsPhi, EchelleSortie)
SELECT w.EmployeeKey, d.FacteurKey, a.PhiLogOdds, a.AbsPhi, a.EchelleSortie
FROM #attr a JOIN dbo.FactWorkforce w ON w.EmployeeNumber = a.EmployeeNumber JOIN dbo.DimFacteurRisque d ON d.Variable = a.Variable;
COMMIT;
GO
-- Controles (attendu : 13230 ; 441 employes ; 30 variables ; 0 employe hors test ; 0 employe avec un autre nombre de lignes que 30)
SELECT COUNT(*) AS Lignes, COUNT(DISTINCT EmployeeKey) AS Employes, COUNT(DISTINCT FacteurKey) AS Variables FROM dbo.FactAttribution;
SELECT COUNT(DISTINCT a.EmployeeKey) AS HorsTest FROM dbo.FactAttribution a JOIN dbo.FactWorkforce w ON w.EmployeeKey = a.EmployeeKey
JOIN dbo.DimJeu j ON j.JeuKey = w.JeuKey WHERE j.Jeu <> N'Test';
SELECT COUNT(*) AS EmployesNonConformes FROM (SELECT EmployeeKey FROM dbo.FactAttribution GROUP BY EmployeeKey HAVING COUNT(*) <> 30) x;

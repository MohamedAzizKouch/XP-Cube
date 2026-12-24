-- CR4 XP-Cube: initialisation du Data Warehouse (à exécuter dans SSMS).
-- ATTENTION : relancer ce script SUPPRIME les 7 tables de ce mini-entrepôt.
IF DB_ID(N'XP_Cube_DW') IS NULL
    EXEC(N'CREATE DATABASE XP_Cube_DW');
GO
USE XP_Cube_DW;
GO
IF OBJECT_ID(N'dbo.FactWorkforce', N'U') IS NOT NULL DROP TABLE dbo.FactWorkforce;
IF OBJECT_ID(N'dbo.DimPoste', N'U') IS NOT NULL DROP TABLE dbo.DimPoste;
IF OBJECT_ID(N'dbo.DimAnciennete', N'U') IS NOT NULL DROP TABLE dbo.DimAnciennete;
IF OBJECT_ID(N'dbo.DimNiveau', N'U') IS NOT NULL DROP TABLE dbo.DimNiveau;
IF OBJECT_ID(N'dbo.DimHeuresSup', N'U') IS NOT NULL DROP TABLE dbo.DimHeuresSup;
IF OBJECT_ID(N'dbo.DimDeplacement', N'U') IS NOT NULL DROP TABLE dbo.DimDeplacement;
IF OBJECT_ID(N'dbo.StgEmployee', N'U') IS NOT NULL DROP TABLE dbo.StgEmployee;
GO
CREATE TABLE dbo.StgEmployee (
    EmployeeNumber INT NOT NULL PRIMARY KEY,
    Department NVARCHAR(80) NOT NULL,
    JobRole NVARCHAR(120) NOT NULL,
    JobLevel INT NOT NULL,
    YearsAtCompany INT NOT NULL,
    OverTime NVARCHAR(3) NOT NULL,
    BusinessTravel NVARCHAR(40) NOT NULL,
    MonthlyIncome DECIMAL(12,2) NOT NULL,
    Attrition NVARCHAR(3) NOT NULL,
    Age INT NOT NULL
);
GO
CREATE TABLE dbo.DimPoste (
    PosteKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    Departement NVARCHAR(80) NOT NULL,
    Poste NVARCHAR(120) NOT NULL,
    CONSTRAINT UQ_DimPoste UNIQUE (Departement, Poste)
);
CREATE TABLE dbo.DimAnciennete (
    AncienneteKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    Annees INT NOT NULL UNIQUE,
    Tranche NVARCHAR(30) NOT NULL
);
CREATE TABLE dbo.DimNiveau (
    NiveauKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    Niveau INT NOT NULL UNIQUE
);
CREATE TABLE dbo.DimHeuresSup (
    HeuresSupKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    HeuresSup NVARCHAR(3) NOT NULL UNIQUE
);
CREATE TABLE dbo.DimDeplacement (
    DeplacementKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    Deplacement NVARCHAR(40) NOT NULL UNIQUE
);
CREATE TABLE dbo.FactWorkforce (
    EmployeeKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    EmployeeNumber INT NOT NULL UNIQUE,
    PosteKey INT NOT NULL REFERENCES dbo.DimPoste(PosteKey),
    AncienneteKey INT NOT NULL REFERENCES dbo.DimAnciennete(AncienneteKey),
    NiveauKey INT NOT NULL REFERENCES dbo.DimNiveau(NiveauKey),
    HeuresSupKey INT NOT NULL REFERENCES dbo.DimHeuresSup(HeuresSupKey),
    DeplacementKey INT NOT NULL REFERENCES dbo.DimDeplacement(DeplacementKey),
    Effectif INT NOT NULL CONSTRAINT DF_FactWorkforce_Effectif DEFAULT (1),
    AttritionObservee INT NOT NULL,
    RevenuMensuel DECIMAL(12,2) NOT NULL,
    CONSTRAINT CK_FactWorkforce_Effectif CHECK (Effectif=1),
    CONSTRAINT CK_FactWorkforce_Attrition CHECK (AttritionObservee IN (0,1))
);
GO
PRINT 'Schéma CR4 créé dans XP_Cube_DW. Exécuter 02_import_ibm.py ensuite.';

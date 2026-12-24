#!/usr/bin/env python3
"""Genere 06_ajouter_dimjeu.sql a partir d'un fichier de split (EmployeeNumber, Jeu).
Les controles (effectifs, nombre de Yes dans le Test) sont calcules depuis le split et le CSV IBM : rien n'est code en dur.
Usage : python 06_generer_dimjeu.py split_mlops_80_20.csv WA_Fn-UseC_-HR-Employee-Attrition.csv"""
import csv, sys
split = [(int(r["EmployeeNumber"]), r["Jeu"]) for r in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig"))]
yes = {int(r["EmployeeNumber"]) for r in csv.DictReader(open(sys.argv[2], encoding="utf-8-sig")) if r["Attrition"] == "Yes"}
assert len(split) == 1470 and len({n for n, _ in split}) == 1470 and {j for _, j in split} == {"Apprentissage", "Test"}
nA = sum(j == "Apprentissage" for _, j in split); nT = len(split) - nA; yT = sum(n in yes for n, j in split if j == "Test")
L = [f"-- 06 : DimJeu + JeuKey (regle R4 du CR3). Split : {nA} Apprentissage / {nT} Test ({yT} Yes dans le Test).",
"-- A executer dans SSMS apres 03_remplir_dw.sql. Relancable (remplace l'affectation). Si 03 est relance, relancer 06 ensuite.",
"USE XP_Cube_DW;", "GO",
"IF OBJECT_ID(N'dbo.DimJeu',N'U') IS NULL CREATE TABLE dbo.DimJeu (JeuKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY, Jeu NVARCHAR(20) NOT NULL UNIQUE);",
"IF NOT EXISTS (SELECT 1 FROM dbo.DimJeu) INSERT INTO dbo.DimJeu (Jeu) VALUES (N'Apprentissage'),(N'Test');",
"IF COL_LENGTH(N'dbo.FactWorkforce',N'JeuKey') IS NULL ALTER TABLE dbo.FactWorkforce ADD JeuKey INT NULL;", "GO",
"SET NOCOUNT ON; SET XACT_ABORT ON;", "BEGIN TRY", "BEGIN TRANSACTION;",
"CREATE TABLE #Split (EmployeeNumber INT NOT NULL PRIMARY KEY, Jeu NVARCHAR(20) NOT NULL);"]
for i in range(0, 1470, 500):
    L += ["INSERT INTO #Split (EmployeeNumber,Jeu) VALUES", ",".join(f"({n},N'{j}')" for n, j in split[i:i+500]) + ";"]
L += ["UPDATE f SET f.JeuKey = j.JeuKey FROM dbo.FactWorkforce f JOIN #Split s ON s.EmployeeNumber=f.EmployeeNumber JOIN dbo.DimJeu j ON j.Jeu=s.Jeu;",
"IF EXISTS (SELECT 1 FROM dbo.FactWorkforce WHERE JeuKey IS NULL) THROW 50010,'JeuKey manquant pour certains employes.',1;",
"ALTER TABLE dbo.FactWorkforce ALTER COLUMN JeuKey INT NOT NULL;",
"IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name=N'FK_FactWorkforce_DimJeu') ALTER TABLE dbo.FactWorkforce ADD CONSTRAINT FK_FactWorkforce_DimJeu FOREIGN KEY (JeuKey) REFERENCES dbo.DimJeu(JeuKey);",
"DECLARE @a INT,@t INT,@ty INT;",
"SELECT @a=SUM(CASE WHEN j.Jeu=N'Apprentissage' THEN 1 ELSE 0 END),@t=SUM(CASE WHEN j.Jeu=N'Test' THEN 1 ELSE 0 END),@ty=SUM(CASE WHEN j.Jeu=N'Test' THEN f.AttritionObservee ELSE 0 END) FROM dbo.FactWorkforce f JOIN dbo.DimJeu j ON j.JeuKey=f.JeuKey;",
f"IF @a<>{nA} OR @t<>{nT} OR @ty<>{yT} THROW 50011,'Split inattendu (attendu {nA} / {nT} / {yT} Yes dans le Test).',1;",
"COMMIT TRANSACTION;", f"PRINT 'SUCCES : DimJeu ({nA} / {nT}, {yT} Yes dans le Test).';",
"END TRY", "BEGIN CATCH", "IF XACT_STATE()<>0 ROLLBACK TRANSACTION;", "THROW;", "END CATCH;", "GO"]
open("06_ajouter_dimjeu.sql", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("OK", nA, nT, yT)

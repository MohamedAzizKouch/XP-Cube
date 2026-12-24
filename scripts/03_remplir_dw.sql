-- Exécuter dans SSMS après import de StgEmployee (02_import_ibm.py).
USE XP_Cube_DW;
GO
SET NOCOUNT ON;
SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;
    IF (SELECT COUNT(*) FROM dbo.StgEmployee) <> 1470
        THROW 50001, 'Import incomplet dans StgEmployee.', 1;
    IF (SELECT COUNT(*) FROM dbo.StgEmployee WHERE Attrition = N'Yes') <> 237
        THROW 50002, 'Nombre de Yes inattendu.', 1;
    IF EXISTS (SELECT 1 FROM dbo.StgEmployee WHERE Attrition NOT IN (N'Yes', N'No'))
        THROW 50003, 'Modalite Attrition non reconnue.', 1;
    -- Réexécutable : vider les faits avant les dimensions.
    DELETE FROM dbo.FactWorkforce;
    DELETE FROM dbo.DimPoste;
    DELETE FROM dbo.DimAnciennete;
    DELETE FROM dbo.DimNiveau;
    DELETE FROM dbo.DimHeuresSup;
    DELETE FROM dbo.DimDeplacement;

    INSERT INTO dbo.DimPoste (Departement, Poste)
    SELECT DISTINCT Department, JobRole FROM dbo.StgEmployee;

    INSERT INTO dbo.DimAnciennete (Annees, Tranche)
    SELECT DISTINCT YearsAtCompany,
           CASE WHEN YearsAtCompany < 2 THEN N'Moins de 2 ans'
                WHEN YearsAtCompany <= 5 THEN N'2 a 5 ans'
                ELSE N'Plus de 5 ans' END
    FROM dbo.StgEmployee;

    INSERT INTO dbo.DimNiveau (Niveau)
    SELECT DISTINCT JobLevel FROM dbo.StgEmployee;

    INSERT INTO dbo.DimHeuresSup (HeuresSup)
    SELECT DISTINCT OverTime FROM dbo.StgEmployee;

    INSERT INTO dbo.DimDeplacement (Deplacement)
    SELECT DISTINCT BusinessTravel FROM dbo.StgEmployee;

    INSERT INTO dbo.FactWorkforce (
        EmployeeNumber, PosteKey, AncienneteKey, NiveauKey,
        HeuresSupKey, DeplacementKey, Effectif, AttritionObservee, RevenuMensuel
    )
    SELECT s.EmployeeNumber, p.PosteKey, a.AncienneteKey, n.NiveauKey,
           h.HeuresSupKey, d.DeplacementKey, 1,
           CASE WHEN s.Attrition = N'Yes' THEN 1 ELSE 0 END,
           s.MonthlyIncome
    FROM dbo.StgEmployee AS s
    JOIN dbo.DimPoste AS p
      ON p.Departement = s.Department AND p.Poste = s.JobRole
    JOIN dbo.DimAnciennete AS a ON a.Annees = s.YearsAtCompany
    JOIN dbo.DimNiveau AS n ON n.Niveau = s.JobLevel
    JOIN dbo.DimHeuresSup AS h ON h.HeuresSup = s.OverTime
    JOIN dbo.DimDeplacement AS d ON d.Deplacement = s.BusinessTravel;

    IF (SELECT COUNT(*) FROM dbo.FactWorkforce) <> 1470
        THROW 50004, 'Erreur de jointure : FactWorkforce ne contient pas 1470 lignes.', 1;
    IF (SELECT SUM(AttritionObservee) FROM dbo.FactWorkforce) <> 237
        THROW 50005, 'Somme AttritionObservee non conforme.', 1;
    COMMIT TRANSACTION;
    PRINT 'SUCCES : FactWorkforce chargee (1470 employes, 237 Yes).';
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO

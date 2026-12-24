# Tester XP-Cube avec le modele MLOps (provisoire) - ordre a suivre

## A. SQL Server (SSMS, moteur de base de donnees, base XP_Cube_DW)
1. 06_ajouter_dimjeu.sql   (DimJeu + JeuKey ; split MLOps 1176 Apprentissage / 294 Test, 47 Yes dans le Test)
2. 07_tables_prediction.sql (ModelRun, FactPrediction, vFactPrediction ; les controles en fin de script doivent donner 1470 ; 1470 et 1 ; 0)
3. 11_charger_scores_mlops.sql (charge ModelRun + 1470 scores ; annule tout si un controle echoue)
4. Relancer les controles de 07. Comparer la derniere requete (N, O, E par Jeu) a controle_python_N_O_E.csv (ecart attendu < 0,001 sur E).

## B. Visual Studio (projet XP_Cube_SSAS)
1. "XP Cube DW.dsv" : clic droit -> Add/Remove Objects : ajouter dbo.DimJeu et la vue dbo.vFactPrediction. Cle logique de la vue : EmployeeKey.
2. Relations DSV : vFactPrediction.PosteKey, AncienneteKey, NiveauKey, HeuresSupKey, DeplacementKey, JeuKey -> cles des dimensions ; FactWorkforce.JeuKey -> DimJeu.JeuKey.
3. Dimensions -> New Dimension sur DimJeu (cle JeuKey, nom Jeu) ; nommer "Dim Jeu".
4. Cube : Add Cube Dimension "Dim Jeu" ; onglet Dimension Usage : lien Regular avec Fact Workforce.
5. Cube : New Measure Group sur vFactPrediction ; garder ProbBrute et ProbCalibree (Sum), renommer "Departs estimes bruts" et "Departs estimes calibres" ; supprimer le Count automatique.
6. Dimension Usage : relier ce groupe a Dim Poste, Dim Anciennete, Dim Niveau, Dim Heures Sup, Dim Deplacement, Dim Jeu.
7. Dim Jeu : attribut Jeu -> DefaultMember = membre "Test" (menu de selection), pour ne pas melanger apprentissage et test.
8. Calculations : Proportion observee, Proportion estimee, Ecart O-E (annexe A du CR3 avec les noms [Attrition Observee] et [Departs estimes calibres]).
9. Build -> Deploy (localhost\SSASDEV) -> Process Full ; tester avec 09_requetes_mdx_corrigees.mdx.

## Rappel de portee
Modele provisoire : reproduction locale du champion MLOps v7 (LR C=1, sans poids, 80/20 graine 42), non calibre (ProbBrute = ProbCalibree).
Pas le protocole B du CR3. Les scores INSAMPLE (apprentissage) ne servent a aucune validation. Quand le modele passera a 70/30 :
python 06_generer_dimjeu.py split_70_30_cr3.csv <csv IBM>, puis recharger les scores (08) avec le nouveau split.

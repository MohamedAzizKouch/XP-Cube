# 12 - Benchmark SQL (XP_Cube_DW) vs MDX (cube XP Cube DW) : slice, dice, roll-up, drill-down, calcul O-E
# Usage (PowerShell, sur le PC ou tournent SQL Server et SSAS) :
#   powershell -ExecutionPolicy Bypass -File C:\XP-Cube\scripts\12_benchmark_sql_vs_mdx.ps1 -Reps 30
# Protocole : froid = ClearCache XMLA avant la requete ; chaud = repetitions suivantes. Cote SQL : DBCC DROPCLEANBUFFERS
# n'est PAS utilise (droits) -> SQL "froid" non garanti, documente comme limite. Sortie : benchmark_resultats.csv
param([int]$Reps = 30, [string]$Sql = "localhost", [string]$Ssas = "localhost\SSASDEV",
      [string]$Dw = "XP_Cube_DW", [string]$Cube = "XP Cube DW", [string]$Db = "XP_Cube_SSAS")
$ErrorActionPreference = "Stop"
$adomd = Get-ChildItem "C:\Program Files*\*\*\*\*\Microsoft.AnalysisServices.AdomdClient.dll","C:\Windows\Microsoft.NET\assembly\GAC_MSIL\Microsoft.AnalysisServices.AdomdClient\*\*.dll" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $adomd) { $adomd = Get-ChildItem "C:\Program Files*" -Recurse -Filter Microsoft.AnalysisServices.AdomdClient.dll -ErrorAction SilentlyContinue | Select-Object -First 1 }
if (-not $adomd) { throw "AdomdClient introuvable : installer SSMS/ADOMD.NET" }
Add-Type -Path $adomd.FullName
$Q = @(
 @{op="slice"; sql="SELECT COUNT(*) N, SUM(w.AttritionObservee) O, SUM(p.ProbCalibree) E FROM dbo.FactWorkforce w JOIN dbo.FactPrediction p ON p.EmployeeKey=w.EmployeeKey JOIN dbo.DimJeu j ON j.JeuKey=w.JeuKey WHERE j.Jeu=N'Test'";
   mdx="SELECT {[Measures].[Effectif],[Measures].[Attrition Observee],[Measures].[Prob Calibree]} ON 0 FROM [$Cube] WHERE ([Dim Jeu].[Jeu].&[Test])"},
 @{op="rollup_total"; sql="SELECT COUNT(*) N, SUM(w.AttritionObservee) O, SUM(p.ProbCalibree) E FROM dbo.FactWorkforce w JOIN dbo.FactPrediction p ON p.EmployeeKey=w.EmployeeKey";
   mdx="SELECT {[Measures].[Effectif],[Measures].[Attrition Observee],[Measures].[Prob Calibree]} ON 0 FROM [$Cube]"},
 @{op="rollup_departement"; sql="SELECT d.Departement, COUNT(*) N, SUM(w.AttritionObservee) O, SUM(p.ProbCalibree) E FROM dbo.FactWorkforce w JOIN dbo.FactPrediction p ON p.EmployeeKey=w.EmployeeKey JOIN dbo.DimPoste d ON d.PosteKey=w.PosteKey GROUP BY d.Departement";
   mdx="SELECT {[Measures].[Effectif],[Measures].[Attrition Observee],[Measures].[Prob Calibree]} ON 0, NON EMPTY [Dim Poste].[Departement].[Departement].MEMBERS ON 1 FROM [$Cube]"},
 @{op="drilldown_poste"; sql="SELECT d.Departement, d.Poste, COUNT(*) N, SUM(w.AttritionObservee) O, SUM(p.ProbCalibree) E FROM dbo.FactWorkforce w JOIN dbo.FactPrediction p ON p.EmployeeKey=w.EmployeeKey JOIN dbo.DimPoste d ON d.PosteKey=w.PosteKey GROUP BY d.Departement, d.Poste";
   mdx="SELECT {[Measures].[Effectif],[Measures].[Attrition Observee],[Measures].[Prob Calibree]} ON 0, NON EMPTY [Dim Poste].[Poste].[Poste].MEMBERS ON 1 FROM [$Cube]"},
 @{op="dice_dept_jeu"; sql="SELECT d.Departement, j.Jeu, COUNT(*) N, SUM(w.AttritionObservee) O, SUM(p.ProbCalibree) E FROM dbo.FactWorkforce w JOIN dbo.FactPrediction p ON p.EmployeeKey=w.EmployeeKey JOIN dbo.DimPoste d ON d.PosteKey=w.PosteKey JOIN dbo.DimJeu j ON j.JeuKey=w.JeuKey GROUP BY d.Departement, j.Jeu";
   mdx="SELECT {[Measures].[Effectif],[Measures].[Attrition Observee],[Measures].[Prob Calibree]} ON 0, NON EMPTY [Dim Poste].[Departement].[Departement].MEMBERS * [Dim Jeu].[Jeu].[Jeu].MEMBERS ON 1 FROM [$Cube]"}
)
$sc = New-Object Data.SqlClient.SqlConnection "Server=$Sql;Database=$Dw;Integrated Security=SSPI;TrustServerCertificate=True"; $sc.Open()
$ac = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection "Data Source=$Ssas;Catalog=$Db"; $ac.Open()
function ClearCache { $x = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdCommand "<ClearCache xmlns=`"http://schemas.microsoft.com/analysisservices/2003/engine`"><Object><DatabaseID>$Db</DatabaseID></Object></ClearCache>", $ac; $x.CommandType='Text'; try{ $null=$x.ExecuteNonQuery() }catch{ $null=$ac.CreateCommand() } }
$rows = New-Object System.Collections.ArrayList
foreach ($q in $Q) {
  foreach ($engine in "SQL","MDX") {
    for ($i=0; $i -le $Reps; $i++) {
      if ($engine -eq "MDX" -and $i -eq 0) { ClearCache }
      $sw=[Diagnostics.Stopwatch]::StartNew(); $n=0; $sumN=0.0
      try {
        if ($engine -eq "SQL") { $c=$sc.CreateCommand(); $c.CommandText=$q.sql; $r=$c.ExecuteReader(); while($r.Read()){$n++; $sumN += [double]$r["N"]}; $r.Close() }
        else { $c=$ac.CreateCommand(); $c.CommandText=$q.mdx; $cs=$c.ExecuteCellSet(); $n=$cs.Cells.Count; $sumN=-1 }
        $err=""
      } catch { $err=$_.Exception.Message }
      $sw.Stop()
      [void]$rows.Add([pscustomobject]@{op=$q.op; moteur=$engine; rep=$i; phase=$(if($i -eq 0){"froid"}else{"chaud"}); ms=[math]::Round($sw.Elapsed.TotalMilliseconds,3); nb=$n; erreur=$err})
    }
  }
}
$out = Join-Path (Split-Path $PSScriptRoot) "data\benchmark_resultats.csv"
$rows | Export-Csv $out -NoTypeInformation -Encoding UTF8
"Ecrit : $out"
$rows | Where-Object {$_.phase -eq "chaud" -and -not $_.erreur} | Group-Object op,moteur | ForEach-Object {
  $v = $_.Group.ms | Sort-Object; "{0,-28} mediane={1,8:N2} ms  Q1={2,8:N2}  Q3={3,8:N2}" -f $_.Name, $v[[int]($v.Count/2)], $v[[int]($v.Count*0.25)], $v[[int]($v.Count*0.75)] }
$rows | Where-Object erreur | Select-Object op,moteur,erreur -Unique | Format-Table -Auto

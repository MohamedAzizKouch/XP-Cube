# 22 - Étude 2 : ajoute au cube déployé le groupe de mesures d'audit « v Fact Audit » (N, O, E, V), la dimension
# [Dim Politique] et la dimension [Dim Pli]. Prérequis : scripts 15 et 17 exécutés (vue dbo.vFactAudit remplie) et
# projet SSAS déployé. Le script est additif et rejouable : il ne touche ni aux deux groupes de mesures existants
# ni à l'entrepôt (les conversions de type sont faites dans des requêtes nommées de la vue de source de données).
# Usage : powershell -ExecutionPolicy Bypass -File 22_ajouter_audit_cube.ps1 [-Sauvegarde chemin.xmla] [-Export chemin.xmla]
param([string]$Ssas = "localhost\SSASDEV", [string]$Db = "XP_Cube_SSAS", [string]$Sauvegarde = "", [string]$Export = "")
$ErrorActionPreference = "Stop"
$amo = Get-ChildItem "C:\Program Files*\*\*\*\*\Microsoft.AnalysisServices.dll","C:\Program Files*\*\*\*\*\*\Microsoft.AnalysisServices.dll" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $amo) { throw "AMO (Microsoft.AnalysisServices.dll) introuvable : installer SSMS" }
Add-Type -Path (Join-Path $amo.DirectoryName "Microsoft.AnalysisServices.Core.dll")
Add-Type -Path $amo.FullName
$AS = "Microsoft.AnalysisServices"

function Export-Xmla($base, $chemin) {   # définition complète de la base (script XMLA de création)
  $w = [System.Xml.XmlWriter]::Create($chemin, (New-Object System.Xml.XmlWriterSettings -Property @{ Indent = $true }))
  $objs = New-Object "$AS.MajorObject[]" 1; $objs[0] = $base
  (New-Object "$AS.Scripter").ScriptCreate($objs, $w, $true); $w.Close()
  "XMLA écrit : $chemin"
}

$srv = New-Object "$AS.Server"; $srv.Connect("Data Source=$Ssas")
$base = $srv.Databases.FindByName($Db); if (-not $base) { throw "base SSAS $Db introuvable" }
if ($Sauvegarde) { Export-Xmla $base $Sauvegarde }
$cube = $base.Cubes[0]; $dsv = $base.DataSourceViews[0]

# ---- 0. Rejouable : retirer une version précédente de ce que le script ajoute
$mg = $cube.MeasureGroups.Find("v Fact Audit"); if ($mg) { $cube.MeasureGroups.Remove($mg) }
foreach ($id in "Dim Politique", "Dim Pli") {
  $cd = $cube.Dimensions.Find($id); if ($cd) { $cube.Dimensions.Remove($cd) }
}
$cube.Update([Microsoft.AnalysisServices.UpdateOptions]::ExpandFull)
foreach ($id in "Dim Politique", "Dim Pli") { $d = $base.Dimensions.Find($id); if ($d) { $d.Drop() } }

# ---- 1. Vue de source de données : trois requêtes nommées (tinyint et float convertis en int et float)
$Q = [ordered]@{
  "dbo_vFactAudit"  = "SELECT EmployeeKey, PosteKey, AncienneteKey, NiveauKey, HeuresSupKey, DeplacementKey, JeuKey, CAST(PolitiqueKey AS int) AS PolitiqueKey, CAST(Pli AS int) AS Pli, Effectif, CAST(Observe AS int) AS Observe, CAST(Attendu AS float) AS Attendu, CAST(VarianceAttendue AS float) AS VarianceAttendue FROM dbo.vFactAudit"
  "dbo_DimPolitique" = "SELECT CAST(PolitiqueKey AS int) AS PolitiqueKey, Politique, Description FROM dbo.DimPolitique"
  "dbo_DimPli"       = "SELECT DISTINCT CAST(Pli AS int) AS Pli FROM dbo.FactScoreEtude"
}
$cs = ($base.DataSources[0].ConnectionString -replace "Provider=[^;]*;", "")
$cn = New-Object System.Data.SqlClient.SqlConnection $cs; $cn.Open()
foreach ($nom in $Q.Keys) {
  if ($dsv.Schema.Tables.Contains($nom)) {
    foreach ($r in @($dsv.Schema.Relations | Where-Object { $_.ChildTable.TableName -eq $nom })) { $dsv.Schema.Relations.Remove($r) }
    foreach ($k in @($dsv.Schema.Tables[$nom].Constraints | Where-Object { $_ -is [System.Data.ForeignKeyConstraint] })) { $dsv.Schema.Tables[$nom].Constraints.Remove($k) }
    $dsv.Schema.Tables.Remove($nom)
  }
  $da = New-Object System.Data.SqlClient.SqlDataAdapter $Q[$nom], $cn
  $t = ($da.FillSchema($dsv.Schema, [System.Data.SchemaType]::Source, $nom))[0]
  $t.ExtendedProperties["TableType"] = "View"; $t.ExtendedProperties["QueryDefinition"] = $Q[$nom]
  $t.ExtendedProperties["DbTableName"] = $nom; $t.ExtendedProperties["FriendlyName"] = $nom.Substring(4)
}
$cn.Close()
$dsv.Schema.Tables["dbo_DimPolitique"].PrimaryKey = @($dsv.Schema.Tables["dbo_DimPolitique"].Columns["PolitiqueKey"])
$dsv.Schema.Tables["dbo_DimPli"].PrimaryKey = @($dsv.Schema.Tables["dbo_DimPli"].Columns["Pli"])
$fa = $dsv.Schema.Tables["dbo_vFactAudit"]
$fa.PrimaryKey = @($fa.Columns["EmployeeKey"], $fa.Columns["PolitiqueKey"])
$liens = @{ "DimPoste" = "PosteKey"; "DimAnciennete" = "AncienneteKey"; "DimNiveau" = "NiveauKey"; "DimHeuresSup" = "HeuresSupKey"
            "DimDeplacement" = "DeplacementKey"; "DimJeu" = "JeuKey"; "DimPolitique" = "PolitiqueKey"; "DimPli" = "Pli" }
foreach ($d in $liens.Keys) {
  [void]$dsv.Schema.Relations.Add("vFactAudit-$d", $dsv.Schema.Tables["dbo_$d"].Columns[$liens[$d]], $fa.Columns[$liens[$d]], $true)
}
$dsv.Update()

# ---- 2. Dimensions Politique et Pli
function New-Col($table, $col, $type, $taille = 0) {
  $c = New-Object "$AS.DataItem" $table, $col, $type
  if ($taille) { $c.DataSize = $taille }
  $c
}
function New-Dim($id, $table, $cle, $nomCol, $attrNom) {
  $d = $base.Dimensions.Add($id)
  $d.Source = New-Object "$AS.DataSourceViewBinding" $dsv.ID
  $d.StorageMode = [Microsoft.AnalysisServices.DimensionStorageMode]::Molap
  $a = $d.Attributes.Add($attrNom)
  $a.Usage = [Microsoft.AnalysisServices.AttributeUsage]::Key
  $a.OrderBy = [Microsoft.AnalysisServices.OrderBy]::Key
  [void]$a.KeyColumns.Add((New-Col $table $cle ([System.Data.OleDb.OleDbType]::Integer)))
  if ($nomCol) { $a.NameColumn = New-Col $table $nomCol ([System.Data.OleDb.OleDbType]::WChar) 200 }
  else { $a.NameColumn = New-Col $table $cle ([System.Data.OleDb.OleDbType]::WChar) 12 }
  $d.Update(); $d.Process([Microsoft.AnalysisServices.ProcessType]::ProcessFull); $d
}
$dPol = New-Dim "Dim Politique" "dbo_DimPolitique" "PolitiqueKey" "Politique" "Politique"
$dPli = New-Dim "Dim Pli" "dbo_DimPli" "Pli" $null "Pli"
[void]$cube.Dimensions.Add($dPol.ID); [void]$cube.Dimensions.Add($dPli.ID)

# ---- 3. Groupe de mesures : quatre sommes, donc quatre mesures additives exactes à tout niveau
$mg = $cube.MeasureGroups.Add("v Fact Audit")
$mg.StorageMode = [Microsoft.AnalysisServices.StorageMode]::Molap
$mesures = @( @("Effectif Audit", "Effectif", "Integer", "#,0"), @("Observe", "Observe", "Integer", "#,0"),
              @("Attendu", "Attendu", "Double", "0.0000"), @("Variance Attendue", "VarianceAttendue", "Double", "0.0000") )
foreach ($m in $mesures) {
  $x = $mg.Measures.Add($m[0]); $x.AggregateFunction = [Microsoft.AnalysisServices.AggregationFunction]::Sum
  $x.Source = New-Col "dbo_vFactAudit" $m[1] ([System.Data.OleDb.OleDbType]$m[2]); $x.FormatString = $m[3]
}
# dimensions partagées : même liaison que le groupe prédictif, la clé de granularité venant de vFactAudit
$modele = $cube.MeasureGroups.Find("v Fact Prediction")
foreach ($md in $modele.Dimensions) {
  $n = $md.Clone()
  foreach ($a in $n.Attributes) {
    if ($a.Type -eq [Microsoft.AnalysisServices.MeasureGroupAttributeType]::Granularity) {
      $a.KeyColumns[0].Source = New-Object "$AS.ColumnBinding" "dbo_vFactAudit", $a.KeyColumns[0].Source.ColumnID
    }
  }
  [void]$mg.Dimensions.Add($n)
}
foreach ($p in @(@("Dim Politique", "Politique", "PolitiqueKey"), @("Dim Pli", "Pli", "Pli"))) {
  $n = New-Object "$AS.RegularMeasureGroupDimension" $p[0]
  $a = $n.Attributes.Add($p[1]); $a.Type = [Microsoft.AnalysisServices.MeasureGroupAttributeType]::Granularity
  [void]$a.KeyColumns.Add((New-Col "dbo_vFactAudit" $p[2] ([System.Data.OleDb.OleDbType]::Integer)))
  [void]$mg.Dimensions.Add($n)
}
$part = $mg.Partitions.Add("v Fact Audit")
$part.Source = New-Object "$AS.DsvTableBinding" $dsv.ID, "dbo_vFactAudit"
$part.StorageMode = [Microsoft.AnalysisServices.StorageMode]::Molap
# Les deux groupes existants ne portent ni la politique ni le pli : ils ignorent ces dimensions (IgnoreUnrelatedDimensions par défaut).
$cube.Update([Microsoft.AnalysisServices.UpdateOptions]::ExpandFull)
$cube.Process([Microsoft.AnalysisServices.ProcessType]::ProcessFull)   # la modification de structure invalide les trois groupes
$cube.Refresh($true)
"cube : $($cube.Name), état $($cube.State)"
foreach ($g in $cube.MeasureGroups) { "  groupe $($g.Name) [$($g.State)] : " + (($g.Measures | ForEach-Object { $_.Name }) -join ", ") }
if ($Export) { $base.Refresh($true); Export-Xmla $base $Export }
$srv.Disconnect()

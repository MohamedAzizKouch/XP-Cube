# 23 - Étude 2 : exporte l'audit calculé PAR LE CUBE (MDX sur le groupe « v Fact Audit » du script 22) pour le comparer
# aux valeurs de Python (script 24). Une ligne par niveau, cellule, politique et pli : N, O, E, V.
# Usage : powershell -ExecutionPolicy Bypass -File 23_exporter_audit_mdx.ps1 [-Sortie C:\XP-Cube\data\audit_mdx.csv]
param([string]$Ssas = "localhost\SSASDEV", [string]$Db = "XP_Cube_SSAS", [string]$Sortie = "C:\XP-Cube\data\audit_mdx.csv")
$ErrorActionPreference = "Stop"
$adomd = Get-ChildItem "C:\Program Files*\*\*\*\*\Microsoft.AnalysisServices.AdomdClient.dll","C:\Program Files*\*\*\*\*\*\Microsoft.AnalysisServices.AdomdClient.dll" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $adomd) { throw "ADOMD.NET introuvable : installer SSMS" }
Add-Type -Path $adomd.FullName
$cn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection "Data Source=$Ssas;Catalog=$Db"; $cn.Open()
# niveau de l'audit -> ensemble MDX des cellules (membres d'un attribut ou croisement de deux attributs)
$niveaux = [ordered]@{
  "Total"                  = "{ [Dim Niveau].[Niveau].[All] }"
  "Niveau"                 = "[Dim Niveau].[Niveau].[Niveau].MEMBERS"
  "Departement"            = "[Dim Poste].[Departement].[Departement].MEMBERS"
  "HeuresSup"              = "[Dim Heures Sup].[Heures Sup].[Heures Sup].MEMBERS"
  "Deplacement"            = "[Dim Deplacement].[Deplacement].[Deplacement].MEMBERS"
  "DepartementxHeuresSup"  = "[Dim Poste].[Departement].[Departement].MEMBERS * [Dim Heures Sup].[Heures Sup].[Heures Sup].MEMBERS"
  "NiveauxHeuresSup"       = "[Dim Niveau].[Niveau].[Niveau].MEMBERS * [Dim Heures Sup].[Heures Sup].[Heures Sup].MEMBERS"
}
$inv = [System.Globalization.CultureInfo]::InvariantCulture
$lignes = New-Object System.Collections.Generic.List[string]; $lignes.Add("niveau,cellule,politique,pli,N,O,E,V")
foreach ($nv in $niveaux.Keys) {
  $mdx = "SELECT { [Measures].[Effectif Audit], [Measures].[Observe], [Measures].[Attendu], [Measures].[Variance Attendue] } ON 0, " +
         "NON EMPTY ( $($niveaux[$nv]) ) * [Dim Politique].[Politique].[Politique].MEMBERS * [Dim Pli].[Pli].[Pli].MEMBERS ON 1 FROM [XP Cube DW]"
  $cs = (New-Object Microsoft.AnalysisServices.AdomdClient.AdomdCommand $mdx, $cn).ExecuteCellSet()
  $nc = $cs.Axes[0].Positions.Count; $i = 0
  foreach ($pos in $cs.Axes[1].Positions) {
    $m = @($pos.Members | ForEach-Object { $_.Caption }); $k = $m.Count
    $cell = if ($nv -eq "Total") { "Total" } else { ($m[0..($k - 3)] -join "|") }
    $v = 0..3 | ForEach-Object { [double]$cs.Cells[$i * $nc + $_].Value }
    $lignes.Add(('{0},{1},{2},{3},{4},{5},{6},{7}' -f $nv, $cell, $m[$k - 2], $m[$k - 1], $v[0].ToString("R", $inv), $v[1].ToString("R", $inv), $v[2].ToString("R", $inv), $v[3].ToString("R", $inv)))
    $i++
  }
}
$cn.Close()
[System.IO.File]::WriteAllLines($Sortie, $lignes, (New-Object System.Text.UTF8Encoding $false))
"$Sortie : $($lignes.Count - 1) lignes"

# 20 - Étude d'échelle : clone la base SSAS XP_Cube_SSAS en XP_Cube_SSAS_xK, branchée sur XP_Cube_DW_xK (script 19).
# Usage : powershell -ExecutionPolicy Bypass -File 20_cloner_cube_echelle.ps1 -K 10
# La base d'origine n'est pas modifiée ; le clone (même structure, mêmes mesures) est recréé s'il existe.
param([int]$K = 10, [string]$Ssas = "localhost\SSASDEV", [string]$Src = "XP_Cube_SSAS")
$ErrorActionPreference = "Stop"
$amo = Get-ChildItem "C:\Program Files*\*\*\*\*\Microsoft.AnalysisServices.dll","C:\Program Files*\*\*\*\*\*\Microsoft.AnalysisServices.dll" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $amo) { throw "AMO (Microsoft.AnalysisServices.dll) introuvable : installer SSMS" }
Add-Type -Path (Join-Path $amo.DirectoryName "Microsoft.AnalysisServices.Core.dll")
Add-Type -Path $amo.FullName
$srv = New-Object Microsoft.AnalysisServices.Server; $srv.Connect("Data Source=$Ssas")
$name = "${Src}_x$K"
$old = $srv.Databases.FindByName($name); if ($old) { $old.Drop() }
$db = $srv.Databases.FindByName($Src).Clone()
$db.ID = $name; $db.Name = $name
foreach ($ds in $db.DataSources) {
  $ds.ConnectionString = $ds.ConnectionString -replace "Initial Catalog=XP_Cube_DW(_x\d+)?", "Initial Catalog=XP_Cube_DW_x$K"
  "source : " + ($ds.ConnectionString -replace "Password=[^;]*", "Password=***")
}
$srv.Databases.Add($db)
$db.Update([Microsoft.AnalysisServices.UpdateOptions]::ExpandFull)
"clone créé : $name (cubes : $(($db.Cubes | ForEach-Object { $_.ID }) -join ', '))"
$srv.Disconnect()

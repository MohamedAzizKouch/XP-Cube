# 16 - Temps de traitement du cube : Full contre Incremental, avec et sans la mesure prédictive
# Usage (PowerShell en ADMINISTRATEUR, services MSSQLSERVER et MSOLAP$SSASDEV démarrés) :
#   powershell -ExecutionPolicy Bypass -File C:\XP-Cube\scripts\16_benchmark_traitement_cube.ps1 -Reps 10
# Scénarios (chacun répété -Reps fois après un traitement d'échauffement non compté) :
#   FULL_DB          ProcessFull de la base entière (dimensions + 2 groupes de mesures)
#   FULL_SANS_PRED   ProcessFull du groupe de mesures descriptif seul (cube « sans ML »)
#   FULL_PRED        ProcessFull du groupe de mesures prédictif seul (coût marginal de la mesure ML)
#   INCR_PRED        Rafraîchissement incrémental : ProcessData puis ProcessIndexes de la partition prédictive,
#                    cas d'un nouveau lot de scores sans toucher aux dimensions ni aux faits descriptifs
#   UPDATE_DIMS      ProcessUpdate de toutes les dimensions (changement de référentiel RH)
# Sortie : data\benchmark_traitement.csv (une ligne par exécution) et résumé médiane [Q1-Q3] à l'écran.
param([int]$Reps = 10, [string]$Ssas = "localhost\SSASDEV", [string]$Db = "XP_Cube_SSAS", [string]$Cube = "XP Cube DW", [string]$Out = "")
$ErrorActionPreference = "Stop"
$adomd = Get-ChildItem "C:\Program Files*\*\*\*\*\Microsoft.AnalysisServices.AdomdClient.dll","C:\Windows\Microsoft.NET\assembly\GAC_MSIL\Microsoft.AnalysisServices.AdomdClient\*\*.dll" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $adomd) { $adomd = Get-ChildItem "C:\Program Files*" -Recurse -Filter Microsoft.AnalysisServices.AdomdClient.dll -ErrorAction SilentlyContinue | Select-Object -First 1 }
if (-not $adomd) { throw "AdomdClient introuvable : installer SSMS/ADOMD.NET" }
Add-Type -Path $adomd.FullName
$ac = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection "Data Source=$Ssas"; $ac.Open()

$ns = 'xmlns="http://schemas.microsoft.com/analysisservices/2003/engine"'
function Obj([string]$mg) { if ($mg) { "<Object><DatabaseID>$Db</DatabaseID><CubeID>$Cube</CubeID><MeasureGroupID>$mg</MeasureGroupID></Object>" } else { "<Object><DatabaseID>$Db</DatabaseID></Object>" } }
function Part([string]$mg) { "<Object><DatabaseID>$Db</DatabaseID><CubeID>$Cube</CubeID><MeasureGroupID>$mg</MeasureGroupID><PartitionID>$mg</PartitionID></Object>" }
function Proc([string]$obj, [string]$type) { "<Process>$obj<Type>$type</Type></Process>" }
function Batch([string[]]$p) { "<Batch $ns><Parallel>" + ($p -join "") + "</Parallel></Batch>" }
$dims = "Dim Poste","Dim Anciennete","Dim Niveau","Dim Heures Sup","Dim Deplacement","Dim Jeu"
$S = [ordered]@{
  FULL_DB        = Batch @(Proc (Obj "") "ProcessFull")
  FULL_SANS_PRED = Batch @(Proc (Obj "Fact Workforce") "ProcessFull")
  FULL_PRED      = Batch @(Proc (Obj "v Fact Prediction") "ProcessFull")
  INCR_PRED      = "<Batch $ns>" + (Proc (Part "v Fact Prediction") "ProcessData") + (Proc (Part "v Fact Prediction") "ProcessIndexes") + "</Batch>"
  UPDATE_DIMS    = Batch @($dims | ForEach-Object { Proc "<Object><DatabaseID>$Db</DatabaseID><DimensionID>$_</DimensionID></Object>" "ProcessUpdate" })
}
function Run([string]$xmla) {
  $c = $ac.CreateCommand(); $c.CommandText = $xmla
  $sw = [Diagnostics.Stopwatch]::StartNew(); $r = $c.ExecuteXmlReader(); [void]$r.MoveToContent(); $xml = $r.ReadOuterXml(); $r.Close(); $sw.Stop()
  # les erreurs XMLA arrivent en attributs (<Error ... Description="...">) : on contrôle tout le XML de la réponse
  if ($xml -match "<Error\b") { throw ("XMLA : " + ([regex]::Matches($xml, 'Description="([^"]*)"') | Select-Object -First 3 | ForEach-Object { $_.Groups[1].Value }) -join " | ") }
  return $sw.Elapsed.TotalMilliseconds
}
$null = Run $S.FULL_DB   # échauffement (cube dans un état traité connu)
$rows = New-Object System.Collections.ArrayList
for ($i = 1; $i -le $Reps; $i++) {
  foreach ($k in $S.Keys) {   # ordre entrelacé : limite l'effet d'une dérive de la machine sur un seul scénario
    $ms = Run $S[$k]
    [void]$rows.Add([pscustomobject]@{scenario = $k; rep = $i; ms = [math]::Round($ms, 1)})
    if ($k -ne "FULL_DB") { $null = Run $S.FULL_DB }   # remettre le cube dans le même état avant le scénario suivant
  }
}
$out = if ($Out) { $Out } else { Join-Path (Split-Path $PSScriptRoot) "data\benchmark_traitement.csv" }
$rows | Export-Csv $out -NoTypeInformation -Encoding UTF8
"Ecrit : $out  (machine : $env:COMPUTERNAME, $((Get-CimInstance Win32_Processor).Name), RAM $([math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB)) Go)"
$rows | Group-Object scenario | ForEach-Object {
  $v = $_.Group.ms | Sort-Object; "{0,-15} mediane={1,9:N1} ms  Q1={2,9:N1}  Q3={3,9:N1}  n={4}" -f $_.Name, $v[[int][math]::Floor($v.Count/2)], $v[[int][math]::Floor($v.Count*0.25)], $v[[int][math]::Floor($v.Count*0.75)], $v.Count }

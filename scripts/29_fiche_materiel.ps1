# 29 - Fiche materielle et logicielle pour l'article (a lancer sur la machine qui fait tourner SQL Server et SSAS)
# Usage : powershell -ExecutionPolicy Bypass -File 29_fiche_materiel.ps1
# Sortie : data\fiche_materiel.json (a copier dans l'article, section Performance SSAS)
$cpu  = Get-CimInstance Win32_Processor | Select-Object -First 1
$mem  = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory
$os   = Get-CimInstance Win32_OperatingSystem
$disk = Get-PhysicalDisk | Select-Object -First 1 FriendlyName, MediaType, @{n='TailleGo';e={[math]::Round($_.Size/1GB)}}
$fiche = [ordered]@{
  processeur       = $cpu.Name
  coeurs_physiques = $cpu.NumberOfCores
  coeurs_logiques  = $cpu.NumberOfLogicalProcessors
  memoire_Go       = [math]::Round($mem/1GB, 1)
  disque           = $disk
  systeme          = "$($os.Caption) $($os.Version)"
  sql_server       = (Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Microsoft SQL Server\Instance Names\SQL" -ErrorAction SilentlyContinue | Out-String).Trim()
  date             = (Get-Date).ToString("s")
}
$fiche | ConvertTo-Json -Depth 4 | Out-File -Encoding utf8 "data\fiche_materiel.json"
$fiche | ConvertTo-Json -Depth 4
# Version de SSAS : dans SSMS, clic droit sur l'instance SSAS > Proprietes > General > Version ; la noter dans l'article.
# Autres programmes ouverts : les fermer pendant la mesure, puis relancer
#   16_benchmark_traitement_cube.ps1 -Reps 10  (sur le volume x1000, au moins 10 repetitions)

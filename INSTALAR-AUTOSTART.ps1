$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$appExe = Join-Path $root 'dist\CrealityDualMonitor.exe'
$updaterExe = Join-Path $root 'dist\CrealityDualMonitorUpdater.exe'
if (!(Test-Path $appExe) -or !(Test-Path $updaterExe)) { throw 'Executaveis nao encontrados em dist.' }
$installDir = Join-Path $env:LOCALAPPDATA 'Programs\CrealityDualMonitor'
New-Item -ItemType Directory -Force -Path $installDir | Out-Null
Get-Process -Name 'CrealityDualMonitor' -ErrorAction SilentlyContinue | Stop-Process -Force
Copy-Item -Force $appExe (Join-Path $installDir 'CrealityDualMonitor.exe')
Copy-Item -Force $updaterExe (Join-Path $installDir 'CrealityDualMonitorUpdater.exe')
$startup = [Environment]::GetFolderPath('Startup')
$wsh = New-Object -ComObject WScript.Shell
$shortcut = $wsh.CreateShortcut((Join-Path $startup 'Creality Dual Monitor.lnk'))
$shortcut.TargetPath = Join-Path $installDir 'CrealityDualMonitor.exe'
$shortcut.WorkingDirectory = $installDir
$shortcut.Description = 'Monitoramento local das impressoras Creality'
$shortcut.Save()
$programs = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'
$menuShortcut = $wsh.CreateShortcut((Join-Path $programs 'Creality Dual Monitor.lnk'))
$menuShortcut.TargetPath = Join-Path $installDir 'CrealityDualMonitor.exe'
$menuShortcut.WorkingDirectory = $installDir
$menuShortcut.Description = 'Abrir o painel Creality Dual Monitor'
$menuShortcut.Save()
Write-Host "Instalado em: $installDir"

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$appExe = Join-Path $root 'CrealityDualMonitor.exe'
$updaterExe = Join-Path $root 'CrealityDualMonitorUpdater.exe'
if (!(Test-Path $appExe) -or !(Test-Path $updaterExe)) { throw 'O pacote de instalacao esta incompleto.' }
$installDir = Join-Path $env:LOCALAPPDATA 'Programs\CrealityDualMonitor'
New-Item -ItemType Directory -Force -Path $installDir | Out-Null
Get-Process -Name 'CrealityDualMonitor' -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 700
Copy-Item -Force $appExe (Join-Path $installDir 'CrealityDualMonitor.exe')
Copy-Item -Force $updaterExe (Join-Path $installDir 'CrealityDualMonitorUpdater.exe')
$wsh = New-Object -ComObject WScript.Shell
$startup = [Environment]::GetFolderPath('Startup')
$programs = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'
foreach ($shortcutPath in @((Join-Path $startup 'Creality Dual Monitor.lnk'),(Join-Path $programs 'Creality Dual Monitor.lnk'))) {
    $shortcut = $wsh.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = Join-Path $installDir 'CrealityDualMonitor.exe'
    $shortcut.WorkingDirectory = $installDir
    $shortcut.Description = 'Monitoramento local das impressoras Creality'
    $shortcut.Save()
}
Start-Process -FilePath (Join-Path $installDir 'CrealityDualMonitor.exe') -WorkingDirectory $installDir
Write-Host 'Instalacao v6 concluida.'

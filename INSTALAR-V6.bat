@echo off
setlocal
cd /d "%~dp0"
echo Instalando Creality Dual Monitor v6...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install-release.ps1"
if errorlevel 1 (
  echo Falha na instalacao. Consulte a mensagem do PowerShell.
  pause
  exit /b 1
)
echo Instalacao concluida.
pause

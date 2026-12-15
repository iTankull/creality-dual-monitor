@echo off
setlocal
cd /d "%~dp0"
echo =============================================
echo  Creality Dual Monitor - build Windows
echo =============================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python nao encontrado. Instale Python 3 para Windows e tente novamente.
  pause
  exit /b 1
)
py -m pip install --upgrade pip
if errorlevel 1 goto erro
py -m pip install -r requirements-build.txt
if errorlevel 1 goto erro
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
py -m PyInstaller --noconfirm --clean --windowed --onefile --name CrealityDualMonitor --add-data "index.html;." app.py
if errorlevel 1 goto erro
py -m PyInstaller --noconfirm --clean --windowed --onefile --name CrealityDualMonitorUpdater updater.py
if errorlevel 1 goto erro
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0INSTALAR-AUTOSTART.ps1"
if errorlevel 1 goto erro
echo.
echo Instalacao concluida. O atualizador esta no painel e na bandeja do Windows.
pause
exit /b 0
:erro
echo.
echo Ocorreu um erro durante a compilacao/instalacao.
pause
exit /b 1

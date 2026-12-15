import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, urllib.request, zipfile
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

REPO = "iTankull/creality-dual-monitor"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
APP_NAME = "CrealityDualMonitor.exe"
UPDATER_NAME = "CrealityDualMonitorUpdater.exe"

def http_json(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "CrealityDualMonitor-Updater"})
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def download(url, destination):
    req = urllib.request.Request(url, headers={"User-Agent": "CrealityDualMonitor-Updater"})
    with urllib.request.urlopen(req, timeout=90) as response, open(destination, "wb") as output:
        shutil.copyfileobj(response, output)

def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def version_tuple(value):
    try:
        return tuple(int(part) for part in value.lstrip("v").split("."))
    except ValueError:
        raise RuntimeError(f"Formato de versão inválido: {value}")

def ps_quote(value):
    return "'" + str(value).replace("'", "''") + "'"

def schedule_install(stage_app, stage_updater, install_dir, updater_pid):
    app = install_dir / APP_NAME
    updater = install_dir / UPDATER_NAME
    script = Path(tempfile.gettempdir()) / "CrealityDualMonitor-apply-update.ps1"
    content = f"""
$ErrorActionPreference = 'Stop'
$UpdaterPid = {int(updater_pid)}
$InstallDir = {ps_quote(install_dir)}
$App = {ps_quote(app)}
$Updater = {ps_quote(updater)}
$NewApp = {ps_quote(stage_app)}
$NewUpdater = {ps_quote(stage_updater)}
$AppBackup = "$App.previous"
$UpdaterBackup = "$Updater.previous"
try {{
    while (Get-Process -Id $UpdaterPid -ErrorAction SilentlyContinue) {{ Start-Sleep -Milliseconds 500 }}
    Get-Process -Name 'CrealityDualMonitor' -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Milliseconds 700
    if (Test-Path $AppBackup) {{ Remove-Item -Force $AppBackup }}
    if (Test-Path $UpdaterBackup) {{ Remove-Item -Force $UpdaterBackup }}
    if (Test-Path $App) {{ Copy-Item -Force $App $AppBackup }}
    if (Test-Path $Updater) {{ Copy-Item -Force $Updater $UpdaterBackup }}
    $Installed = $false
    $Deadline = (Get-Date).AddSeconds(45)
    while ((Get-Date) -lt $Deadline -and -not $Installed) {{
        try {{
            Copy-Item -Force $NewApp $App
            Copy-Item -Force $NewUpdater $Updater
            $Installed = $true
        }} catch {{
            Start-Sleep -Seconds 1
        }}
    }}
    if (-not $Installed) {{ throw 'O Windows manteve um executavel bloqueado. Tente novamente.' }}
    Start-Process -FilePath $App -WorkingDirectory $InstallDir
    Remove-Item -Force $AppBackup,$UpdaterBackup -ErrorAction SilentlyContinue
}} catch {{
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show("A atualização falhou: $($_.Exception.Message)", "Creality Dual Monitor")
    if (Test-Path $AppBackup) {{ Copy-Item -Force $AppBackup $App }}
    if (Test-Path $UpdaterBackup) {{ Copy-Item -Force $UpdaterBackup $Updater }}
    if (Test-Path $App) {{ Start-Process -FilePath $App -WorkingDirectory $InstallDir }}
}}
"""
    script.write_text(content, encoding="utf-8-sig")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)], creationflags=flags, close_fds=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--current-version", default="0.0.0")
    args = parser.parse_args()
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        release = http_json(API)
        latest = release.get("tag_name", "").lstrip("v")
        if not latest:
            raise RuntimeError("A versão mais recente não foi informada pelo GitHub.")
        if version_tuple(latest) <= version_tuple(args.current_version):
            messagebox.showinfo("Creality Dual Monitor", f"Você já está usando a versão mais recente ({args.current_version}).", parent=root)
            return
        assets = release.get("assets", [])
        package = next((asset for asset in assets if asset.get("name") == "CrealityDualMonitor-Windows.zip"), None)
        sums = next((asset for asset in assets if asset.get("name") == "SHA256SUMS.txt"), None)
        if not package or not sums:
            raise RuntimeError("A publicação não contém o pacote Windows e o arquivo de checksums.")
        if not messagebox.askyesno("Atualização disponível", f"Versão instalada: {args.current_version}\nNova versão: {latest}\n\nDeseja baixar e instalar agora?", parent=root):
            return
        install_dir = Path(sys.executable).resolve().parent
        work = Path(tempfile.mkdtemp(prefix="CrealityDualMonitor-update-"))
        archive = work / "package.zip"
        sums_file = work / "SHA256SUMS.txt"
        download(package["browser_download_url"], archive)
        download(sums["browser_download_url"], sums_file)
        expected = None
        for line in sums_file.read_text(encoding="utf-8").splitlines():
            if line.strip().endswith("CrealityDualMonitor-Windows.zip"):
                expected = line.split()[0]
                break
        if not expected or sha256(archive).lower() != expected.lower():
            raise RuntimeError("Falha na verificação SHA-256. A instalação foi cancelada.")
        extracted = work / "extracted"
        extracted.mkdir()
        with zipfile.ZipFile(archive) as package_zip:
            for member in package_zip.infolist():
                target = (extracted / member.filename).resolve()
                if extracted.resolve() not in target.parents and target != extracted.resolve():
                    raise RuntimeError("O pacote contém um caminho inválido.")
            package_zip.extractall(extracted)
        new_app = extracted / APP_NAME
        new_updater = extracted / UPDATER_NAME
        if not new_app.is_file() or not new_updater.is_file():
            raise RuntimeError("O pacote baixado está incompleto.")
        stage_app = work / (APP_NAME + ".new")
        stage_updater = work / (UPDATER_NAME + ".new")
        shutil.copy2(new_app, stage_app)
        shutil.copy2(new_updater, stage_updater)
        messagebox.showinfo("Preparando atualização", "O aplicativo será reiniciado para aplicar a atualização. Suas configurações serão preservadas.", parent=root)
        schedule_install(stage_app, stage_updater, install_dir, os.getpid())
    except Exception as exc:
        messagebox.showerror("Erro ao atualizar", str(exc), parent=root)
    finally:
        root.destroy()

if __name__ == "__main__":
    main()

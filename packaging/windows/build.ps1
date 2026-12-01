# Build Studio UML for Windows (portable zip + installer) on a Windows machine.
#   powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
# Needs Python 3.9+ on PATH; Inno Setup 6 (https://jrsoftware.org/isinfo.php) for the installer.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\..")
$version = (python -c "import studio_uml; print(studio_uml.__version__)").Trim()

python -m pip install --upgrade pip
python -m pip install "PyQt5>=5.15" "pyinstaller>=6"
python -m PyInstaller --noconfirm --clean packaging\pyinstaller\studio-uml.spec

# self-test the frozen app (renders every example offscreen)
# (GUI-subsystem exe: PowerShell does not wait for it, so use Start-Process -Wait)
$env:QT_QPA_PLATFORM = "offscreen"
$p = Start-Process -FilePath "dist\StudioUML\StudioUML.exe" -ArgumentList "--selftest", "build\selftest" -Wait -PassThru -NoNewWindow
if ($p.ExitCode -ne 0) { throw "selftest failed (exit code $($p.ExitCode))" }
$pngs = (Get-ChildItem build\selftest -Filter *.png).Count
if ($pngs -lt 8) { throw "selftest produced only $pngs PNG files" }
Write-Host "Selftest OK ($pngs diagrams rendered)"
Remove-Item Env:\QT_QPA_PLATFORM

$zip = "dist\StudioUML-$version-windows-x64-portable.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path dist\StudioUML -DestinationPath $zip
Write-Host "Portable: $zip"

$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (Test-Path $iscc) {
    & $iscc "/DAppVersion=$version" packaging\windows\studio-uml.iss
    Write-Host "Installer: dist\StudioUML-$version-windows-x64-setup.exe"
} else {
    Write-Warning "Inno Setup 6 not found: installer skipped (portable zip is ready)."
}

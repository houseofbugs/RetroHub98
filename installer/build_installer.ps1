$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "=== 1. Verifying vendor binaries ===" -ForegroundColor Cyan
if (-not (Test-Path "$Root\vendor\open_oscar_server\open_oscar_server.exe")) {
    throw "Missing vendor\open_oscar_server\open_oscar_server.exe"
}
if (-not (Test-Path "$Root\vendor\browservice\browservice.exe")) {
    throw "Missing vendor\browservice\browservice.exe"
}

Write-Host "=== 2. Building RetroHub98.exe with PyInstaller ===" -ForegroundColor Cyan
Remove-Item -Recurse -Force "$Root\build\retrohub98", "$Root\dist\RetroHub98" -ErrorAction SilentlyContinue
pyinstaller --noconfirm --clean "$Root\installer\retrohub98.spec"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

Write-Host "=== 3. Compiling Windows Installer with Inno Setup 6 ===" -ForegroundColor Cyan
$isccCandidates = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe"
)
$iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 (ISCC.exe) not found." }

& $iscc "$Root\installer\retrohub98.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup build failed." }

$outExe = Get-ChildItem "$Root\dist\installer\RetroHub98-Setup-*.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Write-Host ""
Write-Host "BUILD SUCCEEDED!" -ForegroundColor Green
Write-Host "  App EXE   : $Root\dist\RetroHub98\RetroHub98.exe"
Write-Host "  Installer : $($outExe.FullName) ($([math]::Round($outExe.Length / 1MB, 2)) MB)"

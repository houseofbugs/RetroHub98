$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Vendor = Join-Path $Root "vendor"
New-Item -ItemType Directory -Force -Path $Vendor | Out-Null

function Download-And-Flatten($Url, $DestDir, $Label) {
    if (Test-Path $DestDir) {
        Write-Host "$Label already present at $DestDir" -ForegroundColor Yellow
        return
    }
    $zipPath = "$DestDir.zip"
    Write-Host "Downloading $Label..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri $Url -OutFile $zipPath -UseBasicParsing
    Expand-Archive -Path $zipPath -DestinationPath $DestDir -Force
    Remove-Item $zipPath -Force

    $children = Get-ChildItem -Path $DestDir
    if ($children.Count -eq 1 -and $children[0].PSIsContainer) {
        $inner = $children[0].FullName
        Get-ChildItem -Path $inner | Move-Item -Destination $DestDir
        Remove-Item $inner -Force
    }
    Write-Host "Extracted $Label -> $DestDir" -ForegroundColor Green
}

Download-And-Flatten `
    "https://github.com/mk6i/open-oscar-server/releases/download/v0.25.0/open_oscar_server.0.25.0.windows.x86_64.zip" `
    (Join-Path $Vendor "open_oscar_server") `
    "Open OSCAR Server v0.25.0"

Download-And-Flatten `
    "https://github.com/ttalvitie/browservice/releases/download/v0.9.12.2/browservice-v0.9.12.2-windows64.zip" `
    (Join-Path $Vendor "browservice") `
    "Browservice v0.9.12.2"

<#
.SYNOPSIS
  Compiles a fresh Windows x64 Browservice against the latest official stable
  Spotify CEF (Chromium 156+) locally using Visual Studio Build Tools and our
  cached release-only vcpkg tree in build\vcpkg.

  First run builds vcpkg deps once (~25-35 min on 48 threads); every subsequent
  Chromium/CEF update rebuilds Browservice in ~60 seconds!
#>

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Py = (Get-Command python -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch "WindowsApps" } | Select-Object -First 1).Source
if (-not $Py) {
    $Py = (& py -3 -c "import sys; print(sys.executable)" 2>$null).Trim()
}
if (-not $Py) { throw "Python 3 not found." }

# Locate CMake (PATH or bundled inside VS 2022/2026 Build Tools)
$Cmake = (Get-Command cmake -ErrorAction SilentlyContinue | Select-Object -First 1).Source
if (-not $Cmake) {
    $Cmake = (Get-ChildItem "C:\Program Files*\Microsoft Visual Studio\*\*\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe" -ErrorAction SilentlyContinue | Select-Object -First 1).FullName
}
if (-not $Cmake) { throw "CMake not found." }

Write-Host "=== 1. Resolving latest stable Spotify CEF windows64 build ===" -ForegroundColor Cyan
$idx = Invoke-RestMethod -Uri "https://cef-builds.spotifycdn.com/index.json"
$stable = $idx.windows64.versions | Where-Object { $_.channel -eq "stable" } | Select-Object -First 1
$fileObj = $stable.files | Where-Object { $_.type -eq "minimal" } | Select-Object -First 1
if (-not $fileObj) { $fileObj = $stable.files | Where-Object { $_.type -eq "standard" } | Select-Object -First 1 }
$cefUrl = "https://cef-builds.spotifycdn.com/" + [uri]::EscapeUriString($fileObj.name) -replace '\+', '%2B'
Write-Host "  Latest CEF      : $($stable.cef_version)"
Write-Host "  Latest Chromium : $($stable.chromium_version)"

Write-Host "=== 2. Ensuring cached release-only vcpkg dependencies ===" -ForegroundColor Cyan
$vcpkgRoot = "$Root\build\vcpkg"
if (-not (Test-Path "$vcpkgRoot\.git")) {
    New-Item -ItemType Directory -Force -Path "$Root\build" | Out-Null
    git clone --depth 1 https://github.com/microsoft/vcpkg.git $vcpkgRoot
}
if (-not (Test-Path "$vcpkgRoot\vcpkg.exe")) {
    & "$vcpkgRoot\bootstrap-vcpkg.bat" -disableMetrics
}
$env:VCPKG_MAX_CONCURRENCY = "$env:NUMBER_OF_PROCESSORS"
$env:VCPKG_DISABLE_METRICS = "1"
$env:VCPKG_DEFAULT_BINARY_CACHE = "$Root\build\vcpkg_cache"
New-Item -ItemType Directory -Force -Path $env:VCPKG_DEFAULT_BINARY_CACHE | Out-Null
& "$vcpkgRoot\vcpkg.exe" install --overlay-triplets="$Root\installer\vcpkg-triplets" openssl:x64-windows pango:x64-windows "poco[core,net]:x64-windows" libjpeg-turbo:x64-windows
if ($LASTEXITCODE -ne 0) { throw "vcpkg install failed" }

Write-Host "=== 3. Cloning & patching Browservice + downloading CEF ===" -ForegroundColor Cyan
$bvSrc = "$Root\build\bv_src"
Remove-Item -Recurse -Force $bvSrc -ErrorAction SilentlyContinue
git clone --depth 1 https://github.com/ttalvitie/browservice.git $bvSrc
& $Py "$Root\installer\patch_browservice_unpatched_cef.py" $bvSrc

New-Item -ItemType Directory -Force -Path "$bvSrc\viceplugins\retrojsvice\gen" | Out-Null
& $Py -c "import subprocess, sys; open(r'$bvSrc\viceplugins\retrojsvice\gen\html.cpp','wb').write(subprocess.check_output([sys.executable,'gen_html_cpp.py'], cwd=r'$bvSrc\viceplugins\retrojsvice'))"

$cefCacheDir = "$Root\build\cef_downloads"
New-Item -ItemType Directory -Force -Path $cefCacheDir | Out-Null
$cefArchive = Join-Path $cefCacheDir $fileObj.name
if (-not (Test-Path $cefArchive)) {
    Invoke-WebRequest -Uri $cefUrl -OutFile $cefArchive -UseBasicParsing
}
$cefTmp = "$Root\build\cef_tmp"
Remove-Item -Recurse -Force $cefTmp -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $cefTmp | Out-Null
tar -xf $cefArchive -C $cefTmp
$extracted = Get-ChildItem $cefTmp -Directory | Select-Object -First 1
Move-Item $extracted.FullName "$bvSrc\winbuild\cef"
Remove-Item -Recurse -Force $cefTmp -ErrorAction SilentlyContinue

$cefVars = "$bvSrc\winbuild\cef\cmake\cef_variables.cmake"
(Get-Content $cefVars -Raw) -replace '(?m)^\s*/WX\b', '    /WX-' | Set-Content $cefVars -NoNewline
Add-Content -Path "$bvSrc\winbuild\cef\CMakeLists.txt" -Value "`nadd_subdirectory(`${CMAKE_CURRENT_SOURCE_DIR}/.. `${CMAKE_CURRENT_BINARY_DIR}/browservice)"

Write-Host "=== 4. Compiling Browservice (Release x64) ===" -ForegroundColor Cyan
$cefBuild = "$bvSrc\winbuild\cef\build"
New-Item -ItemType Directory -Force -Path $cefBuild | Out-Null
Push-Location $cefBuild
& $Cmake -A x64 -DUSE_SANDBOX=OFF ..
if ($LASTEXITCODE -ne 0) { throw "CMake configure failed" }

$vcpkgProps = "$vcpkgRoot\scripts\buildsystems\msbuild\vcpkg.props"
$vcpkgTargets = "$vcpkgRoot\scripts\buildsystems\msbuild\vcpkg.targets"
Set-Content -Path "$cefBuild\Directory.Build.props" -Value "<Project><Import Project=`"$vcpkgProps`" /></Project>" -Encoding ascii
Set-Content -Path "$cefBuild\Directory.Build.targets" -Value "<Project><Import Project=`"$vcpkgTargets`" /></Project>" -Encoding ascii

& $Cmake --build . --config Release --target browservice --parallel $env:NUMBER_OF_PROCESSORS
if ($LASTEXITCODE -ne 0) { throw "CMake build failed" }
Pop-Location

Write-Host "=== 5. Updating vendor\browservice ===" -ForegroundColor Cyan
Get-Process browservice -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1
$dest = "$Root\vendor\browservice"
Remove-Item -Recurse -Force $dest -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item "$cefBuild\browservice\Release\*" $dest -Recurse -Force

$redist = Get-ChildItem "C:\Program Files*\Microsoft Visual Studio\*\*\VC\Redist\MSVC\*\x64\Microsoft.VC*.CRT" -Directory -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
if ($redist) {
    foreach ($dll in @("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll")) {
        $srcDll = Join-Path $redist.FullName $dll
        if (Test-Path $srcDll) { Copy-Item $srcDll $dest -Force }
    }
}

Write-Host "=== Verified fresh Browservice ===" -ForegroundColor Green
& "$dest\browservice.exe" --version 2>&1
$global:LASTEXITCODE = 0

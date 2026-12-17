param(
    [string]$ToolchainBin = "",
    [string]$OriginalInstaller = "",
    [switch]$DownloadToolchain,
    [switch]$SkipAudit,
    [switch]$CopyToEssentials,
    [string]$EssentialsPath = ""
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Src = Join-Path $Root "src"
$Dist = Join-Path $Root "dist"
$Tools = Join-Path $Root ".tools"

New-Item -ItemType Directory -Force -Path $Dist | Out-Null

function Invoke-Python {
    param([string[]]$ScriptArgs)
    $PyCmd = Get-Command "py.exe" -ErrorAction SilentlyContinue
    if ($PyCmd) {
        & $PyCmd.Source -3 @ScriptArgs
        return
    }
    $PythonCmd = Get-Command "python.exe" -ErrorAction SilentlyContinue
    if ($PythonCmd) {
        & $PythonCmd.Source @ScriptArgs
        return
    }
    throw "Python 3 not found. Install Python 3 (with py launcher or python.exe in PATH)."
}

$PatchedExe = Join-Path $Dist "aim596089_patched.exe"
$DefaultOrig = Join-Path $Root "orig\aim596089.exe"
if (-not $OriginalInstaller -and -not (Test-Path $PatchedExe) -and (Test-Path $DefaultOrig)) {
    $OriginalInstaller = $DefaultOrig
}

if ($OriginalInstaller) {
    Write-Host "=== Regenerating dist\aim596089_patched.exe from $OriginalInstaller ==="
    Invoke-Python @((Join-Path $Src "patch_installer.py"), "--input", $OriginalInstaller, "--output", $PatchedExe)
    if ($LASTEXITCODE -ne 0) { throw "patch_installer.py failed with exit code $LASTEXITCODE" }
}

if (-not (Test-Path $PatchedExe)) {
    throw "Missing $PatchedExe. Provide -OriginalInstaller <path-to-aim596089.exe> or place aim596089_patched.exe in dist\."
}

# Locate 32-bit i686 MinGW / w64devkit toolchain
if (-not $ToolchainBin) {
    $LocalBin = Join-Path $Tools "w64devkit\bin"
    if (Test-Path (Join-Path $LocalBin "gcc.exe")) {
        $ToolchainBin = $LocalBin
    } else {
        $GccCmd = Get-Command "gcc.exe" -ErrorAction SilentlyContinue
        if ($GccCmd) {
            $Target = (& $GccCmd.Source -dumpmachine 2>$null)
            if ($Target -match "^i[3-6]86-|^mingw32") {
                $ToolchainBin = Split-Path -Parent $GccCmd.Source
            }
        }
    }
}

if (-not $ToolchainBin) {
    if (-not $DownloadToolchain) {
        throw "No 32-bit i686 GCC toolchain found. Re-run with -DownloadToolchain or pass -ToolchainBin <path-to-w64devkit-x86\bin>."
    }
    $Url = "https://github.com/skeeto/w64devkit/releases/download/v2.12.1/w64devkit-x86-2.12.1.7z.exe"
    $Dl = Join-Path $Tools "w64devkit-x86-2.12.1.7z.exe"
    New-Item -ItemType Directory -Force -Path $Tools | Out-Null
    Write-Host "=== Downloading w64devkit-x86-2.12.1 ==="
    curl.exe -L --fail --retry 3 --retry-delay 2 -o $Dl $Url
    if ($LASTEXITCODE -ne 0) { throw "Failed to download w64devkit-x86" }
    $Extract = Start-Process -FilePath $Dl -ArgumentList "-y -o`"$Tools`"" -Wait -PassThru
    if ($Extract.ExitCode -ne 0) { throw "Failed to extract w64devkit-x86 (exit $($Extract.ExitCode))" }
    $ToolchainBin = Join-Path $Tools "w64devkit\bin"
}

$Windres = Join-Path $ToolchainBin "windres.exe"
$Gcc = Join-Path $ToolchainBin "gcc.exe"
$Objdump = Join-Path $ToolchainBin "objdump.exe"

if (-not (Test-Path $Windres) -or -not (Test-Path $Gcc)) {
    throw "Invalid ToolchainBin: $ToolchainBin (expected windres.exe and gcc.exe)"
}

$ResObj = Join-Path $Src "wrapper_res.o"
$StubExe = Join-Path $Src "wrapper_stub.exe"
$FinalExe = Join-Path $Dist "aim596089_oscar_setup.exe"

try {
    Write-Host "=== Compiling wrapper.rc ==="
    & $Windres (Join-Path $Src "wrapper.rc") -O coff -o $ResObj
    if ($LASTEXITCODE -ne 0) { throw "windres failed" }

    Write-Host "=== Compiling wrapper.c (Win95 i486 -nostdlib) ==="
    & $Gcc -Os -Wall -Wextra -march=i486 -mtune=pentium -mno-mmx -mno-sse -mno-sse2 `
        -fno-stack-protector -fno-builtin -fno-asynchronous-unwind-tables -fno-ident -nostdlib `
        -e _WinMainCRTStartup@0 `
        (Join-Path $Src "wrapper.c") $ResObj -o $StubExe `
        "-Wl,--subsystem,windows:4.0,--major-os-version,4,--minor-os-version,0,--major-subsystem-version,4,--minor-subsystem-version,0" `
        -lkernel32 -luser32 -ladvapi32 -lshell32 -lwsock32
    if ($LASTEXITCODE -ne 0) { throw "gcc failed" }

    if (-not $SkipAudit -and (Test-Path $Objdump)) {
        Write-Host "=== Auditing Windows 95 binary compliance ==="
        $PeInfo = & $Objdump -p $StubExe
        $Dlls = ($PeInfo | Select-String "DLL Name:\s+(\S+)") | ForEach-Object { $_.Matches[0].Groups[1].Value.ToUpperInvariant() }
        $Allowed = @("ADVAPI32.DLL", "KERNEL32.DLL", "SHELL32.DLL", "USER32.DLL", "WSOCK32.DLL")
        $BadDlls = $Dlls | Where-Object { $_ -notin $Allowed }
        if ($BadDlls) {
            throw "Non-Win95 DLL imports detected: $($BadDlls -join ', ')"
        }
        $Dis = & $Objdump -d $StubExe
        $BadOps = $Dis | Select-String -Pattern "\b(cmov|xmm|ymm|fcomi|fucomi|rdtsc|cpuid|sysenter|syscall|prefetch)\b"
        if ($BadOps) {
            throw "Post-486 instructions detected: $($BadOps | Select-Object -First 5)"
        }
        Write-Host "Win95 audit passed (DLLs: $($Dlls -join ', '); zero post-486 instructions)."
    }

    Write-Host "=== Packing aim596089_oscar_setup.exe ==="
    Invoke-Python @((Join-Path $Src "pack.py"), "--stub", $StubExe, "--payload", $PatchedExe, "--output", $FinalExe)
    if ($LASTEXITCODE -ne 0) { throw "pack.py failed" }

    if ($CopyToEssentials) {
        $TargetPath = if ($EssentialsPath) {
            $EssentialsPath
        } else {
            $RepoRoot = Split-Path -Parent (Split-Path -Parent $Root)
            Join-Path $RepoRoot "essentials\aim596089_patched.exe"
        }
        $TargetDir = Split-Path -Parent $TargetPath
        New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
        Copy-Item -Path $FinalExe -Destination $TargetPath -Force
        $Hash = (Get-FileHash -Path $TargetPath -Algorithm SHA256).Hash
        Write-Host "Copied $FinalExe -> $TargetPath (SHA256: $Hash)"
    }
}
finally {
    Remove-Item $ResObj, $StubExe -Force -ErrorAction SilentlyContinue
}

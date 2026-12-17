# AIM 5.9.6089 Windows 11 Fix + OSCAR LAN Discovery Tooling (`tools/aim59-patch`)

Auditable source code and standalone build tooling for the patched **AOL Instant Messenger 5.9.6089** installer (`essentials/aim596089_patched.exe`) distributed in [**RetroHub 98**](https://github.com/houseofbugs/RetroHub98).

> **Note:** This folder is kept standalone for public transparency, auditing, and manual updates/testing of the AIM 5.9 installer. It is **not** invoked by RetroHub 98's own Inno Setup installer build (`installer/build_installer.ps1`) or GitHub Actions release workflow.

<p align="center">
  <img src="../../docs/screenshots/aim-oscar-autodiscover-win98.png" alt="AIM 5.9 OSCAR Server Setup Wizard running on Windows 98 SE" width="680"><br>
  <em>AIM 5.9 - OSCAR Server Setup auto-discovering a LAN Open OSCAR Server on Windows 98 SE</em>
</p>

## Contents

- `orig/aim596089.exe` — Untouched original AOL Instant Messenger 5.9.6089 Wise installer (`8,506,408` bytes) kept for reference and reproducible builds.
- `src/patch_installer.py` — Reproduces `dist/aim596089_patched.exe` byte-for-byte from `orig/aim596089.exe` (`8,506,408` bytes).
- `src/wrapper.c`, `src/wrapper.rc`, `src/wrapper.manifest`, `src/aim.ico` — Pure Win32 C wrapper source (`-nostdlib`, `i486`, PE Subsystem `4.0`, Winsock 1.1) supporting **Windows 95 RTM through Windows 11 26H2+**.
- `src/pack.py` — Appends `aim596089_patched.exe` + `AIMOSCR1` trailer to `wrapper_stub.exe` and recomputes PE `CheckSum`.
- `build.ps1` — Standalone build + Win95 compliance audit + pack script (with optional `-CopyToEssentials`).
- `dist/` *(ignored by git)* — Holds local build outputs (`aim596089_patched.exe`, `aim596089_oscar_setup.exe`).

---

## Installer Usage

- **Normal install:** Double-click `aim596089_patched.exe` (built from `aim596089_oscar_setup.exe`)
  1. Runs the patched Wise installer (elevated via `runas` on Vista–Win11, direct `CreateProcessA` on Win95–XP).
  2. Opens **AIM 5.9 - OSCAR Server Setup** (unelevated on Vista+ so `HKCU` writes target the logged-in user).
  3. Automatically scans active `/24` LAN subnet(s) on port `5190` for OSCAR servers (such as RetroHub 98's Open OSCAR Server), lets you enter/select any host & port, test the connection live, save to `HKCU`, and optionally launch AIM.
- **Reconfigure server later without reinstalling:**
  ```cmd
  aim596089_patched.exe /config
  ```
- **Pass switches straight through to Wise (no OSCAR UI):**
  ```cmd
  aim596089_patched.exe /X C:\extract_dir
  aim596089_patched.exe /S
  ```
- **CLI diagnostics (for automated testing):**
  ```cmd
  aim596089_patched.exe --scan-test 5190 scan_out.txt
  aim596089_patched.exe --probe-test 10.0.100.197 5190 probe_out.txt
  ```

---

## Rebuilding Manually

Requires Python 3 and a 32-bit `i686` MinGW/w64devkit GCC toolchain:

```powershell
# Auto-download portable w64devkit-x86 into .tools\ and build dist\aim596089_oscar_setup.exe (auto-patches from orig\aim596089.exe if dist\aim596089_patched.exe is absent):
.\build.ps1 -DownloadToolchain

# Or point to an existing 32-bit toolchain and publish directly to ..\..\essentials\aim596089_patched.exe:
.\build.ps1 -ToolchainBin "C:\path\to\w64devkit-x86\bin" -CopyToEssentials

# Force re-patching from orig\aim596089.exe and publish to essentials\:
.\build.ps1 -OriginalInstaller ".\orig\aim596089.exe" -CopyToEssentials
```

---

## Technical Reference

### 1. Windows 11 26H2 Startup Deadlock (`aimapi.dll`)
- **Symptom:** `aim.exe` hangs ~0.4 s into launch before showing any visible window (only hidden windows like `_Oscar_StatusNotify` exist).
- **Root cause:** `oscore.dll` loads `aimapi.dll` dynamically; inside `aimapi.dll`'s `DllMain` (`0x6f69`, while holding `ntdll!LdrpLoaderLock`), `sub_6e5b` calls `ole32!CoInitialize`, `Xprt!_XprtInitialize`, and `0x44e2` → `ole32!CoRegisterClassObject`. On Windows 11 26H2 (`combase.dll`/`rpcss.dll` `10.0.26100.10248`), `CRpcResolver::ServerRegisterOXID` spawns RPC worker threads that block on `LdrpLoaderLock`, deadlocking the main thread in `LRPC_BASE_CCALL::SendReceive`.
- **Fix (`src/patch_installer.py`):**
  - NOP `DLL_PROCESS_ATTACH` call to `0x6e5b` (`aimapi.dll` offset `0x6f91..0x6f9a`: `ff 75 08 e8 c2 fe ff ff 59` → 9 × `0x90`).
  - NOP `DLL_PROCESS_DETACH` call to `0x571e` (`aimapi.dll` offset `0x6fae..0x6fb3`: `e8 6c e7 ff ff` → 5 × `0x90`).
  - `_AtlDllMain` (`0xc688`), `DisableThreadLibraryCalls` (`0x6fa0`), `DllRegisterServer`, and `DllUnregisterServer` remain intact so Wise install/registration and `unwise32.exe` uninstall work cleanly on Windows 95–11.

### 2. Compatibility Mode Crash (`winmmbase.dll+0x5643`)
- Enabling **Windows 95 / Windows 98** compatibility mode on `aim.exe` in Windows 11 loads `AcGenral.dll`'s `EmulateHeap` shim, causing `winmmbase.dll` (`GlobalAlloc` → `GlobalLock` returning `NULL` during `rtvideo.dll` → `devenum.dll`) to crash with `0xc0000005` at `winmmbase.dll+0x5643`. Keep Win95/Win98 compatibility mode **off** on Windows 11.

### 3. Wise Archive In-Place Patching
- `aim596089.exe` (`8,506,408` bytes) wraps an inner Wise `STUB32.EXE` inside `SIGNSTUB.EXE` (`0x1280..0x81b600`) plus a `0x1628`-byte 2006 Authenticode certificate at `0x81b600`.
- `wise0001.bin` raw-deflate stream is at `0x6025..0x91f1` (4-byte CRC32 at `0x91f1`, orig `0x6f742928` → patched `0x0454778a`).
- `aimapi.dll` raw-deflate stream is at `0xcd5d1..0xd90c5` (4-byte CRC32 at `0xd90c5`, orig `0x409ce49a` → patched `0x8b00ea7b`).
- Both patched streams are repacked to their **exact** original compressed lengths (`12,748` and `47,860` bytes) using **1 non-empty RFC 1951 stored block (`m >= 1`, no empty stored blocks)** + raw deflate (`wbits=-15`), keeping every other file offset in the Wise archive untouched.

### 4. Wrapper & OSCAR LAN Discovery Design (`src/wrapper.c`)
- **Win95 RTM invariants (enforced by `build.ps1`):**
  - `-march=i486 -mno-mmx -mno-sse -mno-sse2 -nostdlib`, PE OS/Subsystem `4.0`.
  - Static imports limited strictly to `KERNEL32.dll`, `USER32.dll`, `ADVAPI32.dll`, `SHELL32.dll`, `WSOCK32.DLL` (Winsock 1.1, ANSI `*A` APIs only).
  - `iphlpapi.dll!GetIpAddrTable` is loaded dynamically via `LoadLibraryA` when available (Win98–Win11) with automatic `gethostname`/`gethostbyname` fallback on stock Win95.
  - `wrapper.manifest` sets `requestedExecutionLevel level="asInvoker"` so Windows 11's installer-detection heuristic does not force-elevate the outer wrapper (preserving logged-in `HKCU` writes).
- **FLAP fingerprinting:**
  - Probes each `/24` subnet in 60-socket batches (`<= FD_SETSIZE = 64`) over **2 passes × 300 ms** (skipping already-resolved/fast-refused hosts via `seen[256]`) and checks for the 10-byte OSCAR FLAP Channel 1 Signon header: `2A 01 <seq:2> <len>=4:2> 00 00 00 01`.
- **Registry keys written (`REG_SZ` strings, not `REG_DWORD`):**
  - `HKCU\Software\America Online\AOL Instant Messenger (TM)\CurrentVersion\Server`: `Host`, `DefaultHost`, `Port`, `DefaultPort`.

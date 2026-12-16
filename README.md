<p align="center">
  <img src="assets/retrohub98-logo.png" alt="RetroHub 98 — All-in-One Retro PC Hub by Digital Forge Systems" width="760">
</p>

<h1 align="center">RetroHub 98</h1>

<p align="center">
  <strong>All-in-One IE 5+ Start Page &amp; LAN Hub for Windows 98 &amp; Windows XP Retro PCs</strong><br>
  Built &amp; distributed by <a href="https://dfsys.it"><strong>Digital Forge Systems</strong></a> (<code>dfsys.it</code>)
</p>

---

## What's Inside

**RetroHub 98** is designed to be set as the **Home Page** on your Windows 98 and Windows XP retro PCs (IE 5.0, 5.5, 6.0, 8.0, RetroZilla, MyPal, or modern browsers). Everything ships inside one offline Windows installer (`RetroHub98-Setup-1.0.0.exe`):

1. **Classic 2-Column 90s Start Page (`/` — Plain HTTP, Port 80 Default)**
   - **Smart Port Auto-Increment:** Defaults to plain HTTP port **`80`** (`http://<host-ip>/`) with zero HTTPS so IE 5+ connects cleanly. If port `80` is already in use, RetroHub 98 automatically steps up to `81`, `82`, etc. (and lets you configure the preferred port right in the installer wizard!).
   - **Web Search & Direct URL Bar:** Search via Fast Reader Mode (IE 5), Google via Browservice, or FrogFind.
   - **Customizable Retro Web Directory & Bookmarks:** Pre-seeded with FrogFind, 68k.news, VOGONS Drivers, WinWorldPC, Internet Archive, Legacy Update (XP), Windows Update Restored (Win98), OldVersion, and Digital Forge Systems — add or delete bookmarks anytime in Settings.
   - **Server-Fetched Weather & RSS Headlines:** Fetches live local weather (Open-Meteo) and news headlines (NPR, Hacker News, Ars Technica) over modern HTTPS server-side, cached and rendered as pure IE 5 HTML.
2. **Retro File Drop (`/files/` — Automatic `UPLOAD/` Folder Sync)**
   - Windows 98 Explorer UI (HTML 4.01 Transitional, table layout, zero JS, crisp 16×16 GIF89a icons).
   - Subfolder browsing, sorting, resumable `Range` downloads, and streaming uploads (automatically strips old IE's full local Windows paths and deduplicates filenames).
3. **Browservice Modern Web Proxy (`:8080`) + Built-In Ad & Tracker Blocker (`:8086`)**
   - Bundles [**Browservice**](https://github.com/ttalvitie/browservice) (`v0.9.12.2`, MIT) with **Back / Forward / Refresh / Home toolbar buttons enabled by default** (`--show-soft-navigation-buttons=yes`) and Home pointing back to RetroHub 98!
   - **Built-In 90,000+ Domain Ad & Tracker Blocker Proxy** (Peter Lowe + StevenBlack hosts bundled offline) automatically filters ads & trackers for Browservice over both HTTP & HTTPS with zero SSL errors, speeding up page rendering on vintage PCs! Includes a live blocked counter, one-click list update, custom Allowlist/Blocklist, and an optional toggle to **expose the Ad-Block Proxy on LAN** for Windows XP browsers too.
4. **Built-In HTTPS Reader Mode (`/reader` — Self-Hosted FrogFind)**
   - Fetches modern `https://` articles/wikis/docs server-side, strips scripts/ads/bloat, converts PNG/WebP images to IE 5–safe JPEG, and renders blazing-fast pure HTML.
5. **RetroClip (`/clip` — Shared LAN Clipboard / Pastebin)**
   - Paste URLs, Windows 98/XP product keys, commands, or notes on a modern PC and copy them immediately on your vintage PC.
6. **Retro Toolbox & Local NTP Server (`/toolbox`, `UDP 123`)**
   - **1-Click Setup Downloads** dynamically generated with your server's exact LAN IP & port:
     - `Set-RetroHub-Homepage.reg` (`REGEDIT4` — works on both Win98 & WinXP!)
     - `Sync-Clock-WinXP.bat` (syncs Windows XP clocks to RetroHub 98's LAN NTP server)
     - `Set-AdBlock-Proxy-WinXP.reg` (optional LAN adblock proxy setup for WinXP)
   - Client IP / User-Agent diagnostics, exact server clock, and 1 MB / 5 MB / 25 MB **LAN NIC Speed Tests**.
7. **AIM & ICQ Server (Open OSCAR) + Full Admin Web UI (`/admin/aim`)**
   - Bundles [**Open OSCAR Server**](https://github.com/mk6i/open-oscar-server) (`v0.25.0`, MIT) on ports `:5190` (OSCAR), `:9898` (TOC), and `:4000` (Legacy ICQ UDP).
   - Full Win98-themed Admin Web UI: create/delete accounts, reset passwords, suspend/admin flags, live sessions + kick, public chat rooms, send IMs, broadcast classic AIM popups, and view live logs.

---

## Default Ports (LAN)

| Service | Default Port | Notes |
| :--- | :--- | :--- |
| **RetroHub 98 Start Page & Hub** | `TCP 80` (auto-increments `81, 82...` if busy) | Configurable in Installer & Settings |
| **Browservice Modern Web Proxy** | `TCP 8080` | Back/Fwd/Refresh/Home buttons ON |
| **Built-In AdBlock Proxy** | `TCP 8086` | Localhost by default; optional LAN toggle for WinXP |
| **AIM / ICQ OSCAR Server** | `TCP 5190` / `TOC 9898` | Point classic AIM 2–5 / ICQ clients here |
| **Legacy ICQ (v2–v5)** | `UDP 4000` | Optional vintage ICQ clients |
| **Local NTP Time Server** | `UDP 123` | For retro PCs with dead CMOS batteries |
| **Open OSCAR Management API** | `TCP 8085` | Localhost-only (`127.0.0.1:8085`) |

---

## Auto-Updater & Keeping Browservice Chromium Current

Upstream `ttalvitie/browservice` (`v0.9.12.2`) entered maintenance end-of-life with Chromium 144. **RetroHub 98** solves this cleanly in two ways:

1. **Automated Fresh-CEF Browservice Builds (`.github/workflows/build-release.yml`):**
   - Runs automatically on the **1st of every month** (or on-demand via GitHub Actions **Run workflow** / pushing a `v*` tag).
   - Downloads the **latest stable official Spotify CEF `windows64` build** (e.g., Chromium 156/158+), applies our lightweight unpatched-CEF shim ([`installer/patch_browservice_unpatched_cef.py`](installer/patch_browservice_unpatched_cef.py)) replacing the 2 custom CEF hooks with native Win32 clipboard + native Windows font rendering, compiles a fresh `browservice.exe`, packages `RetroHub98-Setup-<version>.exe`, and emits **`latest.json`** + **`SHA256SUMS.txt`**.
2. **Built-In RetroHub 98 Auto-Updater (Web UI, System Tray & CLI):**
   - Displays the exact installed **RetroHub 98 version** and live **bundled Chromium/CEF version** inside **Settings** (`/admin/settings#updates`).
   - Checks `https://dfsys.it/retrohub98/latest.json` (or a GitHub Releases API URL — configurable in Settings) automatically every 12 hours and notifies users via a Win98 banner in the Web UI and System Tray.
   - **1-Click Update** downloads the new installer, verifies its **SHA-256 checksum**, runs a silent in-place upgrade (`/VERYSILENT`, preserving `UPLOAD/`, AIM accounts, RetroClip notes, bookmarks, and settings), and restarts RetroHub 98 automatically.
   - **Server-Side CLI:** Run `RetroHub98.exe --check-update` or `RetroHub98.exe --update` from PowerShell or Windows Task Scheduler.

---

## Building From Source (Developers)

Requirements: **Windows 10/11 (x64)**, **Python 3.10+**, **PyInstaller**, **Pillow**, **pystray**, and **Inno Setup 6**.

```powershell
# 1. Install Python dependencies
py -3 -m pip install pillow pystray pyinstaller

# 2. Download bundled vendor binaries (Open OSCAR Server + Browservice)
.\installer\fetch_vendor.ps1

# 3. Run in dev/console mode (or drop --headless for System Tray)
py -3 retrohub98.py --headless

# 4. Build RetroHub98.exe + RetroHub98-Setup-1.0.0.exe
.\installer\build_installer.ps1
```

---

## Security Notice

**RetroHub 98 is intended strictly for trusted home and lab LANs.** Plain HTTP, Browservice, and OSCAR run unencrypted so vintage Windows 98 / XP clients can connect without modern TLS errors. Optionally set an **Admin Password** under **Settings** to protect `/admin/*` with HTTP Basic Auth. Do **not** expose these ports to the public internet.

---

## Credits & Licenses

- **RetroHub 98** — Copyright © 2026 **Digital Forge Systems** ([dfsys.it](https://dfsys.it)), released under the [MIT License](LICENSE).
- Bundles [**Browservice**](https://github.com/ttalvitie/browservice) (MIT License) by Topi Talvitie.
- Bundles [**Open OSCAR Server**](https://github.com/mk6i/open-oscar-server) (MIT License) by mk6i and contributors.
- Bundled offline adblock domains compiled from **Peter Lowe's Ad and tracking server list** and **StevenBlack's Unified Hosts** (MIT License).
- **Retro Essentials Depot Credits:**
  - **Phil's Computer Lab** ([Windows Service Packs](https://www.philscomputerlab.com/windows-service-packs.html)) & **Gape / PROBLEMCHYLD** — Unofficial Windows 98 Second Edition Service Pack 3.56 (U98SESP3)
  - **Maximus-Decim & Windows 98 Community** — Native USB Mass Storage Driver (NUSB 3.6e)
  - **Igor Pavlov** — 7-Zip 9.20 (GNU LGPL)
  - **TightVNC Group** — TightVNC 1.3.10 (GNU GPL)
  - **DT Soft / America Online / Microsoft** — Archived classic redistributables (DAEMON Tools 3.47, AIM 5.9.6089, IE6 SP1 Offline, DSClient / SMBUpdate, Windows Installer 2.0)

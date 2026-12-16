<p align="center">
  <img src="assets/retrohub98-logo.png" alt="RetroHub 98 — All-in-One Retro PC Hub by Digital Forge Systems" width="760">
</p>

<h1 align="center">RetroHub 98</h1>

<p align="center">
  <strong>All-in-One LAN Hub for Windows 98 &amp; Vintage PCs</strong><br>
  Built &amp; distributed by <a href="https://dfsys.it"><strong>Digital Forge Systems</strong></a> (<code>dfsys.it</code>)
</p>

---

## What's Inside

**RetroHub 98** packages everything a retro Windows 98 / 95 / NT4 / 2000 machine needs on your local network into a single Windows application (`RetroHub98.exe`) and offline installer (`RetroHub98-Setup-1.0.0.exe`):

1. **Retro File Drop (`UPLOAD/`)** — Windows 98 Explorer–themed web file server (`:1337`) built with HTML 4.01 Transitional, table layout, basic CSS1, **zero JavaScript**, and crisp **16×16 GIF89a** icons so it works cleanly in **IE 4.0, 5.0, 5.5, and 6.0** (even on 640×480 / 800×600 CRTs). Supports subfolder browsing, sorting, resumable `Range` downloads, and streaming uploads (auto-stripping old IE's full local Windows paths and deduplicating filenames).
2. **Modern Web Proxy (Browservice)** — Bundles [**Browservice**](https://github.com/ttalvitie/browservice) (`v0.9.12.2`, MIT) on port `:8080` so vintage browsers can load modern HTTPS websites via server-side Chromium rendering, with a one-click launcher, Quick Go URL bar, and start/stop/quality/zoom controls right inside RetroHub 98.
3. **AIM & ICQ Server (Open OSCAR) + Admin Web UI** — Bundles [**Open OSCAR Server**](https://github.com/mk6i/open-oscar-server) (`v0.25.0`, MIT) on ports `:5190` (OSCAR), `:9898` (TOC), and `:4000` (Legacy ICQ UDP), paired with a full Win98-themed **AIM Admin Web UI** (`/admin/aim`):
   - Create, reset passwords, suspend/unsuspend, grant Admin flag, and delete AIM/ICQ accounts
   - Monitor online sessions and kick/disconnect users
   - Create and delete public AIM chat rooms
   - Send Instant Messages and classic AIM broadcast popups
   - Configure advertised LAN IP, ports, Open Login (`DISABLE_AUTH`), and view live server logs
4. **Windows System Tray & Installer** — Runs quietly in the Windows system tray with quick links to the Hub Dashboard, AIM Admin, Settings, and `UPLOAD` folder; uses a Windows Job Object so stopping RetroHub 98 cleanly terminates all child processes.

---

## Default Ports (LAN)

| Service | Default Port | Notes |
| :--- | :--- | :--- |
| **RetroHub 98 Web Hub & File Drop** | `TCP 1337` | `http://<host-ip>:1337/` (Hub, `/files/`, `/admin/aim`, `/admin/settings`) |
| **Browservice Modern Web Proxy** | `TCP 8080` | `http://<host-ip>:8080/` |
| **AIM / ICQ OSCAR Server** | `TCP 5190` | Point classic AIM 2–5 / ICQ clients to `<host-ip>:5190` |
| **AIM TOC Server** | `TCP 9898` | Optional TOC clients |
| **Legacy ICQ (v2–v5)** | `UDP 4000` | Optional vintage ICQ clients |
| **Open OSCAR Management API** | `TCP 8085` | Localhost-only (`127.0.0.1:8085`), proxied via `/admin/aim` |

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

**RetroHub 98 is designed strictly for trusted home and lab LANs.** Vintage operating systems cannot negotiate modern TLS, so HTTP, Browservice, and OSCAR run unencrypted on your local network. Optionally set an **Admin Password** under **Settings** to protect `/admin/*` via HTTP Basic Auth. Do **not** expose these ports to the public internet.

---

## Credits & Licenses

- **RetroHub 98** — Copyright © 2026 **Digital Forge Systems** ([dfsys.it](https://dfsys.it)), released under the [MIT License](LICENSE).
- Bundles [**Browservice**](https://github.com/ttalvitie/browservice) (MIT License) by Topi Talvitie.
- Bundles [**Open OSCAR Server**](https://github.com/mk6i/open-oscar-server) (MIT License) by mk6i and contributors.

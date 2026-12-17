"""Curated Retro Essentials Depot catalog (Win95/98/ME & Win2000/XP), OS tags, notes, and credits."""

import os

# Core filenames bundled directly inside the slim RetroHub 98 installer (~16.5 MB total)
CORE_ESSENTIAL_FILENAMES = {
    "aim596089_patched.exe",
    "nusb36e.exe",
    "SMBUpdate.EXE",
    "Installer2.0.exe",
    "daemon347.exe",
    "7z920.exe",
    "tightvnc-1.3.10.exe",
}

ESSENTIALS_CATALOG = [
    # -----------------------------------------------------------------------
    # 1. First-Boot Drivers & System Updates (Win95 / 98 / ME)
    # -----------------------------------------------------------------------
    {
        "category": "1. First-Boot Drivers & System Updates (Win95 / 98 / ME)",
        "pack_id": "core",
        "filename": "nusb36e.exe",
        "name": "NUSB 3.6e — Native USB Mass Storage Driver",
        "version": "3.6e (English)",
        "os": "Win98 SE",
        "os_groups": ["win9x"],
        "icon": "exe.gif",
        "description": "Universal USB flash drive & external drive driver for Windows 98 SE. Install first so USB sticks work plug-and-play.",
        "note": "NOTE: Unofficial Windows 98 SE Service Pack 3.56 also includes a USB mass storage driver — DO NOT install both! Choose either standalone NUSB 3.6e OR the Service Pack's USB driver.",
        "credit": "Maximus-Decim & Windows 98 Community",
        "source_url": "",
    },
    {
        "category": "1. First-Boot Drivers & System Updates (Win95 / 98 / ME)",
        "pack_id": "core",
        "filename": "Installer2.0.exe",
        "name": "Microsoft Windows Installer 2.0 Redistributable (InstMsiA)",
        "version": "2.0.2600.2",
        "os": "Win95 / 98 / ME",
        "os_groups": ["win9x"],
        "icon": "exe.gif",
        "description": "Required ANSI runtime to install .MSI packages on Windows 95, 98, and ME. Install this BEFORE DAEMON Tools 3.47.",
        "credit": "Microsoft Corporation",
        "source_url": "",
    },
    {
        "category": "1. First-Boot Drivers & System Updates (Win95 / 98 / ME)",
        "pack_id": "core",
        "filename": "SMBUpdate.EXE",
        "name": "Microsoft Directory Services Client (DSClient / NTLMv2)",
        "version": "5.00.2920.0",
        "os": "Win95 / 98 / 98 SE",
        "os_groups": ["win9x"],
        "icon": "exe.gif",
        "description": "Adds NTLMv2 SMB authentication so Windows 95/98 can map network drives on modern NAS, Samba, and Windows file servers.",
        "credit": "Microsoft Corporation (Windows 2000 CD Redistributable)",
        "source_url": "",
    },
    {
        "category": "1. First-Boot Drivers & System Updates (Win95 / 98 / ME)",
        "pack_id": "win98-system",
        "filename": "unofficial_windows_98_second_edition_service_pack_3.56.exe",
        "name": "Unofficial Windows 98 SE Service Pack 3.56 (U98SESP3)",
        "version": "3.56",
        "os": "Win98 SE",
        "os_groups": ["win9x"],
        "icon": "exe.gif",
        "description": "Comprehensive community rollup of official Windows 98 SE updates, stability fixes, 48-bit LBA support, and shell improvements.",
        "note": "NOTE: Includes its own USB mass storage driver option — if you already installed standalone NUSB 3.6e, DO NOT also install the Service Pack's USB driver (choose one or the other).",
        "credit": "Gape & PROBLEMCHYLD — Sourced from Phil's Computer Lab",
        "source_url": "https://www.philscomputerlab.com/windows-service-packs.html",
    },
    {
        "category": "1. First-Boot Drivers & System Updates (Win95 / 98 / ME)",
        "pack_id": "win98-system",
        "filename": "Win98_shutdown_supplement.zip",
        "name": "Microsoft Windows 98 SE Shutdown Supplement (KB239887)",
        "version": "KB239887 (4756US8)",
        "os": "Win98 SE",
        "os_groups": ["win9x"],
        "icon": "zip.gif",
        "description": "Official Microsoft patch fixing Windows 98 SE hanging or rebooting instead of powering down cleanly.",
        "credit": "Microsoft Corporation (Archive.org)",
        "source_url": "https://archive.org/details/win98-se-shutdown-supplement-kb239887",
    },
    {
        "category": "1. First-Boot Drivers & System Updates (Win95 / 98 / ME)",
        "pack_id": "win98-system",
        "filename": "KernelEx-4.5.2.exe",
        "name": "KernelEx 4.5.2 — Win2000/XP API Compatibility Layer",
        "version": "4.5.2",
        "os": "Win98 / ME",
        "os_groups": ["win9x"],
        "icon": "exe.gif",
        "description": "Open-source compatibility layer enabling many Windows 2000 and XP applications to run on Windows 98 and ME.",
        "credit": "Xeno86 & KernelEx Contributors (GNU GPL)",
        "source_url": "https://sourceforge.net/projects/kernelex/",
    },
    # -----------------------------------------------------------------------
    # 2. Windows 2000 / XP System Updates & .NET
    # -----------------------------------------------------------------------
    {
        "category": "2. Windows 2000 / XP System Updates & .NET",
        "pack_id": "winxp-core",
        "filename": "WindowsXP-KB936929-SP3-x86-ENU.exe",
        "name": "Windows XP Service Pack 3 (SP3) Official Offline Installer",
        "version": "SP3 (KB936929 x86 ENU)",
        "os": "WinXP x86",
        "os_groups": ["winxp"],
        "icon": "exe.gif",
        "description": "Official standalone English Windows XP 32-bit Service Pack 3 rollup. Essential baseline for every fresh XP install.",
        "credit": "Microsoft Corporation (Archive.org)",
        "source_url": "https://archive.org/details/windows-xp-kb936929-sp3-x86-enu",
    },
    {
        "category": "2. Windows 2000 / XP System Updates & .NET",
        "pack_id": "winxp-core",
        "filename": "LegacyUpdate-1.14.1.exe",
        "name": "Legacy Update — Restored Windows Update & Root Certs",
        "version": "1.14.1",
        "os": "Win2000 / XP / Vista / 7",
        "os_groups": ["winxp"],
        "icon": "exe.gif",
        "description": "Restores Windows Update on Windows 2000 through 8.1 and installs updated TLS root certificates automatically.",
        "credit": "Legacy Update Project (Apache-2.0)",
        "source_url": "https://legacyupdate.net/",
    },
    {
        "category": "2. Windows 2000 / XP System Updates & .NET",
        "pack_id": "winxp-core",
        "filename": "WindowsXP-KB942288-v3-x86.exe",
        "name": "Microsoft Windows Installer 4.5 Redistributable (XP)",
        "version": "4.5 (KB942288-v3)",
        "os": "WinXP SP2 / SP3 x86",
        "os_groups": ["winxp"],
        "icon": "exe.gif",
        "description": "Final Windows Installer update for Windows XP 32-bit, required by newer XP-era MSI installers and runtimes.",
        "credit": "Microsoft Corporation",
        "source_url": "",
    },
    {
        "category": "2. Windows 2000 / XP System Updates & .NET",
        "pack_id": "winxp-dotnet",
        "filename": "Microsoft_NET_Framework_1.1.zip",
        "name": "Microsoft .NET Framework 1.1 Redistributable",
        "version": "1.1",
        "os": "Win98 / ME / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "zip.gif",
        "description": "Required by early-2000s .NET tools, ATI Catalyst Control Center, and classic utilities on Win98 through XP.",
        "credit": "Microsoft Corporation (Archive.org)",
        "source_url": "https://archive.org/details/microsoft-.-net-framework-1.1_202412",
    },
    {
        "category": "2. Windows 2000 / XP System Updates & .NET",
        "pack_id": "winxp-dotnet",
        "filename": "dotnetfx35.exe",
        "name": "Microsoft .NET Framework 3.5 SP1 Full Offline Installer",
        "version": "3.5 SP1 (incl. 2.0 & 3.0)",
        "os": "WinXP SP2+ / 2003",
        "os_groups": ["winxp"],
        "icon": "exe.gif",
        "description": "Complete standalone offline installer bundling .NET Framework 2.0 SP2, 3.0 SP2, and 3.5 SP1 — no internet needed.",
        "credit": "Microsoft Corporation",
        "source_url": "",
    },
    # -----------------------------------------------------------------------
    # 3. DirectX & Gaming Runtimes
    # -----------------------------------------------------------------------
    {
        "category": "3. DirectX & Gaming Runtimes",
        "pack_id": "directx-runtimes",
        "filename": "directx_dec2006_redist.exe",
        "name": "DirectX 9.0c Redistributable (Dec 2006 — Final Win98 SE Build)",
        "version": "9.0c (Dec 2006)",
        "os": "Win98 SE / ME / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "exe.gif",
        "description": "Final DirectX 9.0c offline redistributable supporting Windows 98 SE and ME! Extract to a folder and run DXSETUP.EXE.",
        "credit": "Microsoft Corporation (Archive.org)",
        "source_url": "https://archive.org/details/directx_dec2006_redist",
    },
    {
        "category": "3. DirectX & Gaming Runtimes",
        "pack_id": "directx-runtimes",
        "filename": "directx_Jun2010_redist.exe",
        "name": "DirectX 9.0c Redistributable (June 2010 — Final WinXP Build)",
        "version": "9.0c (June 2010)",
        "os": "WinXP / 2003 / Vista / 7",
        "os_groups": ["winxp"],
        "icon": "exe.gif",
        "description": "Final DirectX 9.0c offline redistributable for Windows XP with all D3DX9 & XInput DLLs. Extract and run DXSETUP.EXE.",
        "note": "NOTE: June 2010 does NOT support Windows 98 SE / ME — use the December 2006 redistributable above for Win98 SE/ME.",
        "credit": "Microsoft Corporation",
        "source_url": "",
    },
    {
        "category": "3. DirectX & Gaming Runtimes",
        "pack_id": "directx-runtimes",
        "filename": "VisualCppRedist_AIO_x86_XPSP3_35.zip",
        "name": "Visual C++ Redistributable All-in-One (XP SP3 Edition)",
        "version": "v0.35.0 (2005–2019 x86)",
        "os": "WinXP SP3 x86",
        "os_groups": ["winxp"],
        "icon": "zip.gif",
        "description": "Final XP-compatible abbodi1406 All-in-One installer covering Visual C++ 2005, 2008, 2010, 2012, 2013, and 2015–2019.",
        "credit": "abbodi1406 & Microsoft Corporation",
        "source_url": "https://github.com/abbodi1406/vcredist",
    },
    {
        "category": "3. DirectX & Gaming Runtimes",
        "pack_id": "directx-runtimes",
        "filename": "vbrun60sp6.exe",
        "name": "Microsoft Visual Basic 6.0 SP6 Runtime",
        "version": "6.0 SP6",
        "os": "Win95 / 98 / ME / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "exe.gif",
        "description": "Installs MSVBVM60.DLL and classic VB6 runtime libraries required by thousands of late-90s/early-2000s freeware utilities.",
        "credit": "Microsoft Corporation (Archive.org)",
        "source_url": "https://archive.org/details/vbrun60sp6",
    },
    {
        "category": "3. DirectX & Gaming Runtimes",
        "pack_id": "directx-runtimes",
        "filename": "oalinst.zip",
        "name": "OpenAL 3D Audio Runtime Installer",
        "version": "2.0.7.0",
        "os": "Win98 / ME / 2000 / XP+",
        "os_groups": ["win9x", "winxp"],
        "icon": "zip.gif",
        "description": "Required 3D positional audio & EAX hardware runtime for classic PC games (Unreal, Quake, BioShock, DiRT, etc.).",
        "credit": "Creative Labs / OpenAL",
        "source_url": "https://www.openal.org/",
    },
    # -----------------------------------------------------------------------
    # 4. Internet, Browser & Chat
    # -----------------------------------------------------------------------
    {
        "category": "4. Internet, Browser & Chat",
        "pack_id": "core",
        "filename": "aim596089_patched.exe",
        "name": "AOL Instant Messenger (AIM) 5.9.6089 — RetroHub Auto-Config Edition",
        "version": "5.9.6089 (Patched)",
        "os": "Win95 – Win11",
        "os_groups": ["win9x", "winxp"],
        "icon": "aim.gif",
        "description": "Patched classic pre-Triton AIM 5.9 installer with our Windows 11 startup deadlock fix and built-in post-install OSCAR LAN auto-discovery (Win95 through Win11), plus manual host/port setup.",
        "credit": "America Online / Patched by Digital Forge Systems",
        "source_url": "https://github.com/houseofbugs/RetroHub98/tree/main/tools/aim59-patch",
    },
    {
        "category": "4. Internet, Browser & Chat",
        "pack_id": "win98-system",
        "filename": "IE6 SP1.zip",
        "name": "Internet Explorer 6 Service Pack 1 (Full Offline Installer)",
        "version": "6.0 SP1 (English)",
        "os": "Win98 / ME / NT4 SP6a / 2000",
        "os_groups": ["win9x", "winxp"],
        "icon": "zip.gif",
        "description": "Complete 80-CAB offline installer (extract and run ie6sp1en\\IE6SETUP.EXE). Upgrades IE 4/5 without Microsoft's retired servers (WinXP already includes IE6).",
        "credit": "Microsoft Corporation (Archived Freeware)",
        "source_url": "",
    },
    {
        "category": "4. Internet, Browser & Chat",
        "pack_id": "winxp-core",
        "filename": "mypal-78.1.2.en-US.win32-sse.zip",
        "name": "MyPal 78 (SSE Build) — Modern HTTPS Browser for Windows XP",
        "version": "78.1.2 (Win32 SSE)",
        "os": "WinXP SP3 x86",
        "os_groups": ["winxp"],
        "icon": "globe.gif",
        "description": "Modern Firefox-based web browser for Windows XP SP3 with TLS 1.3 and SSE-only CPU support (runs even on Pentium III & Athlon XP!). Extract and run mypal.exe.",
        "credit": "Feodor2 / MyPal Project (MPL-2.0)",
        "source_url": "https://github.com/Feodor2/Mypal68",
    },
    # -----------------------------------------------------------------------
    # 5. Essential Vintage Utilities & Diagnostics
    # -----------------------------------------------------------------------
    {
        "category": "5. Essential Vintage Utilities & Diagnostics",
        "pack_id": "core",
        "filename": "7z920.exe",
        "name": "7-Zip 9.20 (Classic Win9x / XP Edition)",
        "version": "9.20",
        "os": "Win98 / ME / NT4 / 2000 / XP+",
        "os_groups": ["win9x", "winxp"],
        "icon": "zip.gif",
        "description": "Fast, lightweight archive extractor/compressor supporting .ZIP, .7Z, .RAR, .CAB, .ISO, and .TAR. Final 7-Zip version with native Windows 98/ME support.",
        "credit": "Igor Pavlov (GNU LGPL)",
        "source_url": "https://www.7-zip.org/",
    },
    {
        "category": "5. Essential Vintage Utilities & Diagnostics",
        "pack_id": "core",
        "filename": "daemon347.exe",
        "name": "DAEMON Tools 3.47 — Virtual CD/DVD-ROM Mounter",
        "version": "3.47",
        "os": "Win98 / ME / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "disc.gif",
        "description": "Classic virtual CD/DVD-ROM drive mounter for loading .ISO and .BIN/.CUE software & game images without burning discs.",
        "note": "PREREQUISITE: On Windows 98 / ME, you MUST install Microsoft Windows Installer 2.0 (Installer2.0.exe) FIRST or DAEMON Tools 3.47 setup will fail! (Uses WDM drivers, not supported on Win95.)",
        "credit": "DT Soft Ltd. (Classic Freeware)",
        "source_url": "",
    },
    {
        "category": "5. Essential Vintage Utilities & Diagnostics",
        "pack_id": "core",
        "filename": "tightvnc-1.3.10.exe",
        "name": "TightVNC 1.3.10 (Server & Viewer)",
        "version": "1.3.10",
        "os": "Win95 / 98 / ME / NT4 / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "computer.gif",
        "description": "Final TightVNC 1.3.x release supporting Windows 95 through XP — remotely view and control your vintage PCs from any modern desktop on LAN.",
        "credit": "TightVNC Group (GNU GPL)",
        "source_url": "https://www.tightvnc.com/",
    },
    {
        "category": "5. Essential Vintage Utilities & Diagnostics",
        "pack_id": "media-utils",
        "filename": "cpu-z_1.04-win9x.zip",
        "name": "CPU-Z Vintage Edition (Win9x / Classic Hardware)",
        "version": "1.04 Vintage",
        "os": "Win95 / 98 / ME / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "computer.gif",
        "description": "Official CPUID Vintage Edition tailored for 386/486/Pentium/Athlon CPUs, classic chipsets, RAM timings, and vintage INT/FPU benchmarks.",
        "credit": "CPUID (Freeware)",
        "source_url": "https://www.cpuid.com/softwares/cpu-z.html",
    },
    {
        "category": "5. Essential Vintage Utilities & Diagnostics",
        "pack_id": "media-utils",
        "filename": "SetupImgBurn_2.5.8.0.exe",
        "name": "ImgBurn 2.5.8.0 — Optical Disc & ISO Burner",
        "version": "2.5.8.0",
        "os": "Win95 / 98 / ME / 2000 / XP+",
        "os_groups": ["win9x", "winxp"],
        "icon": "disc.gif",
        "description": "Gold-standard lightweight CD/DVD/ISO image burner and disc ripper supporting Windows 95 all the way to modern Windows.",
        "credit": "LIGHTNING UK! (Freeware — Archive.org)",
        "source_url": "https://www.imgburn.com/",
    },
    {
        "category": "5. Essential Vintage Utilities & Diagnostics",
        "pack_id": "media-utils",
        "filename": "winima81.exe",
        "name": "WinImage 8.10 — Floppy & Disk Image Utility",
        "version": "8.10",
        "os": "Win95 / 98 / ME / NT4 / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "disc.gif",
        "description": "Create, extract, edit, and write .IMA / .IMG / .VFD floppy disk and bootable diskette images directly on retro Windows.",
        "credit": "Gilles Vollant Software (Archive.org)",
        "source_url": "https://www.winimage.com/",
    },
    {
        "category": "5. Essential Vintage Utilities & Diagnostics",
        "pack_id": "media-utils",
        "filename": "putty-0.67.exe",
        "name": "PuTTY 0.67 — Standalone SSH & Telnet Client",
        "version": "0.67 (Portable)",
        "os": "Win95 / 98 / ME / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "tool.gif",
        "description": "Single-file portable SSH, Telnet, and Serial terminal client (last official PuTTY release supporting Windows 95/98/ME).",
        "credit": "Simon Tatham (MIT License)",
        "source_url": "https://www.chiark.greenend.org.uk/~sgtatham/putty/",
    },
    {
        "category": "5. Essential Vintage Utilities & Diagnostics",
        "pack_id": "archive-partitionmagic8",
        "filename": "powerquest-partitionmagic-8.0.iso",
        "name": "PowerQuest PartitionMagic 8.0 (CD ISO)",
        "version": "8.0",
        "os": "Win95 / 98 / ME / NT4 / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "disc.gif",
        "description": "Classic disk partitioning, resizing, splitting, and FAT32/NTFS conversion utility. Mount with DAEMON Tools 3.47 or burn with ImgBurn.",
        "note": "LICENSE CODE: PM800ENSP1-11111131 — Mount ISO with DAEMON Tools 3.47 (remember to install Windows Installer 2.0 first on Win98/ME) or burn with ImgBurn.",
        "credit": "PowerQuest Corporation (Pulled from Internet Archive)",
        "source_url": "https://archive.org/details/powerquest-partitionmagic-8",
    },
    # -----------------------------------------------------------------------
    # 6. Classic Media & Productivity
    # -----------------------------------------------------------------------
    {
        "category": "6. Classic Media & Productivity",
        "pack_id": "media-utils",
        "filename": "winamp295_full_noaod.exe",
        "name": "Winamp 2.95 Full — Classic MP3 / WAV / MOD Player",
        "version": "2.95 (Clean Full)",
        "os": "Win95 / 98 / ME / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "exe.gif",
        "description": "Final iconic 2.x release of Nullsoft Winamp — ultra-lightweight MP3, CD audio, tracker music, and classic skin player.",
        "credit": "Nullsoft (Classic Freeware — Archive.org)",
        "source_url": "https://archive.org/details/winamp295_full_noaod",
    },
    {
        "category": "6. Classic Media & Productivity",
        "pack_id": "media-utils",
        "filename": "iview444_setup.exe",
        "name": "IrfanView 4.44 (32-bit) — Fast Image Viewer & Converter",
        "version": "4.44 (Win32)",
        "os": "Win95 / 98 / ME / 2000 / XP+",
        "os_groups": ["win9x", "winxp"],
        "icon": "exe.gif",
        "description": "Lightning-fast viewer, resizer, and batch converter for JPG, PNG, GIF, BMP, TGA, PCX, and TIFF on vintage PCs.",
        "credit": "Irfan Skiljan (Freeware — Archive.org)",
        "source_url": "https://www.irfanview.com/",
    },
    {
        "category": "6. Classic Media & Productivity",
        "pack_id": "media-utils",
        "filename": "vlc-2.2.8-win32.exe",
        "name": "VLC Media Player 2.2.8 (Classic WinXP 32-bit)",
        "version": "2.2.8 (Win32)",
        "os": "WinXP SP3 / Vista / 7",
        "os_groups": ["winxp"],
        "icon": "exe.gif",
        "description": "Plays virtually any AVI, MPEG, MP4, MKV, DVD, or audio format on Windows XP with built-in codecs (no codec packs required).",
        "credit": "VideoLAN Organization (GNU GPL)",
        "source_url": "https://www.videolan.org/",
    },
    {
        "category": "6. Classic Media & Productivity",
        "pack_id": "media-utils",
        "filename": "npp.7.9.2.Installer.exe",
        "name": "Notepad++ 7.9.2 (Final Official Windows XP Build)",
        "version": "7.9.2 (Win32)",
        "os": "WinXP SP3 / Vista / 7+",
        "os_groups": ["winxp"],
        "icon": "exe.gif",
        "description": "Powerful tabbed text and source code editor with syntax highlighting — final official release with full Windows XP support.",
        "credit": "Don Ho & Notepad++ Contributors (GNU GPL)",
        "source_url": "https://notepad-plus-plus.org/",
    },
    # -----------------------------------------------------------------------
    # 7. 3D Benchmarks (Classic GPU / CPU Testing)
    # -----------------------------------------------------------------------
    {
        "category": "7. 3D Benchmarks (Classic GPU / CPU Testing)",
        "pack_id": "3d-benchmarks",
        "filename": "3DMark99Max.exe",
        "name": "Futuremark 3DMark99 MAX",
        "version": "99 MAX",
        "os": "Win95 / 98 / ME",
        "os_groups": ["win9x"],
        "icon": "exe.gif",
        "description": "Classic DirectX 6.1 GPU & CPU benchmark for Pentium II/III, Voodoo2/3, TNT2, and Rage 128 rigs.",
        "note": "FREEWARE KEY: Name: Futuremark  |  Key: 78TR2-8DBDU-BMXXS",
        "credit": "Futuremark / UL Solutions (Legacy Freeware — Archive.org)",
        "source_url": "https://benchmarks.ul.com/legacy",
    },
    {
        "category": "7. 3D Benchmarks (Classic GPU / CPU Testing)",
        "pack_id": "3d-benchmarks",
        "filename": "3DMark2000.exe",
        "name": "Futuremark 3DMark2000",
        "version": "2000 v1.1",
        "os": "Win98 / ME / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "exe.gif",
        "description": "Classic DirectX 7 Hardware T&L benchmark for GeForce 256/2, Radeon DDR, and Voodoo4/5 systems.",
        "note": "FREEWARE KEY: Name: Futuremark  |  Key: 6VZTY-SDZ75-KA9V7",
        "credit": "Futuremark / UL Solutions (Legacy Freeware — Archive.org)",
        "source_url": "https://benchmarks.ul.com/legacy",
    },
    {
        "category": "7. 3D Benchmarks (Classic GPU / CPU Testing)",
        "pack_id": "3d-benchmarks",
        "filename": "3DMark2001SE.exe",
        "name": "Futuremark 3DMark2001 SE",
        "version": "2001 SE (Build 330)",
        "os": "Win98 / ME / 2000 / XP",
        "os_groups": ["win9x", "winxp"],
        "icon": "exe.gif",
        "description": "Legendary DirectX 8.1 benchmark for GeForce 3/4/FX, Radeon 8500/9700/9800, Pentium 4, and Athlon XP builds.",
        "note": "FREEWARE KEY: 7QMF2-TSLJR-ESRDD-L3FJF",
        "credit": "Futuremark / UL Solutions (Legacy Freeware — Archive.org)",
        "source_url": "https://benchmarks.ul.com/legacy",
    },
    # -----------------------------------------------------------------------
    # 8. Classic Microsoft Plus! Add-On Packs (Archive.org ISOs)
    # -----------------------------------------------------------------------
    {
        "category": "8. Classic Microsoft Plus! Add-On Packs (Archive.org ISOs)",
        "pack_id": "archive-plus98",
        "filename": "PLUS98.ISO",
        "name": "Microsoft Plus! 98 (CD ISO)",
        "version": "98 Retail",
        "os": "Win98 / Win98 SE",
        "os_groups": ["win9x"],
        "icon": "disc.gif",
        "description": "Classic Windows 98 add-on with iconic desktop themes, Spider Solitaire, Lose Your Marbles, Microsoft Golf 98 Lite, and Compressed Folders. Mount with DAEMON Tools 3.47.",
        "note": "CD KEY: 111-1111111",
        "credit": "Microsoft Corporation (Pulled from Internet Archive)",
        "source_url": "https://archive.org/details/plus-98",
    },
    {
        "category": "8. Classic Microsoft Plus! Add-On Packs (Archive.org ISOs)",
        "pack_id": "archive-plusxp",
        "filename": "PlusXP.iso",
        "name": "Microsoft Plus! for Windows XP (CD ISO)",
        "version": "XP Retail",
        "os": "WinXP",
        "os_groups": ["winxp"],
        "icon": "disc.gif",
        "description": "Classic Windows XP add-on with Aquarium/Da Vinci/Nature/Space themes, 3D screensavers, HyperBowl, Labyrinth, Russian Square, and MP3 Audio Converter. Mount with DAEMON Tools 3.47.",
        "note": "CD KEY: Q93MT-334D4-T78M4-37W69-DB3JQ",
        "credit": "Microsoft Corporation (Pulled from Internet Archive)",
        "source_url": "https://archive.org/details/microsoft-plus-for-windows-xp",
    },
]

CREDITS_LIST = [
    ("Phil's Computer Lab", "Windows Service Packs archive (Unofficial Windows 98 SE SP 3.56 source)", "https://www.philscomputerlab.com/windows-service-packs.html"),
    ("Internet Archive (archive.org)", "Preservation hosting for DirectX, WinXP SP3, 3DMark, Winamp, IrfanView, ImgBurn, WinImage, VB6 & .NET archives", "https://archive.org/details/software"),
    ("Gape & PROBLEMCHYLD", "Unofficial Windows 98 Second Edition Service Pack 3.x (U98SESP3)", ""),
    ("Maximus-Decim & Win98 Community", "Native USB Mass Storage Driver for Windows 98 SE (NUSB 3.6e)", ""),
    ("Legacy Update Project", "Restored Windows Update & TLS root certificates for Win2000/XP/Vista/7", "https://legacyupdate.net/"),
    ("Feodor2 (MyPal 68/78)", "Modern SSE-compatible web browser for Windows XP SP3", "https://github.com/Feodor2/Mypal68"),
    ("abbodi1406", "Visual C++ Redistributable All-in-One (XP SP3 Edition)", "https://github.com/abbodi1406/vcredist"),
    ("Igor Pavlov / TightVNC / CPUID / VideoLAN / Notepad++ / Simon Tatham", "7-Zip 9.20, TightVNC 1.3.10, CPU-Z Vintage, VLC 2.2.8, Notepad++ 7.9.2, PuTTY 0.67", ""),
    ("Futuremark / UL Solutions", "3DMark99 MAX, 3DMark2000, and 3DMark2001 SE legacy freeware editions", "https://benchmarks.ul.com/legacy"),
    ("Topi Talvitie", "Browservice modern web rendering proxy (MIT License)", "https://github.com/ttalvitie/browservice"),
    ("mk6i & Contributors", "Open OSCAR Server for classic AIM & ICQ (MIT License)", "https://github.com/mk6i/open-oscar-server"),
    ("Peter Lowe & StevenBlack", "Curated Ad & Tracker Host Blocklists", "https://github.com/StevenBlack/hosts"),
    ("Microsoft / DT Soft / Nullsoft / AOL / Irfan Skiljan / LIGHTNING UK!", "Classic archived redistributables & utilities", ""),
]


def _normalize_dirs(essentials_dirs):
    if isinstance(essentials_dirs, (list, tuple)):
        return [os.path.abspath(d) for d in essentials_dirs if d]
    return [os.path.abspath(essentials_dirs)] if essentials_dirs else []


def get_available_essentials(essentials_dirs, os_filter="all"):
    """Return catalog entries enriched with live disk presence & file size across essentials dirs."""
    search_dirs = _normalize_dirs(essentials_dirs)
    os_filter = (os_filter or "all").lower()
    items = []
    for entry in ESSENTIALS_CATALOG:
        if os_filter in ("win9x", "winxp"):
            if os_filter not in (entry.get("os_groups") or []):
                continue
        found_path = ""
        size = 0
        for d in search_dirs:
            candidate = os.path.join(d, entry["filename"])
            if os.path.isfile(candidate):
                found_path = candidate
                size = os.path.getsize(candidate)
                break
        rec = dict(entry)
        rec["available"] = bool(found_path)
        rec["size"] = size
        rec["path"] = found_path
        items.append(rec)
    return items


def find_essential_file(essentials_dirs, filename):
    """Safely look up a cataloged essential file by exact filename across essentials dirs (no traversal)."""
    search_dirs = _normalize_dirs(essentials_dirs)
    for entry in ESSENTIALS_CATALOG:
        if entry["filename"] == filename:
            for d in search_dirs:
                fp = os.path.join(d, entry["filename"])
                if os.path.isfile(fp):
                    return fp, entry
    return None, None

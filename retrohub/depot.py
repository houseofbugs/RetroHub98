"""Curated Retro Essentials Depot catalog, metadata, and author/source credits."""

import os

ESSENTIALS_CATALOG = [
    # 1. First-Boot Drivers & System Updates
    {
        "category": "1. First-Boot Drivers & System Updates",
        "filename": "nusb36e.exe",
        "name": "NUSB 3.6e — Native USB Mass Storage Driver",
        "version": "3.6e (English)",
        "os": "Win98 SE",
        "icon": "exe.gif",
        "description": "Universal USB flash drive & external drive driver for Windows 98 SE. Install first so USB sticks work plug-and-play.",
        "note": "NOTE: Unofficial Windows 98 SE Service Pack 3.56 also includes a USB mass storage driver — DO NOT install both! Choose either standalone NUSB 3.6e OR the Service Pack's USB driver.",
        "credit": "Maximus-Decim & Windows 98 Community",
        "source_url": "",
    },
    {
        "category": "1. First-Boot Drivers & System Updates",
        "filename": "SMBUpdate.EXE",
        "name": "Microsoft Directory Services Client (DSClient / NTLMv2)",
        "version": "5.00.2920.0",
        "os": "Win95 / Win98",
        "icon": "exe.gif",
        "description": "Adds NTLMv2 SMB authentication so Windows 98 can map network drives on modern NAS, Samba, and Windows file servers.",
        "credit": "Microsoft Corporation (Windows 2000 CD Redistributable)",
        "source_url": "",
    },
    {
        "category": "1. First-Boot Drivers & System Updates",
        "filename": "Installer2.0.exe",
        "name": "Microsoft Windows Installer 2.0 Redistributable",
        "version": "2.0.2600.2",
        "os": "Win95 / 98 / ME",
        "icon": "exe.gif",
        "description": "Required runtime to install .MSI packages on Windows 95, 98, and ME.",
        "credit": "Microsoft Corporation",
        "source_url": "",
    },
    {
        "category": "1. First-Boot Drivers & System Updates",
        "filename": "unofficial_windows_98_second_edition_service_pack_3.56.exe",
        "name": "Unofficial Windows 98 SE Service Pack 3.56 (U98SESP3)",
        "version": "3.56",
        "os": "Win98 SE",
        "icon": "exe.gif",
        "description": "Comprehensive community rollup of official Windows 98 SE updates, stability fixes, 48-bit LBA support, and shell improvements.",
        "note": "NOTE: Includes its own USB mass storage driver option — if you already installed standalone NUSB 3.6e, DO NOT also install the Service Pack's USB driver (choose one or the other).",
        "credit": "Gape & PROBLEMCHYLD — Sourced from Phil's Computer Lab",
        "source_url": "https://www.philscomputerlab.com/windows-service-packs.html",
    },
    # 2. Internet, Browser & Chat
    {
        "category": "2. Internet, Browser & Chat",
        "filename": "IE6 SP1.zip",
        "name": "Internet Explorer 6 Service Pack 1 (Full Offline Installer)",
        "version": "6.0 SP1 (English)",
        "os": "Win98 / ME / NT4 / 2000",
        "icon": "zip.gif",
        "description": "Complete 80-CAB offline installer (extract and run ie6sp1en\\IE6SETUP.EXE). Upgrades IE 4/5 without needing Microsoft's retired servers.",
        "credit": "Microsoft Corporation (Archived Freeware)",
        "source_url": "",
    },
    {
        "category": "2. Internet, Browser & Chat",
        "filename": "aim596089.exe",
        "name": "AOL Instant Messenger (AIM) 5.9.6089",
        "version": "5.9.6089",
        "os": "Win95 – Win11",
        "icon": "aim.gif",
        "description": "Classic pre-Triton AIM client that connects right to RetroHub 98's built-in Open OSCAR Server. Runs on Windows 95 all the way to Windows 11!",
        "credit": "America Online (Archived Freeware)",
        "source_url": "",
    },
    # 3. Essential Vintage Utilities
    {
        "category": "3. Essential Vintage Utilities",
        "filename": "7z920.exe",
        "name": "7-Zip 9.20 (Classic Win9x Edition)",
        "version": "9.20",
        "os": "Win98 – WinXP+",
        "icon": "zip.gif",
        "description": "Fast, lightweight archive extractor/compressor supporting .ZIP, .7Z, .RAR, .CAB, .ISO, and .TAR on Windows 98 & XP.",
        "credit": "Igor Pavlov (GNU LGPL)",
        "source_url": "https://www.7-zip.org/",
    },
    {
        "category": "3. Essential Vintage Utilities",
        "filename": "daemon347.exe",
        "name": "DAEMON Tools 3.47",
        "version": "3.47",
        "os": "Win98 / ME / 2000 / XP",
        "icon": "disc.gif",
        "description": "Classic virtual CD/DVD-ROM drive mounter for loading .ISO and .BIN/.CUE software & game images without burning discs.",
        "credit": "DT Soft Ltd. (Classic Freeware)",
        "source_url": "",
    },
    {
        "category": "3. Essential Vintage Utilities",
        "filename": "tightvnc-1.3.10.exe",
        "name": "TightVNC 1.3.10 (Server & Viewer)",
        "version": "1.3.10",
        "os": "Win95 – WinXP",
        "icon": "computer.gif",
        "description": "Final TightVNC release supporting Windows 95/98/ME — remotely view and control your vintage PCs from any modern desktop on LAN.",
        "credit": "TightVNC Group (GNU GPL)",
        "source_url": "https://www.tightvnc.com/",
    },
]

CREDITS_LIST = [
    ("Phil's Computer Lab", "Windows Service Packs archive (Unofficial Windows 98 SE SP 3.56 source)", "https://www.philscomputerlab.com/windows-service-packs.html"),
    ("Gape & PROBLEMCHYLD", "Unofficial Windows 98 Second Edition Service Pack 3.x (U98SESP3)", ""),
    ("Maximus-Decim & Win98 Community", "Native USB Mass Storage Driver for Windows 98 SE (NUSB 3.6e)", ""),
    ("Igor Pavlov", "7-Zip 9.20 (GNU LGPL)", "https://www.7-zip.org/"),
    ("TightVNC Group", "TightVNC 1.3.10 (GNU GPL)", "https://www.tightvnc.com/"),
    ("Topi Talvitie", "Browservice modern web rendering proxy (MIT License)", "https://github.com/ttalvitie/browservice"),
    ("mk6i & Contributors", "Open OSCAR Server for classic AIM & ICQ (MIT License)", "https://github.com/mk6i/open-oscar-server"),
    ("Peter Lowe & StevenBlack", "Curated Ad & Tracker Host Blocklists", "https://github.com/StevenBlack/hosts"),
    ("DT Soft / America Online / Microsoft", "Classic archived redistributables (DAEMON Tools 3.47, AIM 5.9, IE6 SP1, DSClient, Windows Installer 2.0)", ""),
]


def get_available_essentials(essentials_dir):
    """Return catalog entries enriched with live disk presence & file size."""
    items = []
    for entry in ESSENTIALS_CATALOG:
        fp = os.path.join(essentials_dir, entry["filename"])
        exists = os.path.isfile(fp)
        size = os.path.getsize(fp) if exists else 0
        rec = dict(entry)
        rec["available"] = exists
        rec["size"] = size
        rec["path"] = fp
        items.append(rec)
    return items


def find_essential_file(essentials_dir, filename):
    """Safely look up a cataloged essential file by exact filename (no traversal)."""
    for entry in ESSENTIALS_CATALOG:
        if entry["filename"] == filename:
            fp = os.path.join(essentials_dir, entry["filename"])
            if os.path.isfile(fp):
                return fp, entry
    return None, None

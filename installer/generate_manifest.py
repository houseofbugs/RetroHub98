#!/usr/bin/env python3
"""Generate Digital Forge Systems latest.json & SHA256SUMS.txt update manifest for RetroHub 98."""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrohub import __version__
from retrohub.updater import detect_browservice_info


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def main():
    parser = argparse.ArgumentParser(description="Generate latest.json update manifest for RetroHub 98")
    parser.add_argument("--installer", required=True, help="Path to RetroHub98-Setup-*.exe")
    parser.add_argument("--version", default=__version__, help="Release version (default: retrohub.__version__)")
    parser.add_argument("--download-url", default="", help="Public download URL (default: GitHub Releases download URL)")
    parser.add_argument("--notes", default="", help="Release notes text")
    parser.add_argument("--browservice-exe", default=os.path.join(ROOT, "vendor", "browservice", "browservice.exe"))
    parser.add_argument("--out-dir", default=os.path.join(ROOT, "dist", "installer"))
    args = parser.parse_args()

    inst_path = os.path.abspath(args.installer)
    if not os.path.isfile(inst_path):
        print(f"Installer not found: {inst_path}", file=sys.stderr)
        sys.exit(1)

    fname = os.path.basename(inst_path)
    digest = sha256_file(inst_path)
    size_bytes = os.path.getsize(inst_path)
    bv_info = detect_browservice_info(args.browservice_exe)
    dl_url = args.download_url or f"https://github.com/houseofbugs/RetroHub98/releases/download/v{args.version}/{fname}"
    notes = args.notes or (
        f"RetroHub 98 v{args.version} (Digital Forge Systems) — "
        f"Bundles Browservice with Chromium {bv_info['chromium_version']} and Open OSCAR Server."
    )

    manifest = {
        "name": "RetroHub 98",
        "publisher": "Digital Forge Systems",
        "website": "https://dfsys.it",
        "version": args.version,
        "published_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "chromium_version": bv_info["chromium_version"],
        "cef_version": bv_info["cef_version"],
        "filename": fname,
        "download_url": dl_url,
        "size_bytes": size_bytes,
        "sha256": digest,
        "notes": notes,
    }

    os.makedirs(args.out_dir, exist_ok=True)
    manifest_path = os.path.join(args.out_dir, "latest.json")
    sums_path = os.path.join(args.out_dir, "SHA256SUMS.txt")

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    with open(sums_path, "w", encoding="ascii") as f:
        f.write(f"{digest}  {fname}\n")

    print(f"Generated {manifest_path}")
    print(f"Generated {sums_path}")
    print(f"  Version  : {args.version}")
    print(f"  Chromium : {bv_info['chromium_version']}")
    print(f"  SHA-256  : {digest}")


if __name__ == "__main__":
    main()

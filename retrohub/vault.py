"""CD-Key & Retro Cheat-Sheet Vault (LAN-readable, Admin-editable, backed up in vault.json)."""

import copy
import json
import os
import secrets
import threading
import time

DEFAULT_VAULT_ENTRIES = [
    {
        "id": "seed-3dmark99",
        "category": "Keys & Serials",
        "title": "Futuremark 3DMark99 MAX (Official Freeware Key)",
        "secret_value": "Name: Futuremark   Key: 78TR2-8DBDU-BMXXS",
        "notes": "Official UL Solutions legacy freeware key (Win95 / 98 / ME, DirectX 6.1).",
        "created": "Built-In",
    },
    {
        "id": "seed-3dmark2000",
        "category": "Keys & Serials",
        "title": "Futuremark 3DMark2000 (Official Freeware Key)",
        "secret_value": "Name: Futuremark   Key: 6VZTY-SDZ75-KA9V7",
        "notes": "Official UL Solutions legacy freeware key (Win98 / ME / 2000 / XP, DirectX 7).",
        "created": "Built-In",
    },
    {
        "id": "seed-3dmark2001se",
        "category": "Keys & Serials",
        "title": "Futuremark 3DMark2001 SE (Official Freeware Key)",
        "secret_value": "7QMF2-TSLJR-ESRDD-L3FJF",
        "notes": "Official UL Solutions legacy freeware key (Win98 / ME / 2000 / XP, DirectX 8.1).",
        "created": "Built-In",
    },
    {
        "id": "seed-plus98",
        "category": "Keys & Serials",
        "title": "Microsoft Plus! 98 (Archive.org CD Key)",
        "secret_value": "111-1111111",
        "notes": "Mount PLUS98.ISO with DAEMON Tools 3.47.",
        "created": "Built-In",
    },
    {
        "id": "seed-plusxp",
        "category": "Keys & Serials",
        "title": "Microsoft Plus! for Windows XP (Archive.org CD Key)",
        "secret_value": "Q93MT-334D4-T78M4-37W69-DB3JQ",
        "notes": "Mount PlusXP.iso with DAEMON Tools 3.47.",
        "created": "Built-In",
    },
    {
        "id": "seed-pm8",
        "category": "Keys & Serials",
        "title": "PowerQuest PartitionMagic 8.0",
        "secret_value": "PM800ENSP1-11111131",
        "notes": "Included in optional Archive.org Essentials Pack.",
        "created": "Built-In",
    },
    {
        "id": "seed-setblaster",
        "category": "DOS / Sound",
        "title": "Sound Blaster 16 / AWE32 AUTOEXEC.BAT",
        "secret_value": "SET BLASTER=A220 I5 D1 H5 P330 T6",
        "notes": "A=Port 220, I=IRQ 5, D=8-bit DMA 1, H=16-bit DMA 5, P=MIDI 330, T=Type 6 (SB16).",
        "created": "Built-In",
    },
    {
        "id": "seed-msdossys",
        "category": "Windows Tweaks",
        "title": "Windows 98 MSDOS.SYS Fast Boot / DOS Menu",
        "secret_value": "[Options]\nBootMulti=1\nBootGUI=1\nLogo=0",
        "notes": "Set Logo=0 to hide splash screen; BootGUI=0 boots straight to MS-DOS 7.1 (type WIN to start Windows).",
        "created": "Built-In",
    },
    {
        "id": "seed-smbmap",
        "category": "Windows Tweaks",
        "title": "Map LAN Share from Win98 / DOS Prompt",
        "secret_value": "NET USE Z: \\\\SERVER\\SHARE",
        "notes": "Install DSClient (SMBUpdate.EXE) from Essentials first if connecting Win98 to modern Windows/Samba.",
        "created": "Built-In",
    },
]

VAULT_CATEGORIES = ("Keys & Serials", "DOS / Sound", "Windows Tweaks", "My Keys")


class VaultStore:
    """Thread-safe persistent JSON locker for CD keys and retro hardware cheat sheets."""

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.Lock()
        self._path = os.path.join(config_store.state_dir, "vault.json")
        self._entries = []
        self.reload()

    def reload(self):
        with self._lock:
            if os.path.isfile(self._path):
                try:
                    with open(self._path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if isinstance(data, list):
                        self._entries = [e for e in data if isinstance(e, dict) and e.get("title")]
                        return
                except Exception:
                    pass
            self._entries = copy.deepcopy(DEFAULT_VAULT_ENTRIES)
            try:
                self._save_locked()
            except OSError:
                pass

    def _save_locked(self):
        os.makedirs(self.cfg.state_dir, exist_ok=True)
        tmp = self._path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._entries, f, indent=2)
        os.replace(tmp, self._path)

    def list_entries(self, category="all", query=""):
        with self._lock:
            items = copy.deepcopy(self._entries)
        cat = (category or "all").strip()
        q = (query or "").strip().lower()
        counts = {"all": len(items)}
        for c in VAULT_CATEGORIES:
            counts[c] = sum(1 for it in items if it.get("category") == c)
        if cat != "all" and cat in VAULT_CATEGORIES:
            items = [it for it in items if it.get("category") == cat]
        if q:
            items = [
                it for it in items
                if q in (it.get("title") or "").lower()
                or q in (it.get("secret_value") or "").lower()
                or q in (it.get("notes") or "").lower()
            ]
        return items, counts

    def add_entry(self, category, title, secret_value, notes=""):
        cat = (category or "My Keys").strip()
        if cat not in VAULT_CATEGORIES:
            cat = "My Keys"
        title = (title or "").strip()[:120]
        secret_value = (secret_value or "").strip()[:2000]
        notes = (notes or "").strip()[:500]
        if not title or not secret_value:
            return None
        entry = {
            "id": "v-" + secrets.token_hex(4),
            "category": cat,
            "title": title,
            "secret_value": secret_value,
            "notes": notes,
            "created": time.strftime("%Y-%m-%d"),
        }
        with self._lock:
            self._entries.insert(0, entry)
            self._save_locked()
        return entry

    def delete_entry(self, entry_id):
        with self._lock:
            before = len(self._entries)
            self._entries = [e for e in self._entries if e.get("id") != entry_id]
            if len(self._entries) != before:
                self._save_locked()
                return True
            return False

    def reset_defaults(self):
        with self._lock:
            self._entries = copy.deepcopy(DEFAULT_VAULT_ENTRIES)
            self._save_locked()

    def restore_missing_defaults(self):
        with self._lock:
            existing_ids = {e.get("id") for e in self._entries}
            existing_titles = {(e.get("title") or "").strip().lower() for e in self._entries}
            added = 0
            for d in DEFAULT_VAULT_ENTRIES:
                if d["id"] not in existing_ids and d["title"].strip().lower() not in existing_titles:
                    self._entries.append(copy.deepcopy(d))
                    existing_ids.add(d["id"])
                    existing_titles.add(d["title"].strip().lower())
                    added += 1
            if added:
                self._save_locked()
            return added

    def export_text(self):
        items, _ = self.list_entries()
        lines = [
            "============================================================",
            "  RetroHub 98 - CD-Key & Retro Cheat-Sheet Vault",
            "============================================================",
            "",
        ]
        for it in items:
            lines.append(f"[{it.get('category', 'Keys')}] {it.get('title', '')}")
            lines.append(f"  {it.get('secret_value', '')}")
            if it.get("notes"):
                lines.append(f"  Note: {it['notes']}")
            lines.append("")
        return "\r\n".join(lines).encode("utf-8")

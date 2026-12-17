"""Patch original AIM 5.9.6089 Wise installer (aim596089.exe) for Windows 11.

Patches aimapi.dll inside the embedded Wise archive so DllMain no longer
initializes/registers COM objects under the Windows loader lock, updates
wise0001.bin CRCs while preserving exact stream offsets, strips the
invalidated 2006 Authenticode signature, and updates the PE CheckSum.
"""

import argparse
import ctypes
import os
import re
import struct
import sys
import zlib
from ctypes import wintypes

EXPECTED_INPUT_SIZE = 8506408
SCRIPT_COMP_START = 0x6025
SCRIPT_COMP_END = 0x91F1
SCRIPT_ORIG_CRC = 0x6F742928
SCRIPT_ORIG_SIZE = 68008

AIMAPI_COMP_START = 0xCD5D1
AIMAPI_COMP_END = 0xD90C5
AIMAPI_ORIG_CRC = 0x409CE49A
AIMAPI_ORIG_SIZE = 114688

CERT_OFFSET = 0x81B600
CERT_SIZE = 0x1628


def pack_exact(data: bytes, target_len: int) -> bytes:
    """Recompress data to an exact raw-deflate byte length.

    Uses a single non-empty RFC 1951 stored block (m >= 1) followed by a
    raw deflate block so Wise's legacy inflate engine accepts it cleanly.
    """
    for lvl in range(9, 0, -1):
        for m in range(1, min(4096, len(data))):
            prefix = b"\x00" + struct.pack("<HH", m, (~m) & 0xFFFF) + data[:m]
            co = zlib.compressobj(lvl, zlib.DEFLATED, -15)
            rest = co.compress(data[m:]) + co.flush()
            if len(prefix) + len(rest) == target_len:
                out = prefix + rest
                dc = zlib.decompressobj(-15)
                dec = dc.decompress(out)
                assert dc.eof and dc.unused_data == b"" and dec == data
                return out
    raise RuntimeError(f"Failed to match exact deflate length {target_len}")


def compute_pe_checksum(buf: bytearray, cksum_off: int) -> int:
    """Compute the PE OptionalHeader CheckSum via imagehlp or pure-Python fallback."""
    struct.pack_into("<I", buf, cksum_off, 0)
    if sys.platform == "win32":
        imagehlp = ctypes.WinDLL("imagehlp", use_last_error=True)
        imagehlp.CheckSumMappedFile.argtypes = [
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            ctypes.POINTER(wintypes.DWORD),
        ]
        imagehlp.CheckSumMappedFile.restype = ctypes.c_void_p
        cbuf = (ctypes.c_ubyte * len(buf)).from_buffer(buf)
        hdr_sum = wintypes.DWORD()
        chk_sum = wintypes.DWORD()
        res = imagehlp.CheckSumMappedFile(
            ctypes.byref(cbuf), len(buf), ctypes.byref(hdr_sum), ctypes.byref(chk_sum)
        )
        assert res != 0, f"CheckSumMappedFile failed: {ctypes.get_last_error()}"
        return chk_sum.value

    total = 0
    padded = bytes(buf) + (b"\x00" if len(buf) % 2 else b"")
    for i in range(0, len(padded), 2):
        total += struct.unpack_from("<H", padded, i)[0]
        total = (total & 0xFFFF) + (total >> 16)
    total = (total & 0xFFFF) + (total >> 16)
    return (total + len(buf)) & 0xFFFFFFFF


def patch_installer(in_path: str, out_path: str) -> None:
    """Apply the Win11 aimapi.dll DllMain patch to aim596089.exe."""
    with open(in_path, "rb") as f:
        exe = bytearray(f.read())

    assert len(exe) == EXPECTED_INPUT_SIZE, (
        f"Unexpected input size {len(exe)} (expected {EXPECTED_INPUT_SIZE} for aim596089.exe)"
    )

    # 1. Extract and patch aimapi.dll (.text RVA == file offset == 0x1000)
    aimapi_comp = bytes(exe[AIMAPI_COMP_START:AIMAPI_COMP_END])
    assert struct.unpack_from("<I", exe, AIMAPI_COMP_END)[0] == AIMAPI_ORIG_CRC
    orig_aimapi = zlib.decompress(aimapi_comp, -15)
    assert len(orig_aimapi) == AIMAPI_ORIG_SIZE
    assert (zlib.crc32(orig_aimapi) & 0xFFFFFFFF) == AIMAPI_ORIG_CRC

    patched_aimapi = bytearray(orig_aimapi)
    assert patched_aimapi[0x6F91:0x6F9A] == bytes.fromhex("ff 75 08 e8 c2 fe ff ff 59")
    assert patched_aimapi[0x6FAE:0x6FB3] == bytes.fromhex("e8 6c e7 ff ff")
    patched_aimapi[0x6F91:0x6F9A] = b"\x90" * 9
    patched_aimapi[0x6FAE:0x6FB3] = b"\x90" * 5
    new_aimapi_crc = zlib.crc32(patched_aimapi) & 0xFFFFFFFF

    # 2. Extract and update wise0001.bin
    script_comp = bytes(exe[SCRIPT_COMP_START:SCRIPT_COMP_END])
    assert struct.unpack_from("<I", exe, SCRIPT_COMP_END)[0] == SCRIPT_ORIG_CRC
    orig_script = zlib.decompress(script_comp, -15)
    assert len(orig_script) == SCRIPT_ORIG_SIZE
    assert (zlib.crc32(orig_script) & 0xFFFFFFFF) == SCRIPT_ORIG_CRC

    matches = [
        m.start()
        for m in re.finditer(rb"%MAINDIR%\\aimapi\.dll", orig_script)
        if struct.unpack_from("<I", orig_script, m.start() - 4)[0] == AIMAPI_ORIG_CRC
    ]
    assert len(matches) == 1, f"Expected 1 file record match, got {matches}"
    patched_script = bytearray(orig_script)
    struct.pack_into("<I", patched_script, matches[0] - 4, new_aimapi_crc)
    new_script_crc = zlib.crc32(patched_script) & 0xFFFFFFFF

    # 3. Recompress to exact original slot lengths and write in place
    comp_aimapi = pack_exact(bytes(patched_aimapi), AIMAPI_COMP_END - AIMAPI_COMP_START)
    comp_script = pack_exact(bytes(patched_script), SCRIPT_COMP_END - SCRIPT_COMP_START)

    exe[SCRIPT_COMP_START:SCRIPT_COMP_END] = comp_script
    struct.pack_into("<I", exe, SCRIPT_COMP_END, new_script_crc)
    exe[AIMAPI_COMP_START:AIMAPI_COMP_END] = comp_aimapi
    struct.pack_into("<I", exe, AIMAPI_COMP_END, new_aimapi_crc)

    # 4. Strip invalidated 2006 Authenticode certificate and update PE CheckSum
    pe_off = struct.unpack_from("<I", exe, 0x3C)[0]
    sec_dir_off = pe_off + 24 + 96 + 32
    assert struct.unpack_from("<II", exe, sec_dir_off) == (CERT_OFFSET, CERT_SIZE)
    struct.pack_into("<II", exe, sec_dir_off, 0, 0)
    del exe[CERT_OFFSET:]

    cksum_off = pe_off + 24 + 64
    chk_sum = compute_pe_checksum(exe, cksum_off)
    struct.pack_into("<I", exe, cksum_off, chk_sum)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(exe)

    print(
        f"Patched {out_path} ({len(exe):,} bytes): "
        f"aimapi CRC=0x{new_aimapi_crc:08x}, script CRC=0x{new_script_crc:08x}, "
        f"PE CheckSum=0x{chk_sum:08x}"
    )


def main() -> None:
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    default_out = os.path.join(root_dir, "dist", "aim596089_patched.exe")

    parser = argparse.ArgumentParser(description="Patch aim596089.exe for Windows 11 compatibility.")
    parser.add_argument("--input", required=True, help="Path to original aim596089.exe (8,506,408 bytes)")
    parser.add_argument("--output", default=default_out, help="Output path for patched installer")
    args = parser.parse_args()

    patch_installer(args.input, args.output)


if __name__ == "__main__":
    main()

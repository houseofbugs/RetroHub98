"""Pack the 32-bit Win95-compatible wrapper stub and patched AIM installer into one EXE."""

import argparse
import ctypes
import os
import struct
import sys
from ctypes import wintypes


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


def pack_wrapper(stub_path: str, payload_path: str, out_path: str) -> None:
    """Append payload + AIMOSCR1 trailer to wrapper stub and update PE CheckSum."""
    with open(stub_path, "rb") as f:
        stub = bytearray(f.read())
    with open(payload_path, "rb") as f:
        payload = f.read()

    rem = len(stub) % 512
    if rem:
        stub.extend(b"\x00" * (512 - rem))

    payload_offset = len(stub)
    payload_size = len(payload)
    trailer = b"AIMOSCR1" + struct.pack("<II", payload_offset, payload_size)

    out = bytearray(stub)
    out.extend(payload)
    out.extend(trailer)

    pe_off = struct.unpack_from("<I", out, 0x3C)[0]
    cksum_off = pe_off + 24 + 64
    chk_sum = compute_pe_checksum(out, cksum_off)
    struct.pack_into("<I", out, cksum_off, chk_sum)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(out)

    print(
        f"Packed {out_path}: total={len(out):,} bytes, "
        f"payload_offset=0x{payload_offset:x}, payload_size={payload_size:,}, "
        f"CheckSum=0x{chk_sum:08x}"
    )


def main() -> None:
    src_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(src_dir)

    parser = argparse.ArgumentParser(description="Pack wrapper stub + patched AIM installer.")
    parser.add_argument("--stub", default=os.path.join(src_dir, "wrapper_stub.exe"))
    parser.add_argument("--payload", default=os.path.join(root_dir, "dist", "aim596089_patched.exe"))
    parser.add_argument("--output", default=os.path.join(root_dir, "dist", "aim596089_oscar_setup.exe"))
    args = parser.parse_args()

    pack_wrapper(args.stub, args.payload, args.output)


if __name__ == "__main__":
    main()

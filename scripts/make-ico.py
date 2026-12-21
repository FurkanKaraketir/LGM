"""Pack square PNGs (16.png ... 256.png from make-app-icons.swift) into a Windows .ico.

Usage: python3 scripts/make-ico.py <square-png-dir> <out.ico>
"""
import struct
import sys
from pathlib import Path

SIZES = [16, 24, 32, 48, 64, 128, 256]


def main(src: Path, out: Path) -> None:
    images = [(size, (src / f"{size}.png").read_bytes()) for size in SIZES]
    header = struct.pack("<HHH", 0, 1, len(images))  # reserved, type 1 = icon, count
    offset = len(header) + 16 * len(images)
    entries, blobs = b"", b""
    for size, data in images:
        dim = 0 if size == 256 else size  # 0 means 256 in the directory entry
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        blobs += data
        offset += len(data)
    out.write_bytes(header + entries + blobs)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))

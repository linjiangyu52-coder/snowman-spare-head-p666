#!/usr/bin/env python3
"""He Packed a Spare.

Entry for make.fun's "One Image: A Snowman Waiting in Line for Hot
Coffee" bounty. The picture (entry.jpg, 1024x1024) shows a snowman
patiently queuing in a warm cafe, carrying a spare snowball head
under one twig arm just in case the hot coffee melts the first one,
a melt puddle and wet footprints trailing behind him while the
barista hands a steaming red cup to the customer at the front.

Running this program validates the picture against the bounty gate
(a whole JPEG, exactly 1024x1024, at most 1 MiB) using only the
standard library, then writes it to /output/entry.png.
"""

import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = HERE / "entry.jpg"
TARGET = pathlib.Path("/output/entry.png")
MAX_BYTES = 1_048_576  # 1 MiB gate cap
EXPECTED = (1024, 1024)

# JPEG start-of-frame markers that carry the image dimensions.
SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from a JPEG byte string.

    Walks the marker segments after the SOI marker until a
    start-of-frame segment is found. Raises ValueError on anything
    that is not a well-formed JPEG header.
    """
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("not a JPEG (missing SOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"expected marker at offset {pos}")
        marker = data[pos + 1]
        if marker in SOF_MARKERS:
            # Segment: length(2) precision(1) height(2) width(2).
            height, width = struct.unpack_from(">HH", data, pos + 5)
            return width, height
        if marker == 0xD9:  # EOI before any frame: no picture.
            break
        seg_len = struct.unpack_from(">H", data, pos + 2)[0]
        if seg_len < 2:
            raise ValueError(f"bad segment length at offset {pos}")
        pos += 2 + seg_len
    raise ValueError("no start-of-frame segment found")


def validate(data: bytes) -> None:
    """Raise ValueError unless data passes the bounty gate."""
    if not data:
        raise ValueError("picture is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(f"picture is {len(data)} bytes, over the 1 MiB cap")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("picture is truncated (missing EOI marker)")
    size = jpeg_dimensions(data)
    if size != EXPECTED:
        raise ValueError(f"picture is {size[0]}x{size[1]}, expected 1024x1024")


def main() -> int:
    if not SOURCE.is_file():
        print(f"missing picture: {SOURCE}", file=sys.stderr)
        return 1
    data = SOURCE.read_bytes()
    try:
        validate(data)
    except ValueError as err:
        print(f"gate check failed: {err}", file=sys.stderr)
        return 1
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    tmp = TARGET.with_suffix(".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, TARGET)  # atomic: never leave a half-written entry
    print(f"wrote {TARGET} ({len(data)} bytes, 1024x1024 JPEG)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

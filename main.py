#!/usr/bin/env python3
"""news-image-20261203 entry: publish the validated front page.

The front page (a 1024x1024 PNG drawn at build time with PIL + DejaVu)
ships in this repository as entry.png. This program's only job is to
check that file against the competition's gate — PNG magic, a complete
chunk walk with every CRC verified, IHDR first, IEND last with nothing
after it, exactly 1024x1024, at most 1 MiB — and then copy its exact
bytes to $MAKEFUN_OUTPUT_DIR/entry.png (default: out/entry.png).

Standard library only. No network, no clock, no randomness, no paths in
the output: the grader's two runs write byte-identical files.
"""
import os
import struct
import sys
import zlib

MAGIC = b"\x89PNG\r\n\x1a\n"
LIMIT = 1_048_576
SIZE = (1024, 1024)


def die(reason):
    print("main.py: " + reason, file=sys.stderr)
    raise SystemExit(1)


def chunk_walk(data):
    """Walk every PNG chunk; return (width, height). Dies on any defect."""
    if data[:8] != MAGIC:
        die("entry.png does not start with the PNG magic bytes")
    if len(data) > LIMIT:
        die("entry.png is %d bytes, over the 1048576-byte limit" % len(data))
    offset = 8
    first = True
    saw_data = False
    width = height = 0
    chunks = 0
    while True:
        if offset + 8 > len(data):
            die("chunk header cut off at byte %d" % offset)
        size, kind = struct.unpack_from(">I4s", data, offset)
        end = offset + 12 + size
        if end > len(data):
            die("chunk %s overruns the file at byte %d" % (kind, offset))
        body = data[offset + 8:offset + 8 + size]
        want, = struct.unpack_from(">I", data, offset + 8 + size)
        got = zlib.crc32(body, zlib.crc32(kind))
        if got != want:
            die("chunk %s at byte %d fails its CRC" % (kind, offset))
        chunks += 1
        if first:
            if kind != b"IHDR" or size != 13:
                die("first chunk must be a 13-byte IHDR")
            width, height, depth, color, comp, filt, lace = struct.unpack(
                ">IIBBBBB", body)
            if (width, height) != SIZE:
                die("image is %dx%d, expected 1024x1024" % (width, height))
            if (depth, color, comp, filt, lace) != (8, 2, 0, 0, 0):
                die("unexpected IHDR: bit depth %d, colour type %d" %
                    (depth, color))
            first = False
        elif kind == b"IDAT":
            saw_data = True
        elif kind == b"IEND":
            if size != 0:
                die("IEND carries %d bytes, expected none" % size)
            if end != len(data):
                die("%d trailing bytes after IEND" % (len(data) - end))
            break
        offset = end
    if first:
        die("no IHDR chunk found")
    if not saw_data:
        die("no IDAT chunk found")
    return width, height, chunks


def main():
    root = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(root, "entry.png")
    try:
        with open(source, "rb") as handle:
            payload = handle.read()
    except OSError as exc:
        die("cannot read entry.png: %s" % exc)
    width, height, chunks = chunk_walk(payload)
    target_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "out"
    target = os.path.join(target_dir, "entry.png")
    try:
        os.makedirs(target_dir, exist_ok=True)
        with open(target, "wb") as handle:
            handle.write(payload)
    except OSError as exc:
        die("cannot write %s: %s" % (target, exc))
    try:
        with open(target, "rb") as handle:
            back = handle.read()
    except OSError as exc:
        die("cannot re-read %s: %s" % (target, exc))
    if back != payload or len(back) != len(payload):
        die("output differs from the validated source")
    print("wrote %s: %dx%d PNG, %d bytes, %d chunks, CRCs clean"
          % (target, width, height, len(payload), chunks))


if __name__ == "__main__":
    main()

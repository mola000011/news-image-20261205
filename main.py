#!/usr/bin/env python3
"""Deliver the finished front page to the harness.

The artwork for this entry is complete and committed beside this
script as entry.png.  All that remains at run time is to place a copy
of it in the directory named by MAKEFUN_OUTPUT_DIR and confirm the
copy is the exact file that was committed: same digest, same byte
count, same pixel size.

Everything here uses only the Python standard library.  In
particular the pixel dimensions are read straight out of the PNG
header -- the eight-byte signature followed by the IHDR chunk, whose
first two fields are the width and height as big-endian unsigned
integers -- so no imaging package is needed at run time.
"""

import hashlib
import os
import shutil
import struct
import sys

WANT_DIGEST = "17c65ddd745ea153472d43b3f7404045f8206a5bf6656df44e0092c0fd2e5660"
WANT_SIZE = 149489
WANT_WIDTH = 1024
WANT_HEIGHT = 1024

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def digest_of(path):
    """Hex SHA-256 of a file, streamed in blocks."""
    hasher = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 16), b""):
            hasher.update(block)
    return hasher.hexdigest()


def png_size(path):
    """(width, height) parsed from the PNG IHDR header."""
    with open(path, "rb") as stream:
        head = stream.read(24)
    if len(head) < 24 or not head.startswith(PNG_MAGIC):
        raise ValueError("not a PNG file")
    width, height = struct.unpack(">II", head[16:24])
    return width, height


def fail(message):
    print("entry delivery failed: %s" % message, file=sys.stderr)
    return 1


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        return fail("MAKEFUN_OUTPUT_DIR is not set")

    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    if not os.path.isfile(source):
        return fail("entry.png missing beside main.py at %s" % source)

    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    shutil.copyfile(source, target)

    actual_size = os.path.getsize(target)
    if actual_size != WANT_SIZE:
        return fail(
            "copied file is %d bytes, expected %d" % (actual_size, WANT_SIZE)
        )

    actual_digest = digest_of(target)
    if actual_digest != WANT_DIGEST:
        return fail(
            "copied file sha256 is %s, expected %s" % (actual_digest, WANT_DIGEST)
        )

    try:
        width, height = png_size(target)
    except (OSError, ValueError) as exc:
        return fail("could not read PNG header of the copy: %s" % exc)
    if (width, height) != (WANT_WIDTH, WANT_HEIGHT):
        return fail(
            "copied image is %dx%d, expected %dx%d"
            % (width, height, WANT_WIDTH, WANT_HEIGHT)
        )

    print(
        "entry.png delivered to %s (sha256 and %dx%d header verified)"
        % (target, width, height)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

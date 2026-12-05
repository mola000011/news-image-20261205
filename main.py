#!/usr/bin/env python3.13
"""Entrypoint for the news-image-20261205 entry.

The artwork for this entry is already finished and sits next to this
file as entry.png, so the job here is deliberately small: hand that
file over to the harness by copying it into whichever directory the
MAKEFUN_OUTPUT_DIR environment variable names, then prove the copy
arrived intact.  Proof means three checks against the values recorded
when the entry was built -- the SHA-256 digest, the exact byte size,
and the pixel dimensions.  Any mismatch is a hard failure.
"""

import hashlib
import os
import shutil
import sys
from pathlib import Path

# Fingerprint of the committed entry.png.  These are facts about the
# finished artwork, not knobs to tune: if the delivered file disagrees
# with any of them, something went wrong on the way and we say so.
RECORDED_SHA256 = "17c65ddd745ea153472d43b3f7404045f8206a5bf6656df44e0092c0fd2e5660"
RECORDED_BYTES = 149489
RECORDED_DIMENSIONS = (1024, 1024)


def sha256_of(path):
    """Stream a file through SHA-256 and return the hex digest."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def collect_problems(delivered):
    """Return a list of ways `delivered` differs from the recording."""
    problems = []

    size_on_disk = delivered.stat().st_size
    if size_on_disk != RECORDED_BYTES:
        problems.append(
            "byte size is %d, expected %d" % (size_on_disk, RECORDED_BYTES)
        )

    digest = sha256_of(delivered)
    if digest != RECORDED_SHA256:
        problems.append("sha256 is %s, expected %s" % (digest, RECORDED_SHA256))

    # Imported lazily so a missing PIL only hurts when we actually
    # reach the dimension check, and the earlier failures still print.
    from PIL import Image

    with Image.open(delivered) as picture:
        if picture.size != RECORDED_DIMENSIONS:
            problems.append(
                "dimensions are %r, expected %r"
                % (picture.size, RECORDED_DIMENSIONS)
            )

    return problems


def run():
    destination_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not destination_dir:
        print("error: MAKEFUN_OUTPUT_DIR is not set", file=sys.stderr)
        return 1

    target_dir = Path(destination_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    source = Path(__file__).resolve().parent / "entry.png"
    if not source.is_file():
        print("error: source image not found at %s" % source, file=sys.stderr)
        return 1

    destination = target_dir / "entry.png"
    shutil.copyfile(source, destination)

    problems = collect_problems(destination)
    if problems:
        for problem in problems:
            print("error: delivered entry.png failed check: %s" % problem,
                  file=sys.stderr)
        return 1

    print("entry.png copied to %s and verified against its recording"
          % destination)
    return 0


if __name__ == "__main__":
    sys.exit(run())

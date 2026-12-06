#!/usr/bin/env python3
"""Entry point for the news-image-20261205 bounty.

The grader's Python 3.13 image has no Pillow, so this program is stdlib
only: it copies the pre-rendered front page (entry.png, built at build
time by generator.py) to /output/entry.png and verifies its SHA-256.
The shipped entry.png is the revised v2 front page: corrected 5 December
leads, WHY IT MATTERS lines, and the date-check box listing the 4 December
stories that were left out.
"""
import hashlib
import os
import shutil
import sys

EXPECTED_SHA256 = "60b61ca462cce6912b7735e3845ad56cce5b0bd7cd8feed59d0d7355eddea435"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")

    with open(src, "rb") as fh:
        data = fh.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        print("entry.png sha256 mismatch: got %s, expected %s"
              % (digest, EXPECTED_SHA256), file=sys.stderr)
        return 1
    with open(dst, "wb") as fh:
        fh.write(data)
    with open(dst, "rb") as fh:
        written = hashlib.sha256(fh.read()).hexdigest()
    if written != EXPECTED_SHA256:
        print("copied file failed verification: %s" % written,
              file=sys.stderr)
        return 1
    print("wrote %s (%d bytes, sha256 %s)" % (dst, len(data), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())

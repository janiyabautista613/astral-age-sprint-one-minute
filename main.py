# SPDX-License-Identifier: MIT
"""Entry program for make.fun — Astral Age Sprint.

Copies the pre-rendered keyframes sheet (keyframes.jpg, made from video.mp4
with the exact ffmpeg commands in the competition rules) to the grader's
output directory and prints its path. Standard library only.
"""

import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    src = os.path.join(here, "keyframes.jpg")
    shutil.copyfile(src, out)
    print(out)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""SenseCube camera snapshot (Camera Module 3 Wide, IMX708).

Takes one still and saves it as ~/sensecube/photos/YYYY-MM-DD/HHMMSS.jpg.
Run by sensecube-photo.timer. Raw frames are already upright with the cube
standing in place (checked 2026-12-02, accelerometer y = -0.99 g), so no
rotation is applied.
"""
import os
import subprocess
import sys
from datetime import datetime

BASE = os.path.expanduser("~/sensecube/photos")


def main():
    now = datetime.now()
    day = os.path.join(BASE, now.strftime("%Y-%m-%d"))
    os.makedirs(day, exist_ok=True)
    tmp = os.path.join(day, ".capture.jpg")             # hidden until complete, so the sync skips it
    out = os.path.join(day, now.strftime("%H%M%S.jpg"))
    r = subprocess.run(["rpicam-still", "-n", "-t", "2000", "--width", "2304",
                        "--height", "1296", "-q", "88", "-o", tmp],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-500:], file=sys.stderr)
        sys.exit(1)
    os.replace(tmp, out)
    print(out)


if __name__ == "__main__":
    main()

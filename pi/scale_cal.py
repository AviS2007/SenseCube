#!/usr/bin/env python3
"""Calibrate the Qwiic Scale (NAU7802 on mux ch4).

Stop the logger first:  sudo systemctl stop sensecube-logger
  python scale_cal.py zero           scale empty: record the zero
  python scale_cal.py span 500       known 500 g on the scale: record counts/gram
  python scale_cal.py check          print the current weight in grams
Results go to scale_cal.json next to this script; the logger reads it at start.
"""
import json
import os
import statistics
import sys
import time

from adafruit_extended_bus import ExtendedI2C
from cedargrove_nau7802 import NAU7802

CAL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scale_cal.json")


def setup_scale(i2c):
    """Same setup the logger uses. Only the chip's internal offset is
    calibrated; the zero comes from scale_cal.json, so a load sitting on the
    scale at boot is not silently tared away."""
    n = NAU7802(i2c, address=0x2A, active_channels=1)
    n.ldo_voltage = "2V4"
    n.enable(True)
    n.calibrate("INTERNAL")
    return n


def read_raw(n):
    t0 = time.monotonic()
    while not n.available() and time.monotonic() - t0 < 0.5:
        time.sleep(0.01)
    return n.read()


def average(n, count=20):
    for _ in range(3):  # discard settling samples
        read_raw(n)
    vals = [read_raw(n) for _ in range(count)]
    return statistics.mean(vals), statistics.stdev(vals)


def load_cal():
    try:
        with open(CAL_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("zero", "span", "check"):
        sys.exit(__doc__)
    bus = int(os.path.basename(os.readlink(
        "/sys/bus/i2c/devices/1-0070/channel-4")).split("-")[1])
    n = setup_scale(ExtendedI2C(bus))
    cal = load_cal()
    mean, sd = average(n)
    print(f"raw average {mean:.0f}  (noise sd {sd:.0f} counts)")

    if sys.argv[1] == "zero":
        cal["zero"] = mean
    elif sys.argv[1] == "span":
        if "zero" not in cal:
            sys.exit("Run 'zero' first, with the scale empty.")
        grams = float(sys.argv[2])
        cal["counts_per_gram"] = (mean - cal["zero"]) / grams
        cal["span_grams"] = grams
        print(f"{cal['counts_per_gram']:.2f} counts per gram, "
              f"noise is about {sd / abs(cal['counts_per_gram']):.2f} g")
    else:
        if "counts_per_gram" not in cal:
            sys.exit("Not calibrated yet.")
        print(f"weight {(mean - cal['zero']) / cal['counts_per_gram']:.1f} g")
        return
    cal["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(CAL_FILE, "w") as f:
        json.dump(cal, f, indent=2)
    print(f"saved {CAL_FILE}: {cal}")


if __name__ == "__main__":
    main()

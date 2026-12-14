#!/usr/bin/env python3
"""SenseCube v3 bring-up check.

Scans every I2C bus (main, the 8 mux channels, software bus 3), reads the
ADXL355 ID over SPI, and lists the microphones and camera. Prints OK / MISSING
for each expected device, plus any unexpected addresses.

Run on the Pi:  python3 sensecube_check.py
Needs: sudo apt install -y i2c-tools python3-spidev alsa-utils
"""
import os
import re
import subprocess

# Devices expected on the main bus (I2C1): the mux itself and the lid chain.
MAIN = {0x70: "PCA9548 mux", 0x53: "LTR390", 0x10: "VEML7700", 0x39: "AS7341"}

# Devices expected behind each mux channel.
CHANNELS = {
    0: {0x47: "BMP581", 0x18: "MLX90393"},
    1: {0x77: "BME688", 0x44: "SHT45"},
    2: {0x33: "MLX90640 (not fitted)"},
    3: {0x2A: "C4001 radar"},
    4: {0x2A: "NAU7802 (pod)"},
    5: {0x5A: "STHS34PF80"},
    6: {0x48: "TMP117", 0x74: "H2 sensor"},
    7: {0x61: "EZO-DO", 0x63: "EZO-pH", 0x64: "EZO-EC", 0x66: "EZO-RTD"},
}

# Software I2C bus 3 (GPIO23/24).
BUS3 = {0x67: "MCP9601", 0x6B: "SEN66"}

# Channels you have not wired yet: reported as SKIPPED instead of MISSING.
# ch2: MLX90640 never fitted. ch7: Atlas EZOs answer on I2C only once switched from UART mode.
NOT_WIRED = {2}


def scan(bus):
    """Return the set of addresses that answer on /dev/i2c-<bus>."""
    try:
        out = subprocess.run(["i2cdetect", "-y", str(bus)],
                             capture_output=True, text=True, timeout=20).stdout
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        print(f"  i2cdetect failed on bus {bus}: {e}")
        return None
    found = set()
    for line in out.splitlines()[1:]:
        row, _, cells = line.partition(":")
        if not cells:
            continue
        base = int(row, 16)
        for i, cell in enumerate(cells.split()):
            if cell == "UU" or re.fullmatch(r"[0-9a-f]{2}", cell):
                found.add(base + i)
    return found


def report(title, expected, found, ignore=(), skipped=False):
    print(f"\n{title}")
    if found is None:
        print("  bus not available (check config.txt and reboot)")
        return
    for addr, name in expected.items():
        if addr in found:
            state = "OK"
        else:
            state = "SKIPPED" if skipped else "MISSING"
        print(f"  0x{addr:02X}  {name:<18} {state}")
    extra = sorted(found - set(expected) - set(ignore))
    if extra:
        print("  unexpected: " + ", ".join(f"0x{a:02X}" for a in extra))


def mux_buses():
    """Map mux channel number -> Linux bus number, from the i2c-mux driver."""
    base = "/sys/bus/i2c/devices/1-0070"
    buses = {}
    for ch in range(8):
        link = os.path.join(base, f"channel-{ch}")
        if os.path.islink(link):
            buses[ch] = int(os.path.basename(os.readlink(link)).split("-")[1])
    return buses


def check_adxl355():
    print("\nSPI0 CE0")
    try:
        import spidev
    except ImportError:
        print("  python3-spidev not installed")
        return
    try:
        spi = spidev.SpiDev()
        spi.open(0, 0)
        spi.max_speed_hz = 1_000_000
        spi.mode = 0
        # Read registers 0x00-0x02: command byte is (reg << 1) | 1.
        ids = spi.xfer2([0x01, 0, 0, 0])[1:]
        spi.close()
    except OSError as e:
        print(f"  SPI not available ({e}); is dtparam=spi=on set?")
        return
    ok = ids == [0xAD, 0x1D, 0xED]
    print(f"  ADXL355            {'OK' if ok else 'MISSING'}  "
          f"(read {' '.join(f'{b:02X}' for b in ids)}, want AD 1D ED)")


def run_show(title, cmd):
    print(f"\n{title}")
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        text = (out.stdout + out.stderr).strip()
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        text = f"{cmd[0]} failed: {e}"
    print("  " + (text.replace("\n", "\n  ") if text else "(nothing)"))


def main():
    report("Main bus (i2c-1)", MAIN, scan(1))

    buses = mux_buses()
    if not buses:
        print("\nMux channels: none found. Check that the mux shows as 0x70 / UU "
              "on bus 1 and that dtoverlay=i2c-mux,pca9548,addr=0x70 is set.")
    for ch in range(8):
        if ch not in buses:
            continue
        report(f"Mux ch{ch} (i2c-{buses[ch]})", CHANNELS[ch], scan(buses[ch]),
               ignore=MAIN, skipped=ch in NOT_WIRED)

    report("Software bus (i2c-3)", BUS3, scan(3))
    check_adxl355()
    run_show("Microphones (arecord -l)", ["arecord", "-l"])
    run_show("Camera (unplugged for now)", ["rpicam-hello", "--list-cameras"])


if __name__ == "__main__":
    main()

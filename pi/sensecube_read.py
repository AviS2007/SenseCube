#!/usr/bin/env python3
"""SenseCube v3 live readings.

Reads every connected sensor once per cycle and prints a block of values.
Each sensor is set up and read on its own, so one bad sensor never stops the
rest; its line just shows the error.

Run on the Pi:
    cd ~/sensecube && . venv/bin/activate
    python sensecube_read.py                 # print every 2 s
    python sensecube_read.py --once          # one reading, then exit
    python sensecube_read.py --csv log.csv   # also append rows to a CSV
    python sensecube_read.py --csv-dir data  # one CSV per day (what the service uses)

Boot service: sensecube-logger.service (journalctl -u sensecube-logger -f).
"""
import argparse
import csv
import math
import os
import time
from datetime import datetime

from adafruit_extended_bus import ExtendedI2C
from smbus2 import SMBus


# ---------------------------------------------------------------- buses
def mux_bus(channel):
    """Linux bus number for a PCA9548 channel (created by the i2c-mux overlay)."""
    link = f"/sys/bus/i2c/devices/1-0070/channel-{channel}"
    return int(os.path.basename(os.readlink(link)).split("-")[1])


# ---------------------------------------------------------------- DFRobot C4001 radar (raw registers)
class C4001:
    """DFRobot SEN0610 in I2C mode, presence (default) mode.
    Registers from DFRobot's own driver (src/DFRobot_C4001.cpp): 0x00 status,
    0x01 control, 0x02 control 1 (0x5C = save params), 0x10 result,
    0x20 trigger sensitivity (0-9), 0x21 hold sensitivity (0-9),
    0x25.. min / max / trigger range in cm (uint16 LE; max 240-2000).

    Factory settings (read 2026-12-03): range 60-600 cm, trigger 5, hold 7,
    hold time 15 s. In the lab that gave 'present' almost all night while the
    IR sensor saw nobody, so the range and sensitivity are cut to TUNING and
    re-applied here whenever the radar holds anything else."""

    # trigger sensitivity, hold sensitivity, min cm, max cm, trigger cm
    TUNING = (3, 4, 60, 240, 240)

    def __init__(self, bus, addr=0x2A):
        self.bus, self.addr = SMBus(bus), addr
        trig, keep, lo, hi, tr = self.TUNING
        d = self.bus.read_i2c_block_data(addr, 0x20, 11)
        have = (d[0], d[1], d[5] | d[6] << 8, d[7] | d[8] << 8, d[9] | d[10] << 8)
        if have != self.TUNING:
            for reg, data in ((0x20, [trig]), (0x21, [keep]),
                              (0x25, [lo & 255, lo >> 8, hi & 255, hi >> 8, tr & 255, tr >> 8])):
                self.bus.write_i2c_block_data(addr, reg, data)
                self.bus.write_i2c_block_data(addr, 0x02, [0x5C])   # save params
                time.sleep(0.6)
        status = self.bus.read_i2c_block_data(addr, 0x00, 1)[0]
        if not status & 0x01:                       # not running: start it
            self.bus.write_i2c_block_data(addr, 0x01, [0x55])
            time.sleep(0.2)

    def read(self):
        present = self.bus.read_i2c_block_data(self.addr, 0x10, 1)[0] & 0x01
        return {"radar_presence": int(present)}


# ---------------------------------------------------------------- MLX90393 magnetometer (raw commands)
class MLX90393:
    """Melexis MLX90393 via its command set. The Adafruit driver loops forever
    on Linux (it treats status byte 0, which means 'no error', as 'not ready'),
    so this uses the datasheet commands directly at the power-on defaults
    (GAIN_SEL 7, RES 0): 0.150 uT/LSB on X/Y, 0.242 uT/LSB on Z."""

    SM_XYZ, RM_XYZ, EXIT, RESET = 0x3E, 0x4E, 0x80, 0xF0

    def __init__(self, bus, addr=0x18):
        self.bus, self.addr = SMBus(bus), addr
        self._cmd(self.EXIT, 1)
        time.sleep(0.01)
        self._cmd(self.RESET, 1)
        time.sleep(0.02)

    def _cmd(self, code, rxlen):
        from smbus2 import i2c_msg
        w, r = i2c_msg.write(self.addr, [code]), i2c_msg.read(self.addr, rxlen)
        self.bus.i2c_rdwr(w, r)
        return list(r)

    def read(self):
        st = self._cmd(self.SM_XYZ, 1)[0]
        if st & 0x10:
            raise IOError(f"start error, status 0x{st:02X}")
        time.sleep(0.05)
        d = self._cmd(self.RM_XYZ, 7)

        def s16(hi, lo):
            v = (hi << 8) | lo
            return v - 65536 if v > 32767 else v
        x, y, z = s16(d[1], d[2]), s16(d[3], d[4]), s16(d[5], d[6])
        return {"mag_x_uT": round(x * 0.150, 1), "mag_y_uT": round(y * 0.150, 1),
                "mag_z_uT": round(z * 0.242, 1)}


# ---------------------------------------------------------------- DFRobot SEN0473 H2 sensor (raw frames)
class GasSensor:
    """DFRobot multi-gas protocol: 9-byte command frames written to / read
    from register 0. Put in passive mode so it answers only when asked."""

    TYPES = {0x06: "H2", 0x05: "O2", 0x04: "CO"}

    def __init__(self, bus, addr=0x74):
        self.bus, self.addr = SMBus(bus), addr
        self._cmd(0x78, 0x04)                       # passive (request/response) mode

    @staticmethod
    def _checksum(frame):
        return ((~sum(frame[1:8])) & 0xFF) + 1 & 0xFF

    def _cmd(self, code, arg=0, tries=4):
        """Send one frame and return the reply. The board's microcontroller
        sometimes NAKs while busy, so retry a few times before giving up."""
        frame = [0xFF, 0x01, code, arg, 0, 0, 0, 0, 0]
        frame[8] = self._checksum(frame)
        err = None
        for _ in range(tries):
            try:
                self.bus.write_i2c_block_data(self.addr, 0, frame)
                time.sleep(0.1)
                reply = self.bus.read_i2c_block_data(self.addr, 0, 9)
                if self._checksum(reply) == reply[8]:
                    return reply
                err = IOError("bad checksum")
            except OSError as e:
                err = e
            time.sleep(0.15)
        raise err

    def read(self):
        r = self._cmd(0x86)
        if r[2] == 0xFF and r[3] == 0xFF:           # 65535 = no valid value (seen 9-10 Dec)
            raise IOError("H2 board sent an invalid value")
        ppm = (r[2] << 8) + r[3]
        ppm *= {1: 0.1, 2: 0.01}.get(r[5], 1)
        t = self._cmd(0x87)
        v = ((t[2] << 8) + t[3]) / 1024.0 * 3
        rth = v * 10000 / (3 - v)
        temp = 1 / (1 / 298.15 + math.log(rth / 10000) / 3380.13) - 273.15
        return {"H2_ppm": round(ppm, 2), "gas_board_C": round(temp, 1),
                "gas_type": self.TYPES.get(r[4], f"0x{r[4]:02X}")}


# ---------------------------------------------------------------- Atlas EZO circuits (I2C mode, mux ch7)
class AtlasEZO:
    """The four Atlas EZO circuits behind the passive hub on mux ch7.
    Send 'R' to all four, wait once (DO/pH/EC/RTD need <= 900 ms), then read
    each reply: byte 0 is the status (1 = ok), then an ASCII value. With no
    probe fitted the values are placeholders (RTD reports -1023)."""

    UNITS = (("DO", 0x61, "do_mgL"), ("pH", 0x63, "pH"),
             ("EC", 0x64, "ec_uScm"), ("RTD", 0x66, "rtd_C"))

    def __init__(self, bus):
        self.bus = SMBus(bus)
        # 2026-12-10: set up if ANY circuit answers (DO and EC dropped off the
        # bus); each one is tried on every read, so a re-plugged one comes back.
        ok = 0
        for _, a, _ in self.UNITS:
            try:
                self.bus.read_byte(a)
                ok += 1
            except OSError:
                pass
        if not ok:
            raise OSError(5, "no Atlas circuit answers")

    def read(self):
        from smbus2 import i2c_msg
        sent = []
        for _, a, col in self.UNITS:
            try:
                self.bus.i2c_rdwr(i2c_msg.write(a, b"R"))
                sent.append((a, col))
            except OSError:
                pass                                # circuit missing: column stays empty
        if not sent:
            raise OSError(5, "no Atlas circuit answers")
        time.sleep(1.0)
        out = {col: None for _, _, col in self.UNITS}
        for a, col in sent:
            m = i2c_msg.read(a, 32)
            try:
                self.bus.i2c_rdwr(m)
            except OSError:
                continue
            r = bytes(m)
            val = None
            if r[0] == 1:
                txt = r[1:].split(b"\x00")[0].decode(errors="replace").split(",")[0]
                try:
                    val = float(txt)
                except ValueError:
                    val = None
                if col == "rtd_C" and val is not None and val <= -1023:
                    val = None                      # Atlas "no probe" value
            out[col] = val
        return out


# ---------------------------------------------------------------- I2S microphones (sound level)
class MicLevel:
    """Both SPH0645 mics, read continuously by arecord in a background thread.
    Each read returns the sound level (dBFS, mean removed) of each mic since
    the previous read. Notes from the 2026-12-02 bring-up:
    - The first ~7 s after capture starts is garbage, so 8 s are discarded.
    - The left mic's SEL is tied to 3V, which puts it in the RIGHT I2S slot
      (ALSA ch1); the right mic is in ch0. Swapped here, not in hardware.
    - SPH0645 data is 18 bits, left-justified in 32-bit words."""

    RATE, SKIP_S, DECIM = 48000, 8, 4
    # dB SPL = dBFS + SPL_OFFSET. Datasheet sensitivity: -26 dBFS at 94 dB SPL
    # (1 kHz), where 0 dBFS is a full-scale SINE. dbfs here is RMS against the
    # peak, which reads 3 dB lower for the same sine, so 94 + 26 + 3 = 123.
    # Unweighted (not dBA), nominal sensitivity (+/-1 dB part to part).
    SPL_OFFSET = 123.0

    def __init__(self, device="plughw:0"):
        import threading
        self.device = device
        self.lock = threading.Lock()
        self.acc = {0: [0, 0.0, 0.0], 1: [0, 0.0, 0.0]}   # n, sum, sum of squares
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        import subprocess
        from array import array
        frame_bytes = 8 * self.DECIM * 1024                # 1024 decimated frames per chunk
        while True:
            p = subprocess.Popen(["arecord", "-q", "-D", self.device, "-c", "2",
                                  "-r", str(self.RATE), "-f", "S32_LE", "-t", "raw"],
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            skip = self.RATE * 8 * self.SKIP_S
            while True:
                buf = p.stdout.read(frame_bytes)
                if not buf or len(buf) < frame_bytes:
                    break
                if skip > 0:
                    skip -= len(buf)
                    continue
                a = array("i", buf)
                with self.lock:
                    for ch in (0, 1):
                        xs = a[ch::2 * self.DECIM]
                        st = self.acc[ch]
                        for v in xs:
                            v >>= 14
                            st[0] += 1
                            st[1] += v
                            st[2] += v * v
            p.kill()
            time.sleep(2)                              # arecord died: restart it

    def read(self):
        with self.lock:
            snap = {ch: list(v) for ch, v in self.acc.items()}
            for v in self.acc.values():
                v[0], v[1], v[2] = 0, 0.0, 0.0
        out = {}
        for ch, side in ((1, "left"), (0, "right")):
            n, s, ss = snap[ch]
            if n < 100:
                out[f"mic_{side}_dbfs"] = out[f"mic_{side}_dbspl"] = None  # start-up skip
                continue
            var = max(ss / n - (s / n) ** 2, 1e-9)
            dbfs = 20 * math.log10(math.sqrt(var) / 131072)   # RMS vs peak full scale
            out[f"mic_{side}_dbfs"] = round(dbfs, 1)
            out[f"mic_{side}_dbspl"] = round(dbfs + self.SPL_OFFSET, 1)
        return out


# ---------------------------------------------------------------- Sensirion SEN66 air quality (raw commands)
class SEN66:
    """SEN66 on software I2C bus 3 (0x6B). 16-bit commands; every 2-byte word
    read back carries a CRC-8 (poly 0x31, init 0xFF). Start continuous
    measurement (0x0021), then read measured values (0x0300): 9 words =
    PM1, PM2.5, PM4, PM10 (/10 ug/m3), RH (/100 %), T (/200 C), VOC index (/10),
    NOx index (/10), CO2 (ppm). 0xFFFF / 0x7FFF mean 'not ready yet'
    (CO2 for the first few seconds, NOx for its first ~10 s)."""

    def __init__(self, bus=3, addr=0x6B):
        self.bus, self.addr = SMBus(bus), addr
        try:
            self._cmd(0x0104)                       # stop, in case it is still measuring
            time.sleep(1.4)
        except OSError:
            pass
        self._cmd(0x0021)                           # start continuous measurement
        time.sleep(0.1)

    @staticmethod
    def _crc(two):
        c = 0xFF
        for b in two:
            c ^= b
            for _ in range(8):
                c = ((c << 1) ^ 0x31) & 0xFF if c & 0x80 else (c << 1) & 0xFF
        return c

    def _cmd(self, code, nwords=0, wait=0.02):
        from smbus2 import i2c_msg
        self.bus.i2c_rdwr(i2c_msg.write(self.addr, [code >> 8, code & 0xFF]))
        if not nwords:
            return []
        time.sleep(wait)
        m = i2c_msg.read(self.addr, 3 * nwords)
        self.bus.i2c_rdwr(m)
        r, words = bytes(m), []
        for i in range(0, len(r), 3):
            if self._crc(r[i:i + 2]) != r[i + 2]:
                raise IOError("SEN66 CRC mismatch")
            words.append((r[i] << 8) | r[i + 1])
        return words

    def read(self):
        w = self._cmd(0x0300, 9)

        def u(v, scale):                            # unsigned, 0xFFFF = unknown
            return None if v == 0xFFFF else round(v / scale, 1)

        def s(v, scale):                            # signed, 0x7FFF = unknown
            if v == 0x7FFF:
                return None
            return round((v - 65536 if v > 32767 else v) / scale, 2)
        return {"pm1_ugm3": u(w[0], 10), "pm25_ugm3": u(w[1], 10),
                "pm4_ugm3": u(w[2], 10), "pm10_ugm3": u(w[3], 10),
                "sen66_RH": s(w[4], 100), "sen66_C": s(w[5], 200),
                "voc_index": s(w[6], 10), "nox_index": s(w[7], 10),
                "co2_ppm": None if w[8] == 0xFFFF else w[8]}


class ADXL355:
    """ADXL355 accelerometer on SPI0 CE0. Default range is +/-2 g (3.9 ug/LSB)."""

    def __init__(self, bus=0, cs=0):
        import spidev
        self.spi = spidev.SpiDev()
        self.spi.open(bus, cs)
        self.spi.max_speed_hz = 1_000_000
        self.spi.mode = 0
        ids = self._read(0x00, 3)
        if ids != [0xAD, 0x1D, 0xED]:
            raise OSError(f"ADXL355 ID read {ids}, want AD 1D ED")
        self.spi.xfer2([0x2D << 1, 0x00])  # POWER_CTL: leave standby, measure
        time.sleep(0.1)

    def _read(self, reg, n):
        return self.spi.xfer2([(reg << 1) | 1] + [0] * n)[1:]

    def read(self):
        b = self._read(0x08, 9)  # XDATA3..ZDATA1
        g = []
        for i in range(3):
            v = (b[3 * i] << 12) | (b[3 * i + 1] << 4) | (b[3 * i + 2] >> 4)
            if v & 0x80000:
                v -= 1 << 20
            g.append(round(v / 256000, 5))
        t = self._read(0x06, 2)
        temp = 25 + (((t[0] & 0x0F) << 8 | t[1]) - 1885) / -9.05
        return {"accel_x_g": g[0], "accel_y_g": g[1], "accel_z_g": g[2],
                "accel_C": round(temp, 1)}


# Every CSV column, in order. A sensor that fails leaves its cells empty.
COLUMNS = [
    "time", "uv_index", "ltr_lux", "lux",
    "415nm", "445nm", "480nm", "515nm", "555nm", "590nm", "630nm", "680nm", "clear", "nir",
    "bmp_C", "bmp_hPa", "mag_x_uT", "mag_y_uT", "mag_z_uT",
    "bme_C", "bme_RH", "bme_hPa", "gas_ohm", "sht_C", "sht_RH",
    "radar_presence", "scale_raw", "scale_g",
    "ir_ambient_C", "ir_presence", "ir_motion", "ir_person",
    "tmp117_C", "H2_ppm", "gas_board_C", "gas_type",
    "thermocouple_C", "tc_cold_junction_C",
    "accel_x_g", "accel_y_g", "accel_z_g", "accel_C",
    "do_mgL", "pH", "ec_uScm", "rtd_C",
    "mic_left_dbfs", "mic_right_dbfs", "mic_left_dbspl", "mic_right_dbspl",
    "pm1_ugm3", "pm25_ugm3", "pm4_ugm3", "pm10_ugm3",
    "sen66_C", "sen66_RH", "voc_index", "nox_index", "co2_ppm",
]


# ---------------------------------------------------------------- sensor table
def build_sensors():
    """Return a list of (name, setup_fn, read_fn). setup runs once, read each cycle."""
    main = ExtendedI2C(1)
    # Looked up when a sensor is set up, not here: if the mux is missing at
    # start (loose C02 plug), the logger still runs with the sensors that work
    # and picks the rest up when the mux comes back (see the retry in main()).
    class _Lazy:
        def __init__(self, make):
            self.make, self.cache = make, {}

        def __getitem__(self, c):
            n = mux_bus(c)                          # raises while the mux is missing
            if self.cache.get(c, (None,))[0] != n:
                self.cache[c] = (n, self.make(n))
            return self.cache[c][1]
    ch = _Lazy(lambda n: n)
    i2c = _Lazy(ExtendedI2C)
    s = []

    def add(name, setup, read):
        s.append((name, setup, read))

    # Lid (main bus)
    import adafruit_ltr390, adafruit_veml7700, adafruit_as7341

    def ltr_read(d):
        # 2026-12-15: the driver accepts the "data ready" flag left over from
        # the light reading, so it can return before the UV conversion (~33 ms)
        # has finished. Switch to UV, let conversions complete, then read.
        d._mode = adafruit_ltr390.UV
        time.sleep(0.15)
        return {"uv_index": round(d.uvi, 2), "ltr_lux": round(d.lux, 1)}
    add("LTR390", lambda: adafruit_ltr390.LTR390(main), ltr_read)
    add("VEML7700", lambda: adafruit_veml7700.VEML7700(main),
        lambda d: {"lux": round(d.lux, 1)})
    add("AS7341", lambda: adafruit_as7341.AS7341(main),
        lambda d: dict(zip(["415nm", "445nm", "480nm", "515nm", "555nm",
                            "590nm", "630nm", "680nm"], d.all_channels),
                       clear=d.channel_clear, nir=d.channel_nir))

    # ch0: BMP580 + MLX90393
    import adafruit_bmp5xx
    add("BMP580", lambda: adafruit_bmp5xx.BMP5XX.over_i2c(i2c[0], 0x47),
        lambda d: {"bmp_C": round(d.temperature, 2), "bmp_hPa": round(d.pressure, 2)})
    add("MLX90393", lambda: MLX90393(ch[0]), lambda d: d.read())

    # ch1: BME688 + SHT45
    import adafruit_bme680, adafruit_sht4x
    def bme_read(d):
        vals = {"bme_C": round(d.temperature, 2), "bme_RH": round(d.relative_humidity, 1),
                "bme_hPa": round(d.pressure, 2)}
        gas = d.gas
        # The driver ignores the sensor's own flags. gas_r_lsb is 0x2D on the
        # BME688 (variant 1) and 0x2B on the BME680: bit 5 = gas valid,
        # bit 4 = heater stable. While either is clear the value is stale, so
        # leave the cell empty instead of logging it.
        flags = d._read_byte(0x2D if d._chip_variant == 0x01 else 0x2B)
        vals["gas_ohm"] = gas if (flags & 0x30) == 0x30 else None
        return vals
    add("BME688", lambda: adafruit_bme680.Adafruit_BME680_I2C(i2c[1], address=0x77),
        bme_read)
    add("SHT45", lambda: adafruit_sht4x.SHT4x(i2c[1]),
        lambda d: dict(zip(["sht_C", "sht_RH"], (round(v, 2) for v in d.measurements))))

    # ch3: C4001 radar
    add("C4001", lambda: C4001(ch[3]), lambda d: d.read())

    # ch4: Qwiic Scale (NAU7802), AVDD 2.7 V per the design
    # Zero and counts/gram come from scale_cal.json (written by scale_cal.py),
    # so the scale is not re-tared at every boot.
    import scale_cal

    def nau_read(n):
        # If the pod's power dips, the chip resets: it stops converting and no
        # longer powers the load cell, but still answers on the bus. Then no
        # sample ever becomes ready. Set it up again and leave this row empty.
        t0 = time.monotonic()
        while not n.available() and time.monotonic() - t0 < 0.5:
            time.sleep(0.01)
        if not n.available():
            # Full driver init again: only that turns the cell supply (AVDDS)
            # and the gain of 128 back on.
            n.__init__(i2c[4], address=0x2A, active_channels=1)
            n.ldo_voltage = "2V4"
            n.enable(True)
            n.calibrate("INTERNAL")
            print("NAU7802     chip had reset: set up again", flush=True)
            return {"scale_raw": None, "scale_g": None}
        raw = n.read()
        cal = scale_cal.load_cal()
        grams = None
        if "zero" in cal and cal.get("counts_per_gram"):
            grams = round((raw - cal["zero"]) / cal["counts_per_gram"], 3)
        return {"scale_raw": raw, "scale_g": grams}
    nau_setup = lambda: scale_cal.setup_scale(i2c[4])
    # 2026-12-10: the scale board (NAU7802) is faulty. Any access to mux ch4
    # makes the next reads on ch5 and ch6 fail (tested: 25/25 -> 0/25), which
    # blanked IR, TMP117, H2 and Atlas from 9 Dec 01:00. Left out until the
    # board is replaced; scale_raw / scale_g stay in the CSV, empty.
    # add("NAU7802", nau_setup, nau_read)

    # ch5: STHS34PF80 IR presence
    import adafruit_sths34pf80
    add("STHS34PF80", lambda: adafruit_sths34pf80.STHS34PF80(i2c[5]),
        lambda d: {"ir_ambient_C": round(d.ambient_temperature, 2),
                   "ir_presence": d.presence_value, "ir_motion": d.motion_value,
                   "ir_person": int(bool(d.presence))})

    # ch6: TMP117 + H2
    import adafruit_tmp117
    add("TMP117", lambda: adafruit_tmp117.TMP117(i2c[6]),
        lambda d: {"tmp117_C": round(d.temperature, 3)})
    add("H2", lambda: GasSensor(ch[6]), lambda d: d.read())

    # Software bus 3: MCP9601 thermocouple amp (type-K probe)
    def mcp_setup():
        import adafruit_mcp9600
        return adafruit_mcp9600.MCP9600(ExtendedI2C(3), address=0x67, tctype="K")
    add("MCP9601", mcp_setup,
        lambda d: {"thermocouple_C": round(d.temperature, 2),
                   "tc_cold_junction_C": round(d.ambient_temperature, 2)})

    # Software bus 3: SEN66 air quality (PM, CO2, VOC, NOx, T, RH)
    add("SEN66", SEN66, lambda d: d.read())

    # SPI0 CE0: ADXL355 accelerometer
    add("ADXL355", ADXL355, lambda d: d.read())

    # ch7: Atlas EZO DO / pH / EC / RTD behind the passive hub
    add("Atlas EZO", lambda: AtlasEZO(mux_bus(7)), lambda d: d.read())

    # I2S: both mics, sound level since the last cycle
    add("Mics", MicLevel, lambda d: d.read())
    return s


# ---------------------------------------------------------------- main loop
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="one reading, then exit")
    ap.add_argument("--interval", type=float, default=2.0, help="seconds between readings")
    ap.add_argument("--csv", help="append readings to this CSV file")
    ap.add_argument("--csv-dir", help="append readings to one CSV per day in this folder")
    args = ap.parse_args()

    devices = []
    for name, setup, read in build_sensors():
        try:
            devices.append([name, setup(), read, setup])
        except Exception as e:                       # noqa: BLE001
            print(f"{name:<11} SETUP FAILED: {e}")
            devices.append([name, None, read, setup])
    last_retry = time.monotonic()

    writer, fh, header = None, None, None
    while True:
        row = {"time": datetime.now().isoformat(timespec="seconds")}
        print(f"\n--- {row['time']} ---")
        # Once a minute, try again to set up anything that is missing. First
        # re-attach the mux if it has dropped off (needs root; ignored if not).
        if time.monotonic() - last_retry > 60 and any(d[1] is None for d in devices):
            last_retry = time.monotonic()
            if not os.path.exists("/sys/bus/i2c/devices/1-0070/channel-0"):
                try:
                    with open("/sys/bus/i2c/drivers/pca954x/bind", "w") as f:
                        f.write("1-0070")
                except OSError:
                    pass
            for d in devices:
                if d[1] is None:
                    try:
                        d[1] = d[3]()
                        print(f"{d[0]:<11} set up on retry")
                    except Exception:                # noqa: BLE001
                        pass
        for name, dev, read, _ in devices:
            if dev is None:
                print(f"{name:<11} (not set up)")
                continue
            try:
                vals = read(dev)
                row.update(vals)
                print(f"{name:<11} " + "  ".join(f"{k}={v}" for k, v in vals.items()))
            except Exception as e:                   # noqa: BLE001
                print(f"{name:<11} READ ERROR: {e}")

        path = args.csv
        if args.csv_dir:
            os.makedirs(args.csv_dir, exist_ok=True)
            path = os.path.join(args.csv_dir, row["time"][:10] + ".csv")
        if path:
            if writer is None or fh.name != path:     # first row, or a new day
                if fh:
                    fh.close()
                fresh = True
                if os.path.exists(path) and os.path.getsize(path):
                    with open(path, newline="") as f:
                        fresh = next(csv.reader(f), None) != COLUMNS
                    if fresh:                          # older column layout: set it aside
                        os.rename(path, path[:-4] + time.strftime("-old-%H%M%S.csv"))
                fh = open(path, "a", newline="")
                writer = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
                if fresh:
                    writer.writeheader()
            writer.writerow(row)
            fh.flush()

        if args.once:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass

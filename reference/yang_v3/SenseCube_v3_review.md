# SenseCube v3 buildability review (2026-11-02)

Method: ran `occ/run_v3.py`, re-checked the harness per solid, compared models with the Eagle files. Scripts are in `scratchpad/rv/`; line numbers refer to `occ/design_v3.py`.

## Blocker

**1. The clean interference result is an artefact.**
- `run_v3.py:14` skips harness-vs-harness pairs, hiding 27 (about 10 real, e.g. C15 through the J5 plug).
- `kern_occ.common_vol()` returns 0.0 on `_pipe_compound` cables: a test box gives 0.0 against the compound and 11.4 mm³ against its member solids.
- A per-solid re-check finds 9 real clashes: C03 and C02 through 12 mm standoffs (19.6 and 11.9 mm³), C08 through the Pi PCB edge and the unmodelled GPIO solder tails, C05 into P01, C17 through the MLX90640, C16 through P11, C02R through U1.

**2. The sourcing files buy a different build.**
- `tower_A.json` has no Pi Zero 2 W.
- Row 22 is the rejected Adafruit 5626, with no BOB-16784.
- Row 19 is the MCP9600 (4101), not the MCP9601 (5165).
- Parts v3 no longer uses are still listed: the SEN6x breakout, Digilent 240-109, XH-6 headers, 5625 hubs and 8× 4397.

**3. C05 (SPI bundle) has no assembly order.**
- The Dupont end must mate on the ADXL355 before P02 closes the nose bay. The other end is soldered to the bonnet (625–632) with only 30 mm of slack, and the bonnet cannot pass the riser.
- **Fix:** add a 0.1″ header on the bonnet, or ≥80 mm more length.

## Should fix

**4. SEN66 feed is out of spec.**
- The datasheet needs VDD ≥3.1525 V including ≤30 mV ripple, with 300–350 mA peaks, and cable ≥AWG26 and ≤50 cm. U1 is 3.3 V ±4% (3.168 V worst case).
- C03+C04 (0.3–0.5 m of 28 AWG, 6 contacts ≤20 mΩ) is about 0.25 Ω, so peaks dip about 90 mV to 3.08 V. JST-SH takes only ≤AWG28, so no Qwiic splice can meet AWG26.
- **Fix:** run a separate 24–26 AWG VDD/GND pair from U1. Otherwise fine: 3.3 V supply and logic, ≤100 kHz, no clock stretching.

**5. Pull-ups exceed the sink limit.**
- Main bus alone: Pi 1.8 k ∥ mux JP4 4.7 k ∥ lid boards (10 k, 4.7 k, 10 k) = 847 Ω. That is 3.4 mA at 0.4 V, over the TCA9548A's 3 mA minimum.
- The mux's per-channel 4.7 k resistors are hard-wired; opening ch2 or ch4 (SparkFun 2.2 k) gives ≤541 Ω, ≥5.4 mA.
- **Fix:** cut mux JP4 and the SparkFun 2.2 k jumpers (MLX90640 JP1, Qwiic Scale I2C). That gives 2.8 mA on the main bus and at most 4.0 mA per channel. The Adafruit boards here have no pull-up jumper (their SJ pads set addresses), so measure VOL on ch0, ch1 and ch6.

**6. EZO.** Cards ship in UART mode, and one left in UART drives SDA push-pull and jams ch7, so send `I2C,<addr>` to each on the bench first. Atlas allows 100–400 kHz, so never slow I2C1 below 100 kHz. The splice (719–728) has 10 mm of slack per drop in a 13.8 mm pocket; add about 40 mm per drop and pre-assemble.

**7. Protection.** F1 (MF-R250, 5 A trip) can never trip on the 3 A PSU. Meanwhile the pod branch (500 mm of 28 AWG, 1 A contacts, an unprotected U3V16F12 under a water pan) shares 3V3S with every sensor. Add a 0.5 A PTC on ch4, and mark the Pi's PWR micro-USB "do not use".

**8. Cable excess and bends are not modelled.**
- About 0.7 m of spare Qwiic has nowhere to go (C12 +142 mm, C18 +143 mm, C11 +86 mm sitting 0.2 mm above the cards), plus 77 mm of FFC. Use 200 mm for C12 and 300 mm for C18.
- The clipped fillet (line 91) gives bend radii of 0.24–0.5 mm (C20, C03, C22). A 2.2 mm Qwiic needs about 3–4× its OD.

**9. Taste cards.** The SMA jacks protrude 5.8 mm into closed Ø10 holes (285, 292) but the comb allows 2 mm of travel (281), so cards go in tilted, and nothing resists probe-cable pull. Add bulkhead SMA adapters.

**10. Pod.**
- The Rev P needs 10–12 V at about 40 mA; its 3.3 V-scaled outputs suit the ADS1115.
- The U3V16F12 can reach 12.48 V (±4%), above the Rev P's 12 V warning. Boost draw sags the pod rail 50–75 mV, so set NAU7802 AVDD to 3.0 V.
- The BOOST model (line 172) is wrong: Pololu lists 13.1×8.1 mm, no holes.

## Minor

- **Addresses:** no conflicts, but NAU7802 and C4001 are both 0x2A, so never open ch3 and ch4 together. Set the C4001's I2C/address DIP switches (on its back) before fitting; its current is unpublished.
- **GPIO:** no conflicts. Set i2c-gpio `bus=3` and `i2c_gpio_delay_us=5`; the default is only "~100 kHz".
- **Clock stretching:** the MCP9601 is correctly on i2c-gpio (hardware stretching is broken before the Pi 5). Scope the C4001 and gas board.
- **ADXL355 PMDZ:** pins 1–6 (CS, MOSI, MISO, SCLK, GND, VDD) and DRDY on pin 10 match the wire list. ADI gives only "approximately 2.5 × 2.5 cm", so the header position (line 261) is unverified.
- **SPH0645:** SEL wiring is correct. P03 has no mic bosses.
- **Lid:** each board has an always-on green LED about 10 mm from its sensor, and the AS7341's white LED is 7.4 mm away. Mask them.
- **MLX90393:** the foot magnets give 60–310 µT at the chip (dipole estimate, assuming Br 1.45 T). Calibrate after assembly.
- **FFC:** modelled 12 mm wide; PiShop lists 16 mm.
- **Missing parts (add Canadian rows):** magnets, M3 rods and acorn nuts, about 30 boss screws, 12 mm standoffs, Dupont housing and contacts, solder sleeves, tape and adhesive, PTFE discs, membranes, gaskets.
- **Rails:** 3V3S about 0.45 A typical / 0.75 A peak; 5 V about 1.0 / 1.6 A. Within ratings.

## Sources

[SEN6x datasheet v1.0](/mnt/user-data/uploads/SDL1_Platform_Views/SenseCube/vendor/sen6x_datasheet.pdf) ·
[Pi GPIO](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html) ·
[Pi power](https://github.com/raspberrypi/documentation/blob/master/documentation/asciidoc/computers/raspberry-pi/power-supplies.adoc) ·
[Pi I2C whitepaper](https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-010076-WP-2-Using%20I2C%20on%20Raspberry%20Pi%20SBCs.pdf) ·
[overlay README](https://raw.githubusercontent.com/raspberrypi/firmware/master/boot/overlays/README) ·
[TCA9548A](https://www.ti.com/lit/ds/symlink/tca9548a.pdf) ·
[JST SH](https://www.jst-mfg.com/product/pdf/eng/eSH.pdf) ·
[D24V22F3](https://www.pololu.com/product/2857) ·
[U3V16F12](https://www.pololu.com/product/4945) ·
[ISCCB-2](https://files.atlas-scientific.com/electrically-isolated-ezo-carrier-board.pdf) ·
[EZO-pH](https://files.atlas-scientific.com/pH_EZO_Datasheet.pdf) ·
[EZO-EC](https://atlas-scientific.com/files/EC_EZO_Datasheet.pdf) ·
[EZO UART default](https://github.com/OpenAgInitiative/openag_pfc2/issues/21) ·
[ADXL355 PMDZ](https://wiki.analog.com/resources/eval/user-guides/circuits-from-the-lab/eval-adxl355-pmdz) ·
[C4001](https://wiki.dfrobot.com/sen0610/docs/20950) ·
[SEN0473](https://core-electronics.com.au/gravity-h2-sensor-calibrated-i2c-uart.html.plain.md) ·
[Rev P](https://moderndevice.com/products/wind-sensor-rev-p) ·
[Rev P reseller](https://www.digitalsmarties.net/products/wind-sensor-rev-p) ·
[Adafruit 3421](https://www.adafruit.com/product/3421) ·
[Qwiic Scale](https://learn.sparkfun.com/tutorials/qwiic-scale-hookup-guide/all) ·
[MCP9600 stretching](https://forum.beagleboard.org/t/beaglebone-black-mcp9600-thermocouple-temperature-convertor-i2c-clock-stretching-issue/1591) ·
Eagle files in `/tmp/ghtest`.

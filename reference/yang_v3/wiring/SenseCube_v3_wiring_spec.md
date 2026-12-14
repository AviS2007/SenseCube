# SenseCube v3 wiring specification

Date: 2026-11-02. Every cable is listed with lengths, cuts and checks in `SenseCube_v3_cable_schedule.csv`; the block diagram is `fig_v3_wiring.png`. Revision v3.1 (after the independent review). Cable IDs (C01–C24, C04P, C05a/b, P01–P05) match the Fusion/OCC model and the schedule.

## 1. Power

| Rail | Source | Feeds | Typical | Peak |
|---|---|---|---|---|
| 5 V | Raspberry Pi 15 W USB-C supply → Adafruit 4090 breakout → C01 → bonnet J1 → F1 (PTC, 2.5 A hold) → C1 (470 µF) | Pi Zero 2 W through header pins 2 and 4; U1 input | ~0.75 A | ~1.5 A |
| 3V3S | U1 Pololu D24V22F3 (3.3 V, 2.6 A buck) on the bonnet | The mux and every Qwiic/Gravity device, MCP9601, the skin pod (through a 0.5 A PTC in C16), and the SEN66 on its own 24 AWG pair C04P | ~0.5 A | ~0.9 A |
| Pi 3V3 | The Pi's own regulator | ADXL355 (C05a/b) and both microphones (C06) only | < 2 mA | < 2 mA |

3V3S load: pod ~175 mA (Rev P 40 mA at 12 V through the U3V16F12), EZO cards on carriers ~140 mA (~200 peak), radar 70–100 mA, SEN66 ~70 mA (350 mA at fan start), MLX90640 ~23 mA, BME688 up to 13 mA with its heater on, everything else < 15 mA together.

Rules:

- 3V3S must not touch the bonnet's printed 3.3 V strips: those are the Pi's 3V3. Build U1's output as its own bus on the proto area and wire C02 and C03 red leads to it.
- GND is common (bonnet ground strips, Pi ground, U1 ground).
- J1 takes ferruled leads; tighten to the terminal's rated torque and tug-test.
- Never plug anything into the Pi's own micro-USB power port: the bonnet back-feeds 5 V through the header. Put a label over it.
- SEN66 needs VDD ≥ 3.15 V including ripple. C04P (24 AWG, ~0.1 Ω loop with the GH lead) drops ~35 mV at its 350 mA fan-start peak, so U1 must read ≥ 3.20 V at the bonnet. If it reads lower, replace U1 before fitting the SEN66.
- F1 (MF-R250) protects the 5 V rail against shorts if a supply larger than 3 A is ever used; it cannot trip on the 3 A supply. The pod branch has its own 0.5 A PTC (Bourns MF-R050) spliced into the red wire of C16.

## 2. Pi header pin map (through the Perma-Proto Bonnet Mini)

| Pin | GPIO | Function | Cable | Goes to |
|---|---|---|---|---|
| 2, 4 | – | 5 V in | (bonnet) | F1/C1 5 V rail |
| 1, 17 | – | Pi 3V3 | C05a, C06 | ADXL355 VDD, mic 3V |
| 3 | GPIO2 | I2C1 SDA | C02 | Mux J2 SDA |
| 5 | GPIO3 | I2C1 SCL | C02 | Mux J2 SCL |
| 11 | GPIO17 | Mux reset (output, high) | C02R | Mux !RST pad |
| 12 | GPIO18 | I2S BCLK | C06 | J5 pin 3 |
| 16 | GPIO23 | Soft I2C SDA (bus 3) | C03 | MCP9601 Qwiic SDA |
| 18 | GPIO24 | Soft I2C SCL (bus 3) | C03 | MCP9601 Qwiic SCL |
| 19 | GPIO10 | SPI0 MOSI | C05a → C05b | ADXL355 P1-2 |
| 21 | GPIO9 | SPI0 MISO | C05a → C05b | ADXL355 P1-3 |
| 22 | GPIO25 | ADXL355 DRDY (input) | C05a → C05b | ADXL355 P1-10 |
| 23 | GPIO11 | SPI0 SCLK | C05a → C05b | ADXL355 P1-4 |
| 24 | GPIO8 | SPI0 CE0 | C05a → C05b | ADXL355 P1-1 |
| 25 | – | GND | C05a → C05b | ADXL355 P1-5 |
| 35 | GPIO19 | I2S LRCL | C06 | J5 pin 4 |
| 38 | GPIO20 | I2S DIN | C06 | J5 pin 5 |
| 6, 9, 14, 20, 30, 34, 39 | – | GND | C01, C02, C03, C06 | ground strips |

The CSI-2 camera (C07) uses the Pi's own FPC socket.

## 3. Bonnet layout (component side, Pi header at the rear)

| Ref | Part | Where |
|---|---|---|
| J1 | 2-way 5.08 mm screw terminal | Right rear corner, entry facing right (C01 comes up the right wall) |
| F1 | Bourns MF-R250 PTC | Between U1 and J1, laid flat |
| C1 | Panasonic EEU-FR1C471 470 µF 16 V | Laid flat along the front edge |
| U1 | Pololu D24V22F3 | Left half, on 0.1 in header pins, 2.5 mm above the bonnet |
| J5 | JST S5B-XH-A side-entry 5-pin | Front edge, opening forward |
| Lead exits | C02, C02R solder points | Left edge, between the left standoffs |
| C05a exit | 7 SPI wires | Front edge at x = −8 mm (between U1 and C1) |
| C03, C04P exits | Soft-I2C pair (+3V3S, GND); SEN66 supply pair from U1 | Rear edge, over the 2×20 header |

## 4. Bus and address map

| Bus | Speed | Devices (7-bit address) |
|---|---|---|
| I2C1 main (i2c-1) | 100 kHz | Mux 0x70; lid chain on J3: LTR390 0x53, VEML7700 0x10, AS7341 0x39 |
| Mux ch0 | 100 kHz | BMP580 0x47, MLX90393 0x18 |
| Mux ch1 | 100 kHz | BME688 0x77, SHT45 0x44 |
| Mux ch2 | 100 kHz | MLX90640 0x33 |
| Mux ch3 | 100 kHz | C4001 radar 0x2A (default; switch gives 0x2B) |
| Mux ch4 | 100 kHz | NAU7802 0x2A, ADS1115 0x48 (skin pod, 500 mm cable) |
| Mux ch5 | 100 kHz | STHS34PF80 0x5A |
| Mux ch6 | 100 kHz | TMP117 0x48, gas sensor 0x74 |
| Mux ch7 | 100 kHz | EZO-DO 0x61, EZO-pH 0x63, EZO-EC 0x64, EZO-RTD 0x66 |
| Soft I2C (i2c-3) | ≤ 100 kHz | MCP9601 0x67, SEN66 0x6B |
| SPI0 CE0 | 1–5 MHz, mode 0 | ADXL355 |
| I2S | 48 kHz stereo | 2 × SPH0645 (left SEL = GND, right SEL = 3V) |
| CSI-2 | – | Camera Module 3 Wide |

Pull-ups: the Pi's 1.8 k sits on I2C1, and each lid board adds its own, so the main bus already reaches ~1.0 k. Cut mux jumper JP4 (main-side 4.7 k), the I2C pull-up jumper on the SparkFun MLX90640 (2.2 k) and on the SparkFun Qwiic Scale (2.2 k). That leaves 2.8 mA on the main bus and at most 4.0 mA when a channel is open. The Adafruit boards' 10 k pull-ups cannot be removed, so at bring-up check the low level on ch0, ch1 and ch6 with a scope: it must stay below 0.4 V.

Every address is unique within its channel, and the main-bus addresses (0x70, 0x53, 0x10, 0x39) collide with nothing on any channel, because an open channel joins the main bus. I2C1 runs at 100 kHz for the 500 mm pod cable; the EZO circuits accept 100–400 kHz, so never run I2C1 slower than 100 kHz. NAU7802 (ch4) and C4001 (ch3) share 0x2A on different channels; the kernel mux driver opens one channel at a time, so they never meet.

## 5. Connector pinouts

| Connector | Pin → signal |
|---|---|
| Qwiic / STEMMA QT (JST SH 4) | 1 GND (black), 2 3V3S (red), 3 SDA (blue), 4 SCL (yellow) |
| J5 (JST XH 5, bonnet) | 1 3V (Pi 3V3), 2 GND, 3 BCLK, 4 LRCL, 5 DOUT → GPIO20 |
| ADXL355 Pmod P1 (2×6 housing) | 1 CS, 2 MOSI, 3 MISO, 4 SCLK, 5 GND, 6 VDD 3.3 V, 10 DRDY; 7, 8, 9, 11, 12 empty |
| SEN66 (JST GH 6) | 1 VDD 3.3 V ± 5 %, 2 GND, 3 SDA, 4 SCL, 5–6 do not connect |
| EZO carrier header | VCC, GND, TX = SDA, RX = SCL; OFF left open |
| Gravity PH2.0 4-pin (radar, gas) | Through SparkFun CAB-28768; plug orientation is keyed |
| Type-K (C08) | Yellow +, red − (ANSI); jack + to MCP9601 +, − to − |
| Rev P (pod) | +V via a 1N4148 from the 12 V boost (11–11.9 V; the boost alone can reach 12.5 V), GND, OUT (wind, ≤ 3.3 V), TMP (≤ 3.3 V) |
| C05 join (brain floor) | Seven mated 0.1 in pairs (male from C05b, female from C05a), each pair kept in its 1×1 shells, sleeved together and taped to the floor; pin-1 wire marked |

## 6. Raspberry Pi configuration

Raspberry Pi OS (Bookworm) Lite, `/boot/firmware/config.txt`:

```
dtparam=i2c_arm=on
dtparam=i2c_arm_baudrate=100000
dtoverlay=i2c-mux,pca9548,addr=0x70
dtoverlay=i2c-gpio,bus=3,i2c_gpio_sda=23,i2c_gpio_scl=24,i2c_gpio_delay_us=5
dtparam=spi=on
gpio=17=op,dh
camera_auto_detect=1
```

- I2S microphones: run Adafruit's i2smic installer from the SPH0645 breakout guide (Raspberry Pi section), then reboot; `arecord -l` lists the card.
- The mux channels appear as eight more buses; `i2cdetect -l` shows their numbers.
- NAU7802: set its internal LDO (AVDD) to 2.7 V; the pod rail sits near 3.1 V after the PTC and the 500 mm cable.
- Clock stretching: the MCP9601 is on the bit-banged bus 3 because the Pi's hardware I2C mishandles long stretches. Scope the C4001 and the gas board on I2C1 once; if either stretches, move it to bus 3.
- Reset the mux from software: `pinctrl set 17 op dl; sleep 0.01; pinctrl set 17 op dh`.

## 7. Bring-up order (one connector at a time)

Before any of this, on the bench: set every EZO circuit to I2C mode at its default address (an EZO left in UART mode drives SDA and jams ch7), set the C4001's switches to I2C, and cut the power-LED jumper on the three lid boards (their LEDs sit about 10 mm from the light sensors).


1. Power off: no continuity between 3V3S and the bonnet's 3.3 V strip (they must be separate rails). Power on, nothing plugged: 5.0–5.2 V at J1 and 3.2–3.4 V on 3V3S.
2. Add C02: `i2cdetect -y 1` shows 0x70 only.
3. Add each mux channel's trunk in turn and check its addresses (schedule column "Check after fitting").
4. Add C03, then C04: `i2cdetect -y 3` shows 0x67, then 0x6B.
5. Mate the C05 join: ADXL355 IDs read 0xAD, 0x1D, 0xED (registers 0x00–0x02).
6. Add C06: `arecord -D <card> -c 2 -r 48000 -f S32_LE -d 5 test.wav`; tap each mic and see the matching channel.
7. Add C07: `rpicam-hello --list-cameras` lists imx708_wide.
8. Add the pod (C16): ch4 shows 0x2A and 0x48; Rev P outputs stay below 3.3 V at full fan.

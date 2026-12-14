# SenseCube v3 – build guide (full v3 parts)

Written 2026-11-17 from `Design_SCQ.docx` and Yang's v3.1 package in `Downloads\v3\v3\`:
- `SenseCube_v3_assembly.md`: Yang's stage plan
- `wiring\SenseCube_v3_wiring_spec.md`: rails, pin map, bonnet layout, Pi configuration
- `wiring\SenseCube_v3_cable_schedule.csv`: all 36 cables with cut lengths and checks
- `SenseCube_v3_review.md`: the independent review

Cable IDs (C01–C24, C04P, C05a/b, P01–P05) are the ones in the schedule. **Keep the schedule open next to this guide**: it has the cut length, preparation and route for every cable.

**Build order:** first make every cable and get every sensor working on the bench, outside the enclosure (Part A). Then unplug the trunks at their top ends and build the tower bottom-up, one bay at a time (Part B). This is Yang's sequence with a full bench bring-up added before any mechanical work.

---

## 0. Before you start

### Check the parts are the v3 ones
`SenseCube_v3_purchase_list.csv` lists the correct parts. The quickstart Mouser order in the design doc doesn't: it swaps several of them. If any parts came from that order, check you have these:

| Use | v3 part (correct) | Wrong part that may have been ordered |
|---|---|---|
| I2C mux | **This build uses the Adafruit PCA9548 (5626)** in place of Yang's SparkFun BOB-16784. See §0a. | |
| Thermocouple amplifier | **MCP9601** (Adafruit 5165) | MCP9600 (Adafruit 4101) |
| 3.3 V buck (U1) | **Pololu D24V22F3** | Adafruit 4683 |
| 12 V boost (pod) | **Pololu U3V16F12** (or BC Robotics REG-026) | Adafruit 5644 |
| Main board | **Raspberry Pi Zero 2 W** with a 2×20 header (solder one if missing) | |

These no longer belong in v3, so set them aside: the SEN6x breakout, the 5625 STEMMA hubs, the 4397 SH-to-socket cables and the XH-6 headers.

**Also needed**, and not on every list:
- Mechanical: N52 magnets, four 144 mm M3 rods, acorn nuts, about 30 M2.5/M3 boss screws, 11 mm and 12 mm standoffs.
- Wiring: a Pololu 2×6 housing, Dupont 1×1 shells, solder sleeves, heat-shrink, and 22/24/26 AWG silicone wire in red, black, white, blue and yellow.
- Consumables: Loctite 454, 3M 8810 thermal tape, foam tape, 0.5 mm PTFE diffusers, IP67 acoustic membranes, EPDM gaskets.
- Calibration: pH 4/7/10, EC K1.0 and DO solutions.

### 0a. Changes for the Adafruit PCA9548 mux

The mux chip is the same TCA9548A/PCA9548 at the same address (0x70), so the Pi configuration and channels 0–7 don't change. Four things on the board differ from Yang's SparkFun mux.

| Yang's design (SparkFun mux) | Adafruit mux | What to do |
|---|---|---|
| **J2** = input Qwiic port | The **single main STEMMA QT port** on the side | C02 plugs in here. Its red wire carries 3V3S, which powers the mux and every channel port. |
| **J3** = second main-side port; the lid light sensors hang off it on the main bus | **There isn't one** | Use **Option B** below (recommended) or Option A. |
| **!RST pad** (C02R) | A **RST** pin on the header, if your board has one | Solder C02R to it. If there's no RST pin, leave out C02R. `gpio=17=op,dh` in the Pi config is harmless either way. |
| **JP4** = jumper you cut to remove the main-side 4.7 k pull-ups | No such jumper | Nothing to cut, so the scope check (SDA low < 0.4 V) matters more. If a channel fails it, cut the pull-up jumper on any SparkFun board on that channel. |
| Fits the M3 bosses on bracket **P11** | Different outline and hole pattern | Dry-fit the mux on P11 before printing the final bracket, and move the bosses if needed. |

**Where the lid chain (C22 → LTR390 → C23 → VEML7700 → C24 → AS7341) plugs in:**

- **Option B, recommended: make your own "J3".**
  1. **Use C22 itself; no extra part is needed.** C22 is already on the purchase list: a 200 mm Qwiic cable, plug to plug, mux to LTR390. Snip off **one** plug as close to the housing as you can and strip 3 mm, which leaves about 190 mm with one plug. Its 150 mm service-loop allowance lets the lid lift off.
  2. Solder the bare end into the mux's **main-side header holes**: red → **VIN**, black → **GND**, blue → **SDA**, yellow → **SCL**. Check the colours against the plug's pin order, since some cables differ. Plug the other end into the LTR390 as planned.
  3. Heat-shrink the joints and add a dab of hot glue as strain relief.
  4. **Spares if C22 gets damaged:** offcuts from cables you cut anyway, each with one plug left.
     - **C04 offcut, about 220 mm** (400 mm cable cut at 180 mm). Best length match.
     - **C20 offcut, about 210 mm** (400 mm cable cut at 190 mm).
     - Shorter ones: C02's other half (100 mm), C17 (120 mm), C14 (110 mm), C13 (80 mm).

  Those pads are the same bus as the main STEMMA port, so this is electrically identical to Yang's J3. The address map, pull-up calculations and software all stay as designed: the lid sensors appear on **bus 1** at 0x53, 0x10 and 0x39.
- **Option A, no soldering:** chain the lid onto **ch5** after the STHS34PF80, plugging C22 into the STHS34PF80's free STEMMA port. The addresses on ch5 (0x5A, 0x53, 0x10, 0x39) don't collide. Two catches:
  - The lid sensors then show up on the ch5 bus, not bus 1, so the logger has to look for them there.
  - The plan mounts the STHS34PF80 behind the bezel with C17 soldered to its pads. Its second port may be blocked once it's mounted, so dry-fit first.

**Power check for this mux:** with C02 plugged in and powered, measure the red pin of a channel port. It should read the 3V3S voltage (≥ 3.20 V). This confirms the channel ports take their power from the main-port VIN.

### Tools
- Soldering: fine-tip iron; hot air or a lighter for solder sleeves.
- Cutting and crimping: flush cutters, strippers for 22–28 AWG, a 0.34 mm² ferrule crimper.
- Hex keys: 2.0 and 2.5 mm.
- Meters: a multimeter with **min-hold**; an oscilloscope (needed for the I2C low-level check).
- Power: a 5.1 V **3 A** USB-C supply (Raspberry Pi 15 W).
- A computer with SSH.

---

## 1. Power, and what the buck does

```
USB-C 5.1 V 3 A supply
  └► Adafruit 4090 USB-C breakout (rear wall)
       └► C01 (2 × 22 AWG, ferrules) ─► bonnet J1 screw terminal
             └► F1 MF-R250 PTC ─► bonnet 5 V strip ─┬─► Pi header pins 2/4  (powers the Pi "backwards" through its header)
                    C1 470 µF 16 V across 5 V/GND   └─► U1 Pololu D24V22F3 VIN
                                                          U1 VOUT = 3V3S  (its own wired bus on the proto area)
                                                            ├─► C02 red → mux VIN → every mux channel and the lid chain
                                                            ├─► C03 red → MCP9601 (bus 3)
                                                            ├─► C04P 24 AWG pair → SEN66 pin 1 VDD / pin 2 GND
                                                            └─► (through mux ch4) C16 red with MF-R050 0.5 A PTC → skin pod

Pi's own 3.3 V regulator → the bonnet's printed 3.3 V strip → ADXL355 (C05a, pin 17) and both mics (J5 pin 1)   < 2 mA
```

**Why a separate rail.** The sensors draw about **0.5 A** normally and **0.9 A** at peak:
- pod ~175 mA (Rev P 40 mA at 12 V)
- EZO cards 140–200 mA
- radar 70–100 mA
- SEN66 70 mA, **350 mA at fan start**

The Pi's own 3.3 V regulator also feeds its processor and Wi-Fi, so it can't take that load or the noise. The **buck converter** U1 is a switching regulator that turns 5 V into 3.3 V at about 90 % efficiency and up to 2.6 A. That gives the sensors their own clean rail, **3V3S**. Only the ADXL355 and the microphones use the Pi's 3.3 V: they draw a few mA, and they're timed by the Pi's SPI and I2S clocks.

**Rules, all from the spec:**
1. **3V3S must never touch the bonnet's printed 3.3 V strip**, which is the Pi's 3.3 V. Wire U1's output as its own bus with point-to-point wire on the proto area. Two regulators tied together fight each other.
2. **Never plug anything into the Pi's micro-USB PWR port.** The bonnet already feeds 5 V into the Pi through the header, and two 5 V sources would fight. Put a label over that port.
3. **3V3S must read ≥ 3.20 V at the bonnet.**
   - The SEN66 needs ≥ 3.15 V at its pins, including ripple, during its 350 mA fan start.
   - C04P drops about 35 mV at that peak.
   - U1 is 3.3 V ±4 %, so a low unit can be as low as 3.168 V.
   - **If U1 reads below 3.20 V, replace it before fitting the SEN66.**
4. **What each protection part does:**
   - **F1 (MF-R250):** a resettable fuse that only protects against a bigger supply being used later. It can't trip on a 3 A supply.
   - **MF-R050 in C16's red wire:** protects the rest of the tower if the skin pod (500 mm cable, a boost converter, sitting under a water pan) shorts.
   - **C1 (470 µF, polarised, stripe = −):** keeps the 5 V rail steady during load steps.
5. **All grounds are common:** the bonnet ground strips, Pi GND and U1 GND.
6. **U1 pins:** check the silkscreen for VIN, GND, VOUT and EN. **Leave EN unconnected**; it enables the buck by default. Mount U1 on 0.1 in header pins, 2.5 mm above the bonnet.

---

## Part A — Bench: build every cable, then bring up every sensor

### A1. Flash and configure the Pi
1. Flash Raspberry Pi OS Lite (Bookworm). In the Imager settings, set the hostname, user and Wi-Fi, and **enable SSH**.
2. Solder the 2×20 header if the Pi has none.
3. Add to `/boot/firmware/config.txt` (spec §6):
   ```
   dtparam=i2c_arm=on
   dtparam=i2c_arm_baudrate=100000
   dtoverlay=i2c-mux,pca9548,addr=0x70
   dtoverlay=i2c-gpio,bus=3,i2c_gpio_sda=23,i2c_gpio_scl=24,i2c_gpio_delay_us=5
   dtparam=spi=on
   gpio=17=op,dh
   camera_auto_detect=1
   ```
   - The main I2C bus runs at **100 kHz**. The 500 mm pod cable needs it slow, and the EZO cards don't accept slower than 100 kHz.
   - The `i2c-mux` line lets the kernel drive the mux. Each channel appears as its own bus; `i2cdetect -l` lists them as `i2c-1-mux (chan_id N)`. Write down the bus number for each channel. Address 0x70 then shows as **`UU`** in a scan, which is normal.
   - Bus 3 is a software I2C bus on GPIO23/24. It exists because the MCP9601 holds the clock low (clock stretching), which the Pi Zero's hardware I2C mishandles.
   - `gpio=17=op,dh` holds the mux reset line high.
4. Run `sudo apt install -y i2c-tools python3-spidev python3-smbus2`, then Adafruit's **i2smic** installer (from the SPH0645 guide), then reboot.

### A2. Prepare the boards (no power)
| Board | Do this | Why |
|---|---|---|
| **4 × Atlas EZO** | Set each card to **I2C mode** at its default address, one card at a time. Either send `I2C,<addr>` over UART, or use the manual method: power off; leave RX open; wire TX to PGND; power on; wait for the LED to go **green → blue**; power off and remove the wire. Addresses: DO 0x61, pH 0x63, EC 0x64, RTD 0x66. Then fit each card to its ISCCB-2 carrier. | A card left in its default UART mode drives SDA and **jams ch7** |
| **C4001 radar** | Back DIP switches: **I2C**, address default **0x2A** | |
| **Gas board (DFRobot)** | Set to **I2C**; address default **0x74** | |
| **Mux (Adafruit PCA9548)** | No jumper to cut. Solder the lid-chain pigtail to the main-side header pads (§0a, Option B). Solder C02R to RST if the board has that pin. | |
| **SparkFun MLX90640** | Cut its I2C pull-up jumper (2.2 k) | Same reason |
| **SparkFun Qwiic Scale** | Cut its I2C pull-up jumper (2.2 k) | Same reason |
| **LTR390, VEML7700, AS7341** | Cut the power-LED jumper. If a board has no jumper, cover the LED with black paint or Kapton. Keep the AS7341's white LED off in software. | The LEDs sit about 10 mm from the light sensors |

### A3. Build the bonnet (spec §3, with the Pi header at the rear)
| Ref | Part | Where on the bonnet |
|---|---|---|
| J1 | 2-way 5.08 mm screw terminal | Right rear corner, opening facing right |
| F1 | MF-R250 PTC | Between J1 and U1, laid flat |
| C1 | 470 µF 16 V | Laid flat along the front edge; stripe to GND |
| U1 | D24V22F3 | Left half, on header pins, 2.5 mm up. **Its output is its own wired 3V3S bus.** |
| J5 | JST S5B-XH side-entry 5-pin | Front edge, opening forward. Pin 1 = Pi 3V3, 2 = GND, 3 = BCLK (GPIO18), 4 = LRCL (GPIO19), 5 = DIN (GPIO20). |

Solder the **lead stubs** on the bonnet:

| Cable | Edge | What to do |
|---|---|---|
| C02 + C02R | Left edge | C02 is a 200 mm Qwiic cable cut at 100 mm. Bare end: red → **3V3S**, black → GND, blue → GPIO2 (pin 3), yellow → GPIO3 (pin 5). C02R is white 26 AWG from GPIO17 (pin 11). |
| C03 | Rear edge | A 100 mm Qwiic cable. Bare end: red → **3V3S**, black → GND, blue → GPIO23 (pin 16), yellow → GPIO24 (pin 18). |
| C04P | Rear edge | A twisted red/black 24 AWG pair from **U1 VOUT / GND**. ⚠ See "C04P tether" below before you solder it. |
| C05a | Front edge, x = −8 mm | 7 Pololu M-F jumpers cut to 60 mm, keeping the **female** ends. Bare ends to pins 24 (CE0), 19 (MOSI), 21 (MISO), 23 (SCLK), 25 (GND), 17 (3V3), 22 (DRDY). |

**Checkpoint A3:**
- **Power off:** no continuity between 3V3S and the printed 3.3 V strip.
- **Bonnet on the Pi, USB-C into the 4090, nothing else plugged in:**
  - J1 reads **5.0–5.2 V**.
  - 3V3S reads **3.20–3.40 V**.
  - The Pi boots.

> ⚠ **C04P tether (a gap in the plan):** C04P is soldered to U1 at one end and spliced into the SEN66's GH lead at the other. The SEN66 is installed in the nose bay at the bottom of the tower, so the bonnet would have to hang off that cable while the three bays are stacked. Two fixes:
> - Leave the U1 end unsoldered until stage B4; on the bench, tack it on temporarily.
> - Or (better) add a keyed 2-pin connector in C04P near the brain floor, the same idea as the C05 join. Mark which wire is red. Keep crimp resistance low, because the SEN66 has only 50 mV of margin.

### A4. Make the cables (schedule columns *Cut length* and *Preparation*)
Cut and terminate every cable to the schedule now, then **label both ends with the cable ID**. The cables that need real work:

| Cable | Preparation |
|---|---|
| **C01** | 22 AWG red/black. Solder to the 4090's VBUS/GND pads; 0.34 mm² ferrules at the J1 end; tug-test the terminal. |
| **C04 + C04P** (SEN66) | Cut a 400 mm Qwiic cable at 180 mm (keep the plug end) and a GH 6-pin lead at 45 mm (keep the GH end). Splice with 4 solder sleeves: GH pin **3 SDA = blue, 4 SCL = yellow, 2 GND = black + C04P black, 1 VDD = C04P red only**. **Cut back and insulate the Qwiic red wire.** Insulate GH pins 5–6. Put 6 mm heat-shrink over the bundle. **Check the GH pin order against the SEN6x datasheet with a meter.** |
| **C05b** (ADXL355) | 7 uncut M-F jumpers. Pop the female terminals out of their 1×1 shells and seat them in the **2×6 housing** at positions **1 CS, 2 MOSI, 3 MISO, 4 SCLK, 5 GND, 6 VDD, 10 DRDY**. Mark pin 1. Keep the 1×1 shells on the male ends. |
| **C06 / C06L / C06R** (mics) | XHP-5 housing with 5 XH leads; Y-split behind it to two 5-wire 26 AWG branches. Left mic: SEL bridged to **GND**. Right mic: SEL bridged to **3V**. Heat-shrink every joint. |
| **C08** (thermocouple jack) | 60 mm of type-K extension wire from the MPJ-K-F jack to the MCP9601 terminal block: **yellow to +, red to −**. |
| **C13, C14, C17** | A Qwiic cable cut to length (plug end kept); bare end soldered to SHT45 / MLX90640 / STHS34PF80 pads, matching VIN/3V3, GND, SDA, SCL. |
| **C16** (pod) | 500 mm flexible Qwiic. Splice the **MF-R050** into the **red** wire **30 mm from the mux plug**, then heat-shrink. |
| **C20 + C21** (taste splice) | A 400 mm Qwiic cable cut at 190 mm (plug end kept) plus four 26 AWG drops (black, red, blue, yellow) to each carrier: **VCC, GND, TX = SDA, RX = SCL, OFF left open**. Make one 5-way splice per conductor and heat-shrink. Leave **+40 mm per drop** beyond the schedule (review item 6). |
| **P02 / P03** (pod power) | P02: 26 AWG from the ADS1115's VDD/GND to the U3V16F12's VIN/GND. P03: U3V16F12 VOUT → **1N4148 in series** (stripe toward the Rev P) → Rev P +V, plus GND. |
| Plug-both-ends Qwiic cables | C10, C11, C12 (200 mm), C15 and C19 (Qwiic-to-Gravity), C18 (**300 mm**), C22 (200 mm), C23 and C24 (50 mm), P01 (100 mm) |

### A5. Bench bring-up: every sensor, one connector at a time
Lay the parts out on the bench roughly in their tower positions. Plug the **real cables** in, **one connector at a time**, and run its check before adding the next.

| Step | Add | Check |
|---|---|---|
| 1 | C02 into the mux's **main STEMMA port**; C02R to RST (if the board has one) | `i2cdetect -y 1` shows 0x70 (`UU` with the driver); `i2cdetect -l` shows 8 mux buses; a channel port's red pin reads ≥ 3.20 V. With RST wired: run `pinctrl set 17 op dl; sleep 0.01; pinctrl set 17 op dh`, and the mux still answers. |
| 2 | **Lid chain** on the **soldered main-bus pigtail** (Option B): C22 → LTR390 → C23 → VEML7700 → C24 → AS7341 | Bus 1 shows **0x53, 0x10, 0x39**. With Option A, look on the ch5 bus instead. |
| 3 | **ch0**: C10 → BMP580 → C11 → MLX90393 | 0x47, 0x18 |
| 4 | **ch1**: C12 → BME688 → C13 → SHT45 | 0x77, 0x44 |
| 5 | **ch2**: C14 → MLX90640 | 0x33 |
| 6 | **ch3**: C15 → C4001 | 0x2A |
| 7 | **ch5**: C17 → STHS34PF80 | 0x5A |
| 8 | **ch6**: C18 → TMP117 → C19 → gas board | 0x48, 0x74 |
| 9 | **ch7**: C20 → splice → 4 × C21 → carriers + EZO | 0x61, 0x63, 0x64, 0x66; all EZO LEDs **blue** |
| 10 | **C03** → MCP9601 (with C08 + the type-K jack and probe) | `i2cdetect -y 3` shows **0x67**; it reads room temperature within 2 °C of the TMP117 |
| 11 | **C04** into the MCP9601's second port, **C04P** to U1, SEN66 on the GH plug | Bus 3 shows **0x6B**. The fan spins. **Meter on min-hold at the SEN66 VDD/GND during fan start: ≥ 3.15 V** |
| 12 | Mate the **C05a/C05b** pairs (pin 1 to pin 1) → ADXL355 | IDs read `0xad 0x1d 0xed`: `python3 -c "import spidev;s=spidev.SpiDev();s.open(0,0);s.max_speed_hz=1000000;print([hex(s.xfer2([(r<<1)\|1,0])[1]) for r in (0,1,2)])"` |
| 13 | **C06** into J5 | `arecord -l`, then `arecord -D plughw:<card> -c 2 -r 48000 -f S32_LE -d 5 t.wav`. Tap each mic: only its channel (left or right) spikes. |
| 14 | **C07** FFC (power off; contacts face the board at both ends) | `rpicam-hello --list-cameras` lists **imx708_wide** |
| 15 | **Skin pod**: C16 → NAU7802 → P01 → ADS1115; P02 → U3V16F12; P03 + diode → Rev P; P04 (Rev P OUT → **A0**, TMP → **A1**); P05 (TAL221: **red E+, black E−, white A−, green A+**) | ch4 shows **0x2A, 0x48**. Rev P supply **11.0–11.9 V**. **Before connecting P04, check OUT and TMP stay < 3.3 V at full airflow.** Set the NAU7802 LDO (AVDD) to 2.7 V. A 50 g mass reads within 0.5 g after calibration. |

Then:
- **Scope:** the SDA low level on ch0, ch1 and ch6 is **< 0.4 V**. Probe the C4001 and the gas board once for clock stretching; if either stretches, move it to bus 3.
- **0x2A appears twice** (radar on ch3, NAU7802 on ch4). The driver only opens one channel at a time, so they never meet. Never open both channels by hand.
- **C4001 range test:** check the radar range through a 3.6 mm piece of printed ASA (the radome thickness).
- **Bench soak:** 2–24 h with the logger running. No I2C errors.

### A6. Prepare for the tower
Unplug **only** these ends. Everything else stays plugged in, and the labels stay on:
- the trunk ends at the mux: C10, C12, C14, C15, C16, C17, C18, C20, and C22 at the main-bus pigtail
- C04 at the MCP9601
- the C05 pairs at the join
- C06 at J5
- C07 at the Pi
- C01 at J1
- C04P at its connector (if you added one)

Sensor ends and the chain links between sensors stay plugged and get installed together. The Pi, bonnet and mux come off as one unit, with C02 and C03 still attached.

---

## Part B — Tower (Yang's stage order; each checkpoint must pass before the next stage)

Bend Qwiic leads no tighter than **8 mm radius**. Coil any spare length (C12, C18 and C11 have plenty); don't fold it sharply.

**Dry-fit these spots carefully.** Yang's review found real clashes that the clean clash-check result had hidden:
- C02 and C03 against the 12 mm standoffs
- C08 against the Pi's PCB edge and solder tails
- C05 against P01
- C17 against the MLX90640
- C16 against P11
- C02R against U1

### B0. Print and machine
- P01–P07, P11 and P12 in ASA; P08–P10 in PETG. Settings: 0.2 mm layers, 4 walls, 30 % gyroid. Bays print upright with no supports inside.
- C01 foot and C02 pan per the machining drawing.
- **Check:** every layer dry-fits its neighbour, and the 144 mm rods pass through all layers.

### B1. Foot (C01): touch
1. Four magnets with the **same pole up**, one drop of Loctite 454 each.
2. Bond the ADXL355 (thin bead of 454, hold 60 s). Plug the **C05b** 2×6 housing on, pin 1 matched.
3. TMP117 on 8810 thermal tape, with **C18 and C19** plugged in.
4. **Check:** the housing is fully seated, and nothing stands proud of the nose-bay clearance.

### B2. Nose bay (P01): smell
1. SEN66 between the gasketed rib frames, on its C04 GH plug; outlet end as in the figure.
2. BME688 (C12 to its front port). SHT45 on C13, facing the louvres.
3. Gas board on P07 (2 × M2.5 from below, 4 × M3 to the board), with C19 on its Gravity socket.
4. Set P01 on the foot, routing **C05b, C18 and the C04/C04P drop** up through the roof holes. Their plug ends stay free above P01.
5. Fit the membrane and EPDM gaskets.
6. **Check:** nothing pinched; faces flush.

### B3. Taste bay (P02): taste
1. Atlas carriers: tilt each so its **SMA jack enters the hole first**, then rotate it down into the comb.
2. BMP580 in the **left** slot, MLX90393 in the **right** slot, with C10 and C11.
3. Plug the four C21 drops onto the carrier headers. Lay the splice in its pocket, with C20's free end going up.
4. Set P02 on P01, passing **C05b, C18, C12, C04/C04P and C20** up.
5. Tie each probe lead to its strain-relief post. The review suggests bulkhead SMA adapters, because nothing resists cable pull.
6. **Check:** every card home, SMA flush with the wall, every trunk end above P02 and labelled.

### B4. Brain bay (P03): brain
1. 4090 at the rear; MPJ-K-F jack with C08 already on the MCP9601; MCP9601 screwed to the rear-wall bosses, terminals down.
2. Pi + bonnet on **11 mm** standoffs; P11 on **12 mm** standoffs; mux on P11.
3. C01 ferrules into J1. Mate the seven **C05a/C05b** pairs, sleeve them together and tape the join to the floor. Solder or mate **C04P**.
4. Plug C02, C02R, C03, C04, C06, C07 and the trunks C10, C12, C14–C18, C20, C22.
5. Set P03 on P02.
6. **Check:** repeat the A5 table one connector at a time; every address and ID must match the bench results. The SDA low level is still < 0.4 V.

### B5. Face and eye (P04, P05)
1. Camera Module 3 Wide and MLX90640 in P05 (15° down), with C07 in one S-fold on the right wall and C14 to ch2.
2. STHS34PF80 behind the bezel window (C17 to ch5); C4001 behind the radome (C15 to ch3).
3. Mics on foam tape on the side walls over the holes and membranes (C06L, C06R).
4. Clip on P04.
5. **Check:** imx708_wide listed; 0x33, 0x5A and 0x2A answer; each mic on its own channel.

### B6. Lid (P06)
1. AS7341, VEML7700 and LTR390 under the PTFE diffusers. C22 coiled as a service loop.
2. Rods in; acorn nuts finger-tight + ¼ turn.
3. **Check:** 0x39, 0x10, 0x53 on bus 1. The tower doesn't rock, and the rods turn freely before the last ¼ turn.

### B7. Skin pod (P08, P09, P12)
1. TAL221 on the pedestal with the pan; NAU7802 on its floor bosses; ADS1115 and U3V16F12 on the side wall with foam tape (the U3V16F12 has no mounting holes).
2. Rev P in its posts with only the 13 mm tip above the lid.
3. C16 through P12; snap P12 between the ribs on P03.
4. **Check:** ch4 shows 0x2A and 0x48; Rev P supply 11–11.9 V; outputs < 3.3 V at full airflow; 50 g within 0.5 g.
5. **Zero the Rev P in still air** at its working spot, about 15 cm from the tower and any hotplate.

### B8. Soak and calibrate
- All 36 cables accounted for against the schedule.
- 24 h soak: no I2C errors, and 3V3S ≥ 3.20 V at SEN66 fan start.
- Calibrate the MLX90393 **with the foot magnets in place** (they put 60–310 µT at the chip).
- Calibrate the Atlas probes: pH 4/7/10, EC K1.0, DO zero.

---

## Quick reference

**Pi header (through the bonnet)**

| Pin | Function | Cable |
|---|---|---|
| 2, 4 | 5 V in from the bonnet | — |
| 1, 17 | Pi 3V3 → ADXL355, mics | C05a, J5 |
| 3, 5 | I2C1 SDA/SCL → mux main STEMMA port | C02 |
| 11 | GPIO17 → mux RST (if present) | C02R |
| 12, 35, 38 | I2S BCLK, LRCL, DIN | J5/C06 |
| 16, 18 | Bus 3 SDA/SCL → MCP9601 → SEN66 | C03, C04 |
| 19, 21, 23, 24 | SPI MOSI, MISO, SCLK, CE0 | C05 |
| 22 | ADXL355 DRDY | C05 |
| 6, 9, 14, 20, 25, 30, 34, 39 | GND | |

**Addresses**

| Bus | Devices |
|---|---|
| Bus 1 | mux 0x70; lid chain on the main-bus pigtail: 0x53, 0x10, 0x39 |
| ch0 | 0x47, 0x18 |
| ch1 | 0x77, 0x44 |
| ch2 | 0x33 |
| ch3 | 0x2A |
| ch4 | 0x2A, 0x48 |
| ch5 | 0x5A |
| ch6 | 0x48, 0x74 |
| ch7 | 0x61, 0x63, 0x64, 0x66 |
| Bus 3 | 0x67, 0x6B |
| SPI0 CE0 | ADXL355 |

**Qwiic colours:** black GND, red 3V3S, blue SDA, yellow SCL.

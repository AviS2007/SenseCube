# SenseCube v3.1 assembly plan

Date: 2026-11-02. Cable IDs match `SenseCube_v3_cable_schedule.csv`; pins and rails match `SenseCube_v3_wiring_spec.md`. Every stage ends with a checkpoint. Do not start the next stage until it passes.

Build order: bench prep → foot → nose bay (P01) → taste bay (P02) → brain bay (P03) → face and eye → lid → pod. Each bay is closed before the next one goes on, and every trunk that crosses a bay floor has a free plug at its top end, so nothing has to be threaded through a closed bay.

Tools: soldering iron (fine tip), hot-air or lighter for solder sleeves, flush cutters, wire strippers 22–28 AWG, ferrule crimper, 2.0/2.5 mm hex keys, multimeter, M3 tap (only if the foot threads are not cut), 0.1 in crimp tool (only if you crimp your own Dupont ends), USB-C supply, a Pi with SSH.

## 0. Print and machine

| Part | Material | Notes |
|---|---|---|
| P01–P07, P11, P12 | ASA, 0.2 mm layers, 4 walls, 30 % gyroid | P01/P02/P03 print upright, no supports inside the bays |
| P08–P10 | PETG | Pod and probe rack sit near water |
| C01 foot, C02 pan | 6061 | Drawing `SenseCube_v3_machined_parts_C01_C02.pdf`; M3 threads in the four rod holes, four magnet pockets |

Checkpoint 0: every printed part test-fits its neighbour dry (P01 on C01, P02 on P01, P03 on P02, P06 on P03) and the four 144 mm M3 rods pass through all four layers without binding.

## 1. Bench prep (nothing in the enclosure yet)

1. Flash Raspberry Pi OS Lite (Bookworm) to the microSD and apply the `config.txt` lines in the wiring spec §6.
2. Solder the 2×20 header to the Pi Zero 2 W if it has none.
3. Build the bonnet (wiring spec §3): J1, F1, C1, U1 on its own 3V3S bus, J5, then the lead stubs for C02/C02R (left edge), C05a (front edge) and C03/C04P (rear edge). Leave the far ends of those leads free.
4. Set every EZO circuit to I2C mode at its default address (send `I2C,<addr>` over UART, one card at a time). Fit each to its carrier.
5. Set the C4001's back switches to I2C.
6. Cut jumpers: mux JP4; SparkFun MLX90640 I2C pull-up; Qwiic Scale I2C pull-up; the power-LED jumper on the LTR390, VEML7700 and AS7341.
7. Pre-wire C08 (60 mm type-K wire) from the MPJ-K-F jack to the MCP9601 terminal block; yellow to +, red to −.
8. Pre-make the splices: C04/C04P GH splice (solder sleeves), C06 Y-split, C16 with the MF-R050 in its red wire, C20/C21 taste splice, P03 with the 1N4148 in series.
9. Label every cable end with its ID.

Checkpoint 1: bonnet on the Pi, USB-C into the 4090 on the bench: J1 reads 5.0–5.2 V; 3V3S reads ≥ 3.20 V; no continuity between 3V3S and the bonnet's printed 3.3 V strip. `i2cdetect -y 1` shows nothing yet (no mux). EZO cards each answer on their address on a bench I2C test.

## 2. Foot (C01)

1. Press the four N52 magnets into their pockets (same pole up on all four), one drop of Loctite 454 each.
2. Bond the ADXL355 Pmod board with a thin bead of Loctite 454 on its marked pad; hold 60 s.
3. Stick the TMP117 to the foot with a square of 3M 8810 thermal tape.
4. Plug C05b's 2×6 housing onto the ADXL355 Pmod (pin 1 marked) and C18/C19 onto the TMP117 ports. Leave their other ends loose.

Checkpoint 2: housing fully seated on the Pmod; nothing stands proud of the foot's top face by more than the nose-bay clearance (dry-fit P01 again).

## 3. Nose bay (P01)

1. Fit the SEN66 (C04 GH lead already on its socket), BME688 (front port to C12), SHT45 (C13 soldered to its pads, board facing the louvres), gas sensor on P07 (C19 on its Gravity socket).
2. Route C05b, C18 and the C04/C04P drop up through their floor holes in P01's roof as you set P01 on the foot. Their plug ends stay free above P01.
3. Fit the acoustic membrane and EPDM gaskets.

Checkpoint 3: every nose-bay cable sits in its channel with no strain at the connector; the nose-bay floor and lid faces are flush (no pinched wire).

## 4. Taste bay (P02)

1. Slide the four Atlas carriers into the comb: tilt each so its SMA jack enters its hole first, then rotate the card down into the slot.
2. Fit the BMP580 (left slot) and MLX90393 (right slot) with C10/C11 between them.
3. Plug the four C21 drops onto the carrier headers; lay the taste splice in its pocket; C20's free end goes up.
4. Set P02 on P01, passing C05b, C18, C12, the C04/C04P drop and C20 up through P02's floor holes.
5. Tie each probe lead to its strain-relief post outside the case.

Checkpoint 4: each card is fully home (SMA flush with the outer wall); all trunk ends are above the P02 top face and labelled.

## 5. Brain bay (P03)

1. Fit the 4090 USB-C breakout at the rear and the MPJ-K-F jack with C08 already on the MCP9601; screw the MCP9601 to its rear-wall bosses (terminals face down).
2. Pi + bonnet on 11 mm standoffs; P11 on 12 mm standoffs above them; mux on P11.
3. Connect C01 (ferruled) into J1. Mate the seven C05a/C05b pairs at the join on the brain floor, sleeve them and tape the join down. Plug C02, C02R, C03, C04P, C06, C07 and the mux channel trunks (C10, C12, C14–C18, C20, C22).
4. Set P03 on P02.

Checkpoint 5: power on. Run the bring-up in wiring spec §7, steps 1–5, one connector at a time. Pass = 0x70 on bus 1; every channel shows its addresses; bus 3 shows 0x67 and 0x6B; ADXL355 IDs read 0xAD, 0x1D, 0xED. Scope SDA low level on ch0, ch1, ch6: < 0.4 V.

## 6. Face and eye (P04, P05)

1. Camera Module 3 Wide and MLX90640 into P05; C07 FFC to the Pi; C14 to ch2.
2. STHS34PF80 behind the bezel window (C17 to ch5); C4001 behind the radome (C15 to ch3).
3. Microphones: double-sided foam tape onto the side walls over the membranes; solder C06L/C06R.
4. Clip P04 on.

Checkpoint 6: `rpicam-hello --list-cameras` lists imx708_wide; MLX90640 frame reads at 0x33; `arecord` stereo test shows each mic on its own channel; radar 0x2A and IR presence 0x5A answer.

## 7. Lid (P06)

1. AS7341, VEML7700, LTR390 under the PTFE diffusers; C22/C23/C24 chain from mux J3.
2. Lid on; four M3 rods through all layers into the foot threads; acorn nuts finger-tight + 1/4 turn.

Checkpoint 7: lid addresses 0x39, 0x10, 0x53 on bus 1; the stack does not rock on a flat table; rods turn freely before the last 1/4 turn.

## 8. Skin pod (P08, P09, P12)

1. TAL221 on the pedestal (P05 to the NAU7802), ADS1115 and U3V16F12 on the side wall with foam tape, Rev P on its posts (P03 with the 1N4148, P04 to A0/A1).
2. Pod cable C16 through P12 into ch4; snap P12 between the ribs.

Checkpoint 8: ch4 shows 0x2A and 0x48; Rev P supply 11–11.9 V; its outputs stay below 3.3 V at full fan; scale reads a known 50 g mass within 0.5 g after calibration.

## 9. Final checks

- All 36 cables accounted for against the schedule.
- 24 h soak at the bench: no I2C errors in the log, 3V3S stays ≥ 3.20 V at SEN66 fan start.
- Calibrate the MLX90393 with the foot magnets in place; calibrate the Atlas probes (pH 4/7/10, EC K1.0, DO zero).

Note: the model clips cable fillets, so bend radii look tighter on screen than they will be. Bend Qwiic leads no tighter than about 8 mm radius.

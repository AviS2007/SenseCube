# SenseCube data check: 14 December 2026

**Result:** every fitted sensor logged all day except the scale, whose board is faulty and unplugged. Three readings should not be used as true values yet: **dissolved oxygen, conductivity and pH** (never calibrated). **Radar presence** was misled by the machine in front of the cube from 13:08.

Checked: all 20,157 rows, the Pi's error log, 282 photos, the probes' own calibration settings, and Toronto weather data for pressure.

## 1. Logging

| Check | Result |
|---|---|
| Rows | 20,157, from 00:00:02 to 23:59:59, one about every 4.3 s |
| Cells filled (scale left out) | 99.998 % |
| Gaps over 15 s | One: 11:30:40 to 11:31:51 (71 s), the planned reboot test |
| Failed reads | 5 all day: H2 board 4 (05:13, 07:25, 07:43, 13:41), thermocouple 1 (11:32). Each recovered on the next row. |
| Photos | 282, one about every 5 min, all open |
| Wi-Fi | Offline until 10:18 because the hotspot was off; logging carried on. On UofT from 11:31: 11 single missed checks, each clear at the next check. |

## 2. Every sensor

| Sensor | Columns | Logging | Can the values be used? |
|---|---|---|---|
| SHT45 | `sht_C`, `sht_RH` | Yes | **Yes: main air temperature and humidity** |
| SEN66 | `pm*`, `co2_ppm`, `voc_index`, `nox_index`, `sen66_C`, `sen66_RH` | Yes | Yes. Ignore the first 2 min after a restart. VOC and NOx are relative indexes, not concentrations. |
| BMP580 | `bmp_hPa`, `bmp_C` | Yes | **Pressure yes.** Temperature no (warm spot). |
| BME688 | `bme_hPa`, `gas_ohm`, `bme_C`, `bme_RH` | Yes | Gas resistance for changes; pressure as backup. Not its temperature or RH. |
| TMP117 | `tmp117_C` | Yes | As the temperature of the cube's foot, not the air |
| Thermocouple (MCP9601) | `thermocouple_C`, `tc_cold_junction_C` | Yes | Reads whatever the tip touches; see 3.2 |
| VEML7700 | `lux` | Yes | **Main light level**, relative (it sits under a diffuser, uncalibrated) |
| LTR390 | `ltr_lux`, `uv_index` | Yes | Light as backup. UV read 0 all day, as expected under indoor lights, but **has never been tested with a UV source**. |
| AS7341 | `415nm` to `680nm`, `clear`, `nir` | Yes | Yes, as relative counts. Not saturated. |
| MLX90393 | `mag_x/y/z_uT` | Yes | Changes only; see 3.8 |
| ADXL355 | `accel_x/y/z_g`, `accel_C` | Yes | Yes. Total 1.009 g, steady. `accel_C` is chip temperature. |
| C4001 radar | `radar_presence` | Yes | **Not on its own**; see 3.3 |
| STHS34PF80 IR | `ir_person`, `ir_presence`, `ir_motion`, `ir_ambient_C` | Yes | **Best "is someone here" signal** |
| SEN0473 H2 | `H2_ppm`, `gas_board_C`, `gas_type` | Yes | Read 0 ppm all day. The board answers correctly, but **has never been tested with hydrogen**. |
| 2 microphones | `mic_*_dbfs`, `mic_*_dbspl` | Yes | Yes for changes. The two agree within 0.4 dB (median). Absolute dB is from the datasheet. |
| Atlas RTD | `rtd_C` | Yes | **Yes: water temperature** (factory calibration) |
| Atlas pH | `pH` | Yes | **No**, not calibrated |
| Atlas EC | `ec_uScm` | Yes | **No**, not calibrated, and drifting; see 3.5 |
| Atlas DO | `do_mgL` | Yes | **No** on 14 Dec. Calibrated in air 15 Dec; reads low in still water, see 3.4 |
| Camera | photos | Yes | Yes |
| Scale (NAU7802) | `scale_raw`, `scale_g` | **No** | Empty; see section 4 |

Planned but not fitted, so there are no columns: MLX90640 thermal camera, Rev P wind sensor, ADS1115.

## 3. Inconsistencies and their causes

### 3.1 Ten temperatures, from 22 to 36 °C

The sensors sit in different places, and most are warmed by the electronics.

| Reading | Median °C | Against SHT45 | What it is really measuring |
|---|---|---|---|
| `rtd_C` | 22.2 | −1.6 | Water in the beaker. Open water sits below air temperature because it evaporates. |
| `sen66_C` | 22.9 | −0.9 | Air drawn in by its fan, with its own heat correction |
| **`sht_C`** | **23.8** | 0 | Air at the side louvres |
| `tmp117_C` | 25.1 | +1.3 | The foot it is taped to |
| `bme_C` | 25.4 | +1.6 | Air plus its own gas heater |
| `bmp_C` | 27.0 | +3.2 | Inside the closed Atlas card bay |
| `gas_board_C` | 27.9 | +4.2 | The H2 board itself |
| `thermocouple_C` | 29.0 | +5.3 | Wherever the tip was resting |
| `ir_ambient_C` | 30.5 | +6.8 | The IR chip in the top bay |
| `accel_C` | 34.3 | +10.5 | The accelerometer chip; coarse, uncalibrated |
| `tc_cold_junction_C` | 36.0 | +12.3 | The thermocouple board, in the same bay as the Pi |

**Use `sht_C` for air and `rtd_C` for water.** `sen66_C` is the cross-check. The two air sensors differ by a steady 0.8 to 1.2 °C, and nothing in the data shows which is closer to the true room temperature. One reading from a trusted thermometer beside the cube would settle it.

### 3.2 The thermocouple jumps when the cube is handled

It read within about 1 °C of the air until 10 Dec, then 4 to 5 °C above it from about midday that day. It rose another 1 °C on 14 Dec from 10:11, and dropped 3.5 °C on 15 Dec at about 08:45. The last two came with sudden light-level changes, so the cube or probe was moved. The chip reports no open circuit. The likely cause is the tip resting near something warm, not a fault. **Fix the tip in one known place** before using this column.

### 3.3 Radar says "present" most of the afternoon and into the night

- It read 0 % from midnight to 10:00, then 68 % from 13:08 to midnight. The IR sensor saw a person for only 0.9 % of the day.
- Photos show a gantry machine directly in front of the cube, lit and moving through the evening. Overnight the radar repeats the same pattern every 65 minutes, which matches a machine cycle and not people.
- Its settings are still the tuned ones (0.6 to 2.4 m), and 2.4 m is the shortest range it allows, so tuning it further won't remove the machine. **Use `ir_person`**, or turn the cube away from the machine.

### 3.4 Dissolved oxygen reads low and spikes

- Median 5.0 mg/L. Water open to air at 22 °C should be near 8.6. The probe reports no calibration stored. Still water also makes this type of probe read low.
- There were 14 short spikes (as low as 1.1, as high as 10.7), most fading within a couple of minutes. pH, EC and water temperature stayed steady through the ones checked, so it comes from the DO probe or its lead, not the water. An air bubble on the membrane or a loose connector are the first things to check; the cause is not confirmed.
- 98.5 % of readings are between 4.4 and 5.6, so a 5-minute median hides the spikes.

- **Update 15 Dec 11:15: calibrated in air.** It settled at 11.59 in air before and 9.12 after (9.1 expected at the board's 20 °C setting). To correct older readings, multiply by 0.787: the 14 Dec median becomes about 3.9 mg/L. So missing calibration was **not** why it read low in the water; it was making it read high. 
- **Cause of the low reading, 15 Dec 11:21: still water.** Swirled by hand it read 7.0 to 7.4 mg/L; within 4 minutes of stopping it had fallen to 4.7 and was still dropping. The probe uses up the oxygen at its tip, so it needs constant gentle stirring. **Without stirring, don't use `do_mgL` as the oxygen in the water.**

### 3.5 Conductivity climbs all day

- 75 to 117 µS/cm on 14 Dec, and about 140 by the next morning. It was 0 for most of 12 Dec. pH has also drifted, from about 6.0 on 7 Dec to 6.9.
- Clean DI water should be near 0. The likely source is the pH probe, which slowly releases salt (KCl) into the small beaker. Evaporation adds to it. Not proven: **change the water and see if it drops and climbs again.**
- It switched between 0 and about 15 on 8 to 12 Dec. This probe can't read reliably below about 5 µS/cm, which explains the zeros but not every jump.

### 3.6 Humidity: 31, 33 and 26 %

Warm air reads a lower RH for the same moisture. Converted to dew point, SHT45 and SEN66 agree (both 5.7 °C). BME688 gives 4.8 °C, so it also reads slightly dry. **Use `sht_RH`.**

### 3.7 Light: two lux sensors that swap places

`ltr_lux` was higher until about 16:39 and `lux` was higher after it. Both stepped at 10:11 and 16:39, when someone was at the cube. They sit at different spots on the lid, so moving the cube or a shadow affects them differently. The lab lights were on all night, so there is no dark period. **Use `lux`.**

### 3.8 Magnetometer reads 249 µT

Earth's field is about 55 µT. The rest is a fixed offset, most likely from steel and electronics nearby. It can't be calibrated without a reference. It also jitters by 6 to 8 µT because it logs single fast samples. Use averaged changes only.

### 3.9 Not faults

- **Pressure fell 23 hPa** (1008 to 985). Weather data for Toronto shows the same fall, within about 2 hPa every hour. BMP580 and BME688 differ by a steady 0.26 hPa. Use `bmp_hPa`.
- **VOC hit 500 at 17:24.** BME688 gas resistance fell from 59k to 12k ohm at the same time, so it was real: a solvent or similar used nearby. It took about 45 minutes to clear.
- **SEN66 after a restart:** for about 2 minutes it shows 26 °C, low RH, and VOC and NOx of 0. Ignore those rows.

## 4. Not working, and why

| Item | Why | What it needs |
|---|---|---|
| Scale | The amplifier board (NAU7802) upsets the shared sensor wiring and knocks out IR, TMP117, H2 and Atlas. It failed even from a cold start with its connector repaired. | A new board. The load cell measures fine. Then re-enable it in the logger and recalibrate with the 13.8 g weight. |
| pH, EC, DO accuracy | pH and EC have no calibration stored. DO was calibrated on 15 Dec but needs stirred water. All three assume 20 or 25 °C water instead of using the RTD's reading. | Calibrate: pH 7, 4, 10; EC dry then standards. Stir the beaker for DO. Then feed `rtd_C` to them. |
| UV and H2 | Working, but only ever read 0 | One test each: sunlight or a UV lamp; a known hydrogen source |

## 5. Fixed during this check (running since 15 Dec 10:48)

- **UV reading:** the sensor library could return before a new UV measurement had finished. The logger now waits for one. Earlier zeros are plausible but not proof.
- **H2 false value:** an invalid reply was logged as 65,535 ppm, 3 times each on 9 and 10 Dec. It now leaves the cell empty. **Delete those 6 values before using H2 data from those days.**

After the restart every sensor came back, with only the two scale columns empty.

## 6. Before the lab PC takes over

1. On the lab PC, run `setup_lab_pc.ps1` and then `pi\pi_status.ps1`. Expect "empty 2 of 59 columns".
2. Turn off sleep on that PC and leave the account signed in.
3. Once new files are arriving, remove the sync task from the laptop.

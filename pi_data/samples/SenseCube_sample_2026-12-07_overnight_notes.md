# SenseCube sample recording: notes

**File:** `SenseCube_sample_2026-12-07_overnight.csv`
**Window:** 7 Dec 2026 17:00 to 8 Dec 2026 09:00 (16 hours, overnight, lab lights on)
**Rows:** 13,982, one about every 4 seconds, no gaps. Every column is 100 % filled.
**Columns:** 56 (time plus 55 measurements).

## What is in it

| Group | Columns | Sensor |
|---|---|---|
| Light | `uv_index`, `ltr_lux`, `lux`, `415nm` … `680nm`, `clear`, `nir` | LTR390, VEML7700, AS7341 |
| Air temperature, humidity, pressure | `tmp117_C`, `sht_C`, `sht_RH`, `bme_C`, `bme_RH`, `bme_hPa`, `bmp_C`, `bmp_hPa` | TMP117, SHT45, BME688, BMP580 |
| Air quality | `pm1/pm25/pm4/pm10_ugm3`, `co2_ppm`, `voc_index`, `nox_index`, `sen66_C`, `sen66_RH`, `gas_ohm`, `H2_ppm`, `gas_board_C` | SEN66, BME688, hydrogen board |
| Presence | `radar_presence`, `ir_presence`, `ir_motion`, `ir_person`, `ir_ambient_C` | C4001 radar, STHS34PF80 |
| Motion and field | `accel_x/y/z_g`, `accel_C`, `mag_x/y/z_uT` | ADXL355, MLX90393 |
| Sound | `mic_left/right_dbfs`, `mic_left/right_dbspl` | 2 × SPH0645 |
| Probe temperature | `thermocouple_C`, `tc_cold_junction_C` | Type-K on MCP9601 |
| Liquid (DI water in a beaker) | `do_mgL`, `pH`, `ec_uScm`, `rtd_C` | Atlas EZO circuits |

## Read these with care

- **Liquid probes are not calibrated yet.** They are on factory defaults. Temperature (`rtd_C`) is trustworthy. pH is stable but unverified. Dissolved oxygen reads about half the expected value. Conductivity reads 0 because DI water is below the probe's range.
- **Scale (evaporation) is left out.** The load cell amplifier board has a fault and its readings were invalid for this window.
- **Sound level (`dbspl`)** is computed from the microphone's datasheet sensitivity, not calibrated against a sound meter. Treat it as approximate, good for changes.
- **Magnetometer** has not had its offset calibrated. It reads about 250 µT in total, several times the Earth's field (about 55 µT), so it is picking up nearby steel or electronics as well. Use it for changes, not absolute field.
- **`voc_index` and `nox_index`** are relative indices (100 = the sensor's own recent average for VOC), not concentrations.
- **Temperatures inside the cube** (`accel_C`, `tc_cold_junction_C`, `gas_board_C`, `ir_ambient_C`) run a few degrees above room temperature because of the electronics. `tmp117_C` and `sht_C` are the room readings.

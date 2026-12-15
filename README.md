# SenseCube

A small tower that watches a lab bench: air, light, sound, motion, people nearby, and a beaker of water. A Raspberry Pi inside reads every sensor about every 4 seconds and takes a photo every 5 minutes, day and night. A Windows PC copies the data over the network.

**The Pi does the logging on its own.** If the PC is off or asleep nothing is lost; the next copy catches up.

### Status on 15 December 2026

| | |
|---|---|
| Logging | Running. Every fitted sensor works except the scale. |
| Scale | Not working: faulty board, unplugged. Its two columns stay empty. |
| Dissolved oxygen | Calibrated 15 Dec. **Only valid while the water is being stirred.** |
| pH and conductivity | Logging but **not calibrated**. Use for changes, not exact values. |

### Contents

1. [Set up a lab PC](#1-set-up-a-lab-pc)
2. [Everyday tasks](#2-everyday-tasks)
3. [Rules that protect the cube](#3-rules-that-protect-the-cube)
4. [The data files](#4-the-data-files)
5. [Which reading should I use?](#5-which-reading-should-i-use)
6. [Every sensor and column](#6-every-sensor-and-column)
7. [The water probes](#7-the-water-probes)
8. [If something goes wrong](#8-if-something-goes-wrong)
9. [How the Pi works](#9-how-the-pi-works)
10. [What every script does](#10-what-every-script-does)
11. [Still to do](#11-still-to-do)
12. [Where everything is](#12-where-everything-is)

---

## 1. Set up a lab PC

Works on Windows 10 or 11. Allow about 10 minutes, plus the first copy (over 1 GB, mostly photos).

**Step 1. Install Tailscale** from https://tailscale.com/download/windows and sign in to the lab's Tailscale network, the one that lists `sensecube`. This is the private network the PC uses to reach the Pi.

**Step 2. Get this repo.** It is private, so the PC needs a GitHub account with access. Either use Git:

```powershell
git clone https://github.com/AviS2007/SenseCube.git
```

or, without Git, open https://github.com/AviS2007/SenseCube, choose **Code > Download ZIP**, and unzip it.

**Step 3. Run the setup.** Open PowerShell in the `SenseCube` folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File setup_lab_pc.ps1 -Dest "$HOME\SenseCubeData"
```

It checks Tailscale, logs in to the Pi, copies all the data into a `SenseCubeData` folder in your user folder, then repeats the copy every 15 minutes. It needs no admin rights and is safe to run again. If something is missing, it says what to do and stops.

> **If it can't log in to the Pi:** it makes a key and prints one command. Run that command on a PC that already reaches the Pi, then run the setup again.

**Step 4. Keep the PC awake.** The copy only runs while the PC is on and an account is signed in. Locking the screen is fine. This turns off sleep while plugged in:

```powershell
powercfg /change standby-timeout-ac 0
```

**Step 5. Check it worked.**

```powershell
powershell -ExecutionPolicy Bypass -File pi\pi_status.ps1
```

You should see every service `active`, a `last row` from a few seconds ago, and `empty 2 of 59 columns: scale_raw scale_g`. After 15 minutes, check that a new line has appeared in `SenseCubeData\sync_log.txt`.

**Step 6. Stop the copy on the old PC**, once the new one is working. Run this on the old PC:

```powershell
Unregister-ScheduledTask "SenseCube Pi sync"
```

Photos can show people in the lab, so think about who can open the data folder on a shared PC.

---

## 2. Everyday tasks

Run these in PowerShell from the `SenseCube` folder.

| I want to | Command |
|---|---|
| Check the cube is healthy | `powershell -ExecutionPolicy Bypass -File pi\pi_status.ps1` |
| Copy new data right now | `Start-ScheduledTask "SenseCube Pi sync"` |
| See when data was last copied | Open `sync_log.txt` in the data folder |
| Log in to the Pi | `ssh sensecube` |
| Watch readings live (Ctrl+C to stop) | `ssh -t sensecube journalctl -u sensecube-logger -f` |
| Restart the logger | `ssh sensecube sudo systemctl restart sensecube-logger` |
| Shut the Pi down safely | `ssh sensecube sudo systemctl poweroff` |
| Get the latest version of this repo | `git pull` |

**Changing the code on the Pi:** edit the file in `pi\`, preview, then install. Run `git pull` first, because installing from an old copy undoes newer fixes.

```powershell
powershell -ExecutionPolicy Bypass -File pi\deploy_to_pi.ps1 -DryRun
```

```powershell
powershell -ExecutionPolicy Bypass -File pi\deploy_to_pi.ps1
```

---

## 3. Rules that protect the cube

- **Shut the Pi down before unplugging it.** Run the shut-down command, then wait for the green light to go out. A sudden power cut has corrupted its Wi-Fi settings before.
- **Never take the SD card out.** It is hard to reach, and everything can be done over the network.
- **Power down before plugging or unplugging any sensor board.**
- **Do not reconnect the old scale board.** It stops several other sensors from working.
- **Never put keys or passwords in this repo.**

---

## 4. The data files

| What | Where, inside the data folder | Size |
|---|---|---|
| Readings | `data\2026-12-14.csv`, one file per day | about 6.5 MB a day |
| Photos | `photos\2026-12-14\030025.jpg`, named by time (03:00:25) | about 110 MB a day |
| Copy history | `sync_log.txt` | small |

- Each row is one round of all the sensors, about 4.3 seconds apart. Times are Toronto time.
- **An empty cell means that sensor gave no valid reading in that round.** One now and then is normal. A whole empty column means a problem.
- A file named like `2026-12-02-old-162252.csv` holds that day's earlier rows from before the columns changed.
- The Pi keeps its own copy of everything and nothing is deleted automatically. It has room for roughly a year more.
- The CSVs in `pi_data\` in this repo are a snapshot up to 14 December. New data is in the lab PC's data folder and on the Pi, not on GitHub.

**Ignore the first 2 minutes after a restart.** The air quality sensor shows about 26 °C with VOC and NOx at 0 while it starts up, and the microphones are blank for the first few rows.

---

## 5. Which reading should I use?

Several sensors measure the same thing and disagree, mostly because of where they sit. Use these:

| For | Use | Not |
|---|---|---|
| Air temperature | `sht_C` | `bme_C`, `bmp_C`, `tmp117_C`: warmed by the cube |
| Humidity | `sht_RH` | `bme_RH`: reads low because that board runs warm |
| Air pressure | `bmp_hPa` | |
| Water temperature | `rtd_C` | |
| Light level | `lux` | `ltr_lux`: backup |
| Is someone here? | `ir_person` | `radar_presence`: also sees moving machines |
| CO2 and dust | `co2_ppm`, `pm25_ugm3` | |
| Solvents or fumes | `voc_index`, with `gas_ohm` dropping at the same time | |
| Noise | `mic_left_dbspl` or `mic_right_dbspl` | |

The full comparison and the reason for each difference is in the [14 December data check](docs/data_check_2026-12-14.md).

---

## 6. Every sensor and column

### Air

| Sensor | Columns | Where | Notes |
|---|---|---|---|
| **SHT45** temperature and humidity | `sht_C`, `sht_RH` | Lower bay, by the side vents | The main air readings. |
| **SEN66** air quality | `pm1_ugm3`, `pm25_ugm3`, `pm4_ugm3`, `pm10_ugm3`, `co2_ppm`, `voc_index`, `nox_index`, `sen66_C`, `sen66_RH` | Lower bay, rear vents | VOC and NOx are indexes against the recent past, not amounts: VOC 100 and NOx 1 are normal. They relearn for about an hour after a restart. |
| **BMP580** pressure | `bmp_hPa`, `bmp_C` | Middle bay | Pressure matched Toronto weather data within about 2 hPa. |
| **BME688** gas | `gas_ohm`, `bme_C`, `bme_RH`, `bme_hPa` | Lower bay, right wall | `gas_ohm` **falls** when there are fumes. |
| **SEN0473** hydrogen | `H2_ppm`, `gas_board_C`, `gas_type` | Lower bay, front vents | Factory calibrated. Has only ever read 0; not yet tested with hydrogen. |

### Light

| Sensor | Columns | Where | Notes |
|---|---|---|---|
| **VEML7700** light level | `lux` | Lid | The main light reading. Relative, because it sits under a diffuser. |
| **LTR390** UV and light | `uv_index`, `ltr_lux` | Lid | UV reads 0 indoors, as expected. Not yet tested with a UV source. |
| **AS7341** colour | `415nm`, `445nm`, `480nm`, `515nm`, `555nm`, `590nm`, `630nm`, `680nm`, `clear`, `nir` | Lid | Raw counts for each colour band, for comparing over time. |

### People, motion and sound

| Sensor | Columns | Where | Notes |
|---|---|---|---|
| **STHS34PF80** infrared presence | `ir_person`, `ir_presence`, `ir_motion`, `ir_ambient_C` | Front | `ir_person` is 1 when someone is there. The others are raw signals. |
| **C4001** radar | `radar_presence` | Front | Sees any movement from 0.6 to 2.4 m, machines included. Point it where nothing else moves. |
| **Camera** | photos | Front | One every 5 minutes. |
| **ADXL355** vibration | `accel_x_g`, `accel_y_g`, `accel_z_g`, `accel_C` | Foot | Sudden jumps mean the cube was bumped or moved. |
| **Two microphones** | `mic_left_dbfs`, `mic_right_dbfs`, `mic_left_dbspl`, `mic_right_dbspl` | Side walls | Sound level only; **no audio is saved**. `dbspl` is approximate. A quiet lab reads about 60. |
| **MLX90393** magnetic field | `mag_x_uT`, `mag_y_uT`, `mag_z_uT` | Middle bay | Use averaged changes only. Nearby steel and magnets shift it. |

### Contact temperature

| Sensor | Columns | Where | Notes |
|---|---|---|---|
| **TMP117** | `tmp117_C` | Taped to the foot | The temperature of the cube's base, not the air. |
| **Type-K thermocouple** (MCP9601) | `thermocouple_C`, `tc_cold_junction_C` | Probe on a lead, out the back | Reads whatever the tip touches. Fix the tip in one place. `tc_cold_junction_C` is the circuit board's own temperature. |

### Water

| Sensor | Columns | Notes |
|---|---|---|
| **Atlas dissolved oxygen** | `do_mgL` | See [the water probes](#7-the-water-probes) |
| **Atlas pH** | `pH` | |
| **Atlas conductivity** | `ec_uScm` | |
| **Atlas temperature** | `rtd_C` | |

### Not working or not fitted

| Item | Columns | State |
|---|---|---|
| **Scale** (NAU7802 and load cell) | `scale_raw`, `scale_g` | Empty. Needs a new board; the load cell is fine. |
| Thermal camera, wind sensor, ADS1115 | none | Planned, never fitted |

---

## 7. The water probes

| Probe | Colour | Calibrated? | Looking after it |
|---|---|---|---|
| **Dissolved oxygen** | Yellow | **Yes**, in air, 15 Dec 2026 | Needs moving water. Dab the tip gently; it has a thin membrane. |
| **pH** | Red | No | Keep it in pH storage solution when not in use, not in DI water. |
| **Conductivity** | Green | No | Rinse with DI between samples. Can't read reliably below about 5 µS/cm. |
| **Temperature** | | Not needed | |

**Things to know**

- **Oxygen needs stirring.** The probe uses up the oxygen around its tip, so in still water the reading sinks. In our test it read 7.0 to 7.4 mg/L while swirled and fell to 4.7 within 4 minutes of stopping. Use a small stir bar on low, clear of the probes, and keep the stir plate away from the cube because its magnet affects `mag_*`.
- **Oxygen data from before 15 Dec, 11:15** is on the old scale. Multiply it by 0.787 to compare it with newer data.
- **Conductivity creeps up in a small beaker of DI water.** It went from 75 to 117 µS/cm in one day. The likely cause is salt that a healthy pH probe slowly releases, plus evaporation. This isn't proven. Change the water regularly.

**How to calibrate**

| Probe | Steps |
|---|---|
| Oxygen | Rinse, dab dry, hold in open air until steady (it took about 10 minutes), then save. It should then read about 9.1. |
| pH | pH 7 first, then 4, then 10. Rinse and dab dry between each. |
| Conductivity | Completely dry first, then a standard close to your sample. 84 or 1,413 µS/cm suits this water. |

DI water is **not** a calibration standard. The calibration is stored on the circuit board in the cube, not in the probe. There is no calibration script yet: each step is saved by sending the Atlas `Cal` command to that board (addresses are in [section 9](#9-how-the-pi-works)).

---

## 8. If something goes wrong

Start with `pi_status.ps1`. It usually points to the cause.

| What you see | Likely cause | What to do |
|---|---|---|
| No new files on the PC, but the Pi is fine | The PC was asleep, off or signed out | Run `Start-ScheduledTask "SenseCube Pi sync"`, then turn off sleep |
| "Pi not reachable" | Tailscale is off on the PC, or the Pi has no Wi-Fi or power | Open Tailscale and check it is connected. Try `tailscale ping sensecube`. Check the Pi has power. |
| Pi dropped off UofT Wi-Fi for good | The password of the UofT account stored on the Pi changed | See [Wi-Fi](#wi-fi) below |
| One column went empty | That sensor stopped answering | The logger retries by itself. If it stays empty, restart the logger. |
| IR, TMP117, H2 and all water probes empty together | Something is upsetting the shared sensor wiring. Last time it was the scale board. | Make sure the scale board is unplugged, shut down, then power up again |
| Most sensors empty at once | Loose plug on the sensor hub inside the cube | Shut down, reseat the plug, power up |
| Radar says "present" all the time | A machine is moving within 2.4 m | Turn the cube, or use `ir_person` |
| Oxygen reads low or sinks | Still water | Stir it |
| `thermocouple_C` jumps | The probe tip was moved | Put it back and fix it in place |

To see recent sensor errors:

```powershell
ssh sensecube "journalctl -u sensecube-logger --since today | grep -E 'ERROR|FAILED'"
```

---

## 9. How the Pi works

A Raspberry Pi Zero 2 W running Raspberry Pi OS Lite (64-bit). Name and user are both `sensecube`. Tailscale address: 100.72.123.120.

### What runs on it

| Service | What it does |
|---|---|
| `sensecube-logger` | Reads the sensors and writes the CSV. Restarts itself if it crashes. |
| `sensecube-photo.timer` | Takes a photo every 5 minutes |
| `wifi-watchdog.timer` | Checks the network every minute and repairs the connection if it drops |
| `sensecube-diag.timer` | Saves a health report 90 seconds after each boot |
| `tailscaled` | Keeps the Pi on the lab's Tailscale network |

After a power cut everything starts by itself. The Pi has no clock battery, so the logger waits up to a minute for the correct time from the network.

### Wi-Fi

The Pi uses **UofT** Wi-Fi and falls back to the Windows hotspot **OT2-Uplink**. It can only use 2.4 GHz.

The UofT login is **one person's UTORid**. If that password changes, or the person leaves, the Pi loses UofT. To update it:

1. Turn on the `OT2-Uplink` hotspot (2.4 GHz) and wait a few minutes for the Pi to join.
2. Run `ssh -t sensecube sudo ./set-uoft.sh` and enter the new login when asked. Nothing is shown as you type the password.
3. Run `ssh sensecube sudo systemctl reboot`.

### How the sensors are wired

For fault-finding. Most sensors go through a hub (PCA9548, address 0x70) that splits one connection into 8 channels.

| Connection | Sensors and addresses |
|---|---|
| Main bus (1) | Hub 0x70, LTR390 0x53, VEML7700 0x10, AS7341 0x39 |
| Hub channel 0 | BMP580 0x47, MLX90393 0x18 |
| Hub channel 1 | BME688 0x77, SHT45 0x44 |
| Hub channel 2 | Empty (planned thermal camera) |
| Hub channel 3 | C4001 radar 0x2A |
| Hub channel 4 | Empty (scale 0x2A goes here) |
| Hub channel 5 | STHS34PF80 0x5A |
| Hub channel 6 | TMP117 0x48, hydrogen 0x74 |
| Hub channel 7 | Atlas oxygen 0x61, pH 0x63, conductivity 0x64, temperature 0x66 |
| Second bus (3) | MCP9601 thermocouple 0x67, SEN66 0x6B |
| SPI | ADXL355 |
| I2S | Both microphones |
| Camera port | Camera Module 3 Wide |

---

## 10. What every script does

### On the PC

| File | What it does |
|---|---|
| `setup_lab_pc.ps1` | One-time setup of a new PC. `-Dest` picks the data folder; `-NoTask` skips the 15-minute copy. |
| `pi\pi_status.ps1` | Health check: network, services, power, disk space, newest row, empty columns |
| `pi\sync_from_pi.ps1` | Copies new and changed data. The 15-minute task runs this. If you run it yourself, add the same `-Dest`. |
| `pi\deploy_to_pi.ps1` | Installs changed files from `pi\` on the Pi and restarts what changed. `-DryRun` only lists them. |

### On the Pi

| File in `pi\` | What it does |
|---|---|
| `sensecube_read.py` | **The logger.** Each sensor is read on its own, so one failure never stops the rest. Missing sensors are retried every minute. |
| `sensecube_photo.py` | Takes one photo |
| `sensecube_check.py` | Lists which sensors answer. For bench testing; stop the logger first. |
| `scale_cal.py` | Calibrates the scale, once it has a new board |
| `set-uoft.sh` | Changes the UofT Wi-Fi login |
| `wifi-watchdog.sh` | Repairs the Wi-Fi: reconnects after 3 failed checks, reloads the driver after 6, and restarts the Pi (at most once an hour) if it sees no networks at all |
| `sensecube-diag` | Writes the boot health report |
| `*.service`, `*.timer` | Tell the Pi when to run each of the above |
| `journald-sensecube.conf` | Keeps up to 1 GB of logs |
| `requirements-pi.txt` | Python packages the logger needs |
| `config_additions.txt`, `sdcard\` | Only for setting up a new SD card from scratch |

---

## 11. Still to do

- [ ] **Scale:** fit a new NAU7802 board on hub channel 4, with the power off. Check the other sensors still read, turn the scale back on in `sensecube_read.py` (the `add("NAU7802", ...)` line), then run `scale_cal.py` with the 13.8 g weight.
- [ ] **Oxygen:** add gentle stirring to the beaker.
- [ ] **pH and conductivity:** calibrate.
- [ ] **Water probes:** use `rtd_C` to correct the other three. They currently assume 20 or 25 °C.
- [ ] **Radar:** turn the cube away from the gantry machine.
- [ ] **Thermocouple:** fix the tip in one place.
- [ ] **Air temperature:** compare `sht_C` with a trusted thermometer once.
- [ ] **UV and hydrogen:** test each once with a real source.
- [ ] **Wi-Fi:** replace the personal UTORid with a lab account, if UofT allows it.

---

## 12. Where everything is

| Folder or page | What's in it |
|---|---|
| `pi/` | All the code for the Pi, and the PC scripts |
| `pi_data/` | Data snapshot up to 14 December 2026, and samples |
| [docs/data_check_2026-12-14.md](docs/data_check_2026-12-14.md) | Full check of one day: every sensor, every disagreement and why |
| [docs/hardware_and_cad.md](docs/hardware_and_cad.md) | Parts, printing, CAD tools, design changes and open hardware items |
| [docs/pi_history.md](docs/pi_history.md) | Dated technical notes from building the Pi |
| [docs/SenseCube_v3_build_guide.md](docs/SenseCube_v3_build_guide.md) | Build order and wiring, from the original v3 |
| `docs/sensor_guide.html`, `docs/insert_guide.html` | Step-by-step assembly guides (download and open in a browser) |
| `releases/SenseCube_v6/` | Current parts to print |
| `cad/` | Design files and scripts |
| `reference/` | The original v3 package and design document |

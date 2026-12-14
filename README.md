# SenseCube

Five-sense environment tower on a Raspberry Pi Zero 2 W. Current design: **v6**. Edit v6 in place; only move to a new version number when that's decided.

## Set up a lab PC to collect the data (about 10 minutes)

The Pi logs on its own, around the clock; a PC only collects copies of the data. Any Windows 10/11 PC on the lab tailnet can do it. No admin rights needed, apart from installing Tailscale.

1. **Install Tailscale** and sign in to the lab tailnet, the one that lists `sensecube`: https://tailscale.com/download/windows (or `winget install Tailscale.Tailscale`).
2. **Get this repo** (private: the PC's GitHub account needs access): `git clone https://github.com/AviS2007/SenseCube.git`, or open that page and use Code > Download ZIP.
3. **Run the setup** from the repo folder in PowerShell:

   ```powershell
   powershell -ExecutionPolicy Bypass -File setup_lab_pc.ps1
   ```

   It checks Tailscale, logs in to the Pi, and adds `ssh sensecube` as a shortcut. It copies everything the Pi has into `pi_data\` (the first copy is about 1 GB, mostly photos). Then it makes the scheduled task **"SenseCube Pi sync"**, which copies new data every 15 minutes while someone is logged in. Use `-Dest D:\SomeFolder` to keep the data outside the repo, or `-NoTask` to skip the task. It is safe to run again. If anything is missing, it says what to do and stops.

   If the PC can't log in, the tailnet's access rules don't let this PC use Tailscale SSH. The script then makes a key and prints a one-line command to authorise it from a PC that can already log in.

**Day to day**

| To | Run (from the repo folder) |
|---|---|
| See if the cube is healthy (network, services, power, newest row, empty columns) | `powershell -ExecutionPolicy Bypass -File pi\pi_status.ps1` |
| Copy new data now | `powershell -ExecutionPolicy Bypass -File pi\sync_from_pi.ps1` |
| Log in to the Pi | `ssh sensecube` |
| Follow the logger live | `ssh -t sensecube journalctl -u sensecube-logger -f` |
| Put changed Pi code/config from this repo onto the Pi | `powershell -ExecutionPolicy Bypass -File pi\deploy_to_pi.ps1 -DryRun`, then without `-DryRun` |

Run the 15-minute sync on **one** PC at a time if the CSVs go into git: two PCs committing the same growing day file will conflict. To stop the task on a PC: `Unregister-ScheduledTask "SenseCube Pi sync"`.

**Safety rules for the cube:** never take the SD card out. Shut the Pi down before cutting power (`ssh sensecube sudo systemctl poweroff`, then wait for the green LED to go out). Power it down before plugging boards in or touching the scale terminals.

## What's where

| Folder | Contents |
|---|---|
| `releases/SenseCube_v6/` | **What to print now:** P02 and P03 STL/STEP, `insert_guide.html`, `sensor_guide.html`, `inserts.json`, design script snapshot |
| `releases/SenseCube_v4/`, `SenseCube_v5/` | Earlier print sets. All v4 parts were printed; P07 and P11 were reprinted from v5. |
| `cad/scripts/` | The design and check tools (Python, OpenCascade). `design_v6.py` is the current design; v3–v5 are kept for history. |
| `cad/out_v6/` | Full v6 build: every part's STL and STEP, extra STEP (cables, plugs, boards), `inserts.json`, `p02fix_paths.json` |
| `cad/out_orig/`, `out_v4/`, `out_v5/` | Earlier full builds |
| `cad/vendor/` | Vendor 3D models the clash check uses (`named/`), the DFRobot SEN0473 drawing, and Adafruit's 5-port hub board file |
| `cad/reports/` | Clash reports (`real_v*.txt`) and insert checks (`ins_design_v*.txt`) |
| `cad/tools/` | Small helpers: STL volume, debug, the v4/v5 patch scripts, and a Fusion body-swap script template |
| `docs/` | `SenseCube_v3_build_guide.md` (bench bring-up and build order), plus working copies of the insert and sensor guides |
| `pi/` | Code for the Pi: `sensecube_read.py` (logger: all sensors, Atlas EZOs, mic levels), `sensecube_photo.py` + `sensecube-photo.timer/.service` (photo every 5 min), `sensecube_check.py` (one-shot sensor check), `scale_cal.py`, `sensecube-logger.service`, `config_additions.txt`, `sdcard/` (boot-partition files for a fresh card). Installed on the Pi too: `wifi-watchdog.sh/.service/.timer`, `sensecube-diag` + `.service/.timer`, `journald-sensecube.conf`, `set-uoft.sh`; `requirements-pi.txt` (logger venv). PC side: `sync_from_pi.ps1`, `pi_status.ps1`, `deploy_to_pi.ps1` |
| `reference/` | Yang's original v3 package (`yang_v3/`: assembly, review, purchase list, wiring spec, cable schedule, figures) and the design doc `Design_SCQ.docx` |

**Fusion 360** (project SDL1, folder *Yang*): `SenseCube v6` is the current assembly, with `P13 Foot stand-in` as its own parametric file, xref'd in. `SenseCube v3`, `v4` and `v5` are kept unchanged.

## Running the CAD tools

They use the Python venv at `C:\Users\avi1s\scad\venv` (Python 3.13, `cadquery-ocp` 7.9.3, `numpy`). Run them from `cad/scripts`:

```powershell
cd cad\scripts
C:\Users\avi1s\scad\venv\Scripts\python run_parts.py ..\out_v6 design_v6          # every printed/machined part -> STL + STEP
C:\Users\avi1s\scad\venv\Scripts\python check_real.py ..\vendor\named design_v6 design_v5 > ..\reports\real_v6.txt   # clash check with real vendor models (~3 min)
C:\Users\avi1s\scad\venv\Scripts\python check_inserts.py design_v6                 # heat-set insert wall check
C:\Users\avi1s\scad\venv\Scripts\python export_inserts.py design_v6 ..\out_v6\inserts.json
C:\Users\avi1s\scad\venv\Scripts\python export_extra.py ..\out_v6\extra_STEP design_v6 W_C06 M_Mated   # chosen components to STEP, world coords
```

After changing a part: rebuild, run the clash and insert checks, copy the changed STL/STEP into `releases/SenseCube_v6/`, then update the Fusion assembly.

## The Pi

- Raspberry Pi OS Lite 64-bit (Trixie), hostname `sensecube`, user `sensecube`.
- **Network (since 2026-12-14): UofT Wi-Fi + Tailscale.** The Pi joins **UofT** (WPA2-Enterprise, NetworkManager profile `UofT`, priority 20), with the PC hotspot **OT2-Uplink** kept as a fallback (priority 10). It is on the lab tailnet as `sensecube` (100.72.123.120, tagged device, Tailscale SSH on). So any tailnet PC reaches it with `ssh sensecube@sensecube`, wherever the Pi is. The Zero 2 W only does 2.4 GHz.
  - The UofT login is a personal UTORid stored on the Pi. If that password changes, the Pi drops off UofT. Turn the hotspot on, log in, and run `sudo ./set-uoft.sh` (it asks for the UTORid and password and echoes nothing). The photoreactor Pi (`photoreactor`) is set up the same way and has its own copy.
  - `wifi-watchdog.timer` checks the gateway every minute. After 3 failures it reconnects to the best known network in range, after 6 it reloads the Wi-Fi driver, and after 10+ with no networks visible it does a clean reboot (at most hourly).
  - Old key login still works: `~/.ssh/sensecube_ed25519` on the original laptop. Keys are deliberately **not** in this repo; never commit them.
- `config.txt` additions are in `pi/config_additions.txt` (mux with `disconnect_on_idle`, software I2C bus 3 on GPIO23/24, SPI, mux reset on GPIO17, camera).
- **Logging (installed 2026-12-02):**
  - The `sensecube-logger` service (venv `~/sensecube/venv`) writes one 61-column CSV per day to `~/sensecube/data/`, every ~3–4 s. It covers every sensor, the 4 EZOs (`do_mgL, pH, ec_uScm, rtd_C`), the mic levels (`mic_*_dbfs` and `mic_*_dbspl`) and the SEN66 (added 2026-12-02 16:22: `pm1/pm25/pm4/pm10_ugm3, sen66_C, sen66_RH, voc_index, nox_index, co2_ppm`). When the column layout changes, that day's earlier rows are kept as `<date>-old-HHMMSS.csv`.
  - Mic notes: the left and right I2S slots are swapped in software, because the left mic's SEL is tied to 3V. The first 8 s of capture are discarded. dB SPL = dBFS + 123 (datasheet −26 dBFS at 94 dB SPL, +3 dB because dBFS here is RMS against peak); unweighted, nominal sensitivity. A quiet room reads about −64 dBFS ≈ 59 dB SPL.
  - SEN66 notes: CO₂ is empty for the first few seconds after start. The VOC and NOx indices restart their learning every time the logger restarts and need roughly an hour before they mean much (VOC 100 = this location's normal; NOx 1 = normal).
  - Radar (C4001) tuned 2026-12-03: range 0.6–2.4 m (was 0.6–6 m), trigger sensitivity 3 (was 5), hold sensitivity 4 (was 7), hold time 15 s. With the factory settings it read "present" ~87 % of the night while the IR sensor saw nobody. The logger re-applies the tuning at start-up (`C4001.TUNING` in `sensecube_read.py`). 2.4 m is the shortest range the radar accepts. For "is someone at the cube", `ir_person` is the better signal.
  - Most temperatures read 29–40 °C and RH ~20 % because the electronics heat the inside of the cube; they are not room conditions.
  - The service re-attaches the mux before it starts, in case the mux missed its probe at boot.
  - `sensecube-photo.timer` takes a still every 5 min to `~/sensecube/photos/<date>/HHMMSS.jpg`, not rotated: raw frames are upright with the cube standing in place (checked 2026-12-02).
  - Follow the log with `journalctl -u sensecube-logger -f`.
  - **On the PC:** `pi\sync_from_pi.ps1` copies new and changed logs and photos into `pi_data\` over the network (Tailscale name `sensecube`, falling back to the hotspot name `sensecube.mshome.net`). It never needs the SD card out. `setup_lab_pc.ps1` sets it up on a new PC. Run it with `powershell -ExecutionPolicy Bypass -File pi\sync_from_pi.ps1`. `pi_data\data\*.csv` is tracked by git; photos and `sync_log.txt` are ignored. The Windows scheduled task **"SenseCube Pi sync"** runs it every 15 min; remove it with `Unregister-ScheduledTask "SenseCube Pi sync"`.
  - **No clock battery:** the timestamps are only right once the Pi has had network time since boot.
- **Status 2026-12-02:** the old card's install stopped booting, so the card was reimaged (Pi OS Lite 64-bit, built 2026-12-01). The Pi now comes up at `192.168.137.202` (MAC 88:a2:9e:b5:41:7f). `pi/sdcard/` holds the files to copy onto a freshly flashed card's boot partition (`user-data`, `meta-data`, the `config.txt` block, plus `network-config` from `pi/sdcard_backup_2026-12-02/`, which is git-ignored because it holds the Wi-Fi password). About 90 s after each boot the Pi writes `sensecube_diag.txt` to the boot partition. The device at .93 is the photoreactor's Pi: leave it alone.
- **Sensor check 2026-12-02, afternoon: every fitted device answers.** All fitted I2C sensors, the 4 Atlas EZOs (I2C mode), MCP9601, SEN66 and the ADXL355 (AD 1D ED). Camera Module 3 Wide (IMX708) detected and takes stills (rpicam-still); ch2 (MLX90640) isn't fitted.
  - **Real readings (logger venv now on the Pi at `~/sensecube/venv`):** LTR390, VEML7700, AS7341, BMP580, MLX90393, BME688, SHT45, C4001, NAU7802 (raw only), STHS34PF80, TMP117, H2, MCP9601 and ADXL355 all return plausible values. The EZOs answer `R` (no probes yet: RTD gives -1023, pH/DO/EC meaningless).
  - **Mics work.** The first ~7 s of any capture is garbage; real audio after that. The tap test showed each mic on its own channel, but swapped: the left mic is in the right slot. The guide's "left SEL → 3V" was wrong; it's handled in software. Also: scale not calibrated (`scale_cal.py`), MLX90640 not fitted, Atlas probes not attached or calibrated, type-K probe response untested.
  - **Intermittent main bus = the plug at the mux input.** Wiggling it brought the bus up and down live. Secure it, e.g. replace the lead or tack it down once seated. If the mux was absent at boot, the channel buses won't exist; rebind without rebooting: `echo 1-0070 | sudo tee /sys/bus/i2c/drivers/pca954x/bind`.
  - **Always shut the Pi down before cutting power** (`sudo poweroff`, wait for the green LED to go out). A power cut emptied NetworkManager's netplan Wi-Fi file (`/etc/netplan/90-NM-*.yaml`, 0 bytes) and the Pi lost Wi-Fi. The fix was a NetworkManager keyfile, `/etc/NetworkManager/system-connections/OT2-Uplink.nmconnection`, written by a one-time `systemd.run=` script on the boot partition. Pi OS here ignores a changed cloud-init `instance_id`.
  - The Pi Zero 2 W only does 2.4 GHz. The PC hotspot follows the band of the PC's own Wi-Fi, so if the PC is on 5 GHz eduroam/UofT, the Pi can't see OT2-Uplink.

- **Status 2026-12-14: everything logs except the scale.**
  - **Scale board (NAU7802) is faulty and disconnected.** With it attached, any access to mux ch4 corrupts the mux: ch5–ch7 (IR, TMP117, H2, Atlas) stop answering, even from a cold start and after its broken connector pin was fixed. The logger leaves it out (`add("NAU7802", ...)` is commented out), so `scale_raw`/`scale_g` stay empty. The load cell itself measures fine and can be reused. With a new board: power down, plug into ch4, check the bus, re-enable that line, recalibrate with `scale_cal.py` (empty pan, then 13.8 g).
  - The Atlas reader now starts if any EZO answers, and a missing card gives an empty column instead of stopping all four.
  - The journal keeps up to 1 GB (`journald-sensecube.conf`); 60 MB only held ~7 h.
  - The magnetometer is left raw (no reference to calibrate against).

## Skin pod load-cell fix (2026-12-03, v6 in place)

The v3–v5 pod modelled the TAL221 as a plain block. The real cell (HT Sensor drawing) has, at each end, 2 holes **6 mm apart across the width, 3.5 mm from the end**: M3 threaded at the wire end, Ø3.2 clearance at the other. Only the 7 mm end blocks may touch anything; the middle 33 mm flexes. Changes:
- **P08 pod housing:** pedestal holes moved to that pattern (2 × M3×15 pan head from under the pod, up into the cell's threads). The pedestal now touches only the fixed end block, with 1 mm under the beam.
- **P14 pan adapter (new, PETG):** bolts to the load end with **one M3×10 pan head** up through one of the Ø3.2 holes into one M3 heat-set insert (4 mm engagement).
  - Two side lips hug the cell's end block so it can't swing.
  - Only one screw because two M3 inserts 6 mm apart would leave a 1.3 mm web, and M2.5×10 isn't in stock (M2.5×6 is too short).
  - It clears the flexure by 0.8 mm.
  - Fit it on the bench before the cell goes onto the pedestal.
- **P15 evaporation pan (new, PETG), replacing the machined C02:** same Ø44 dish. It lifts off the adapter's Ø6 post (Ø6.3 socket) for filling and cleaning. Print upright with supports under the dish.
- **P09 pod lid:** pan hole Ø8 → Ø13.
- Checks: no new clashes for the pod parts (`cad/reports/real_v6.txt`); the P14 inserts pass the wall check.
- The Fusion v6 assembly is **not** updated yet.

## P10 probe rack for the flanged beakers (2026-12-04, v6 in place)

The lab's 250 mL beakers are flanged (calipers: flange OD 75.6, body OD 68.2, flare 7 mm deep, spout 15.4 wide). The old rack's tabs sat at Ø70.8–75.2, so they hit the flange.
- **Tabs moved out** to grip the outside of the flange lip: inner faces Ø76.4 (0.4 mm clearance per side), 2.4 mm thick, 5 mm deep (inside the 7 mm flare).
- Bar lengthened from 80 to 85.2 mm to carry them. The probe holes, set-screw pads and M3 inserts are unchanged.
- Fit it with the bar at about 90° to the spout.
- **Fusion part (2026-12-07):** "SenseCube P10 Probe rack (flanged beaker)" in SDL1 / Yang. Parametric (26 user parameters, e.g. `flange_od`, `tab_clear`, probe diameters and spacings); this is the copy to edit. It is not yet inserted into the SenseCube v6 assembly.
- The beaker model in `design_v6.py` now has the measured flange. `releases/SenseCube_v6/` has the new P10 STL and STEP.

## Open items

- **Foot trunk** (mux ch6 → TMP117) routes at about 263 mm. A 200 mm Qwiic is too short; use a ≥ 300 mm or the 500 mm one.
- **Type-K probe:** no panel jack was bought. The probe lead comes in through the old jack opening below the MCP9601. Send the lead diameter to turn that opening into a proper cable hole with strain relief.
- **P13 foot stand-in:** edits made in its Fusion file don't flow back into `design_v6.py` or the machined C01 foot.
- **Guessed sizes** (no vendor 3D model): the Atlas EZO circuits and carriers (stack set from the fit test: 15.5 mm pitch), the MCP9601 terminal block, and the mic mounting-hole spacing (photo-measured). Check with calipers before a print that depends on them.
- **Parts never bought** (removed from the model): Rev P wind sensor, ADS1115, 12 V boost, 1N4148, USB-C breakout 4090, MF-R250, Omega MPJ-K-F jack.

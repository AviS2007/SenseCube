# SenseCube hardware and CAD notes

For anyone changing or printing parts. To run the cube and collect data, see the [main README](../README.md).

Current design: **v6**, edited in place. Paths below are from the top of the repo.

## Folders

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

## Skin pod load-cell fix (3 Dec 2026)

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

## P10 probe rack for the flanged beakers (4 Dec 2026)

The lab's 250 mL beakers are flanged (calipers: flange OD 75.6, body OD 68.2, flare 7 mm deep, spout 15.4 wide). The old rack's tabs sat at Ø70.8–75.2, so they hit the flange.
- **Tabs moved out** to grip the outside of the flange lip: inner faces Ø76.4 (0.4 mm clearance per side), 2.4 mm thick, 5 mm deep (inside the 7 mm flare).
- Bar lengthened from 80 to 85.2 mm to carry them. The probe holes, set-screw pads and M3 inserts are unchanged.
- Fit it with the bar at about 90° to the spout.
- **Fusion part (2026-12-07):** "SenseCube P10 Probe rack (flanged beaker)" in SDL1 / Yang. Parametric (26 user parameters, e.g. `flange_od`, `tab_clear`, probe diameters and spacings); this is the copy to edit. It is not yet inserted into the SenseCube v6 assembly.
- The beaker model in `design_v6.py` now has the measured flange. `releases/SenseCube_v6/` has the new P10 STL and STEP.

## Open hardware items

- **Foot trunk** (mux ch6 → TMP117) routes at about 263 mm. A 200 mm Qwiic is too short; use a ≥ 300 mm or the 500 mm one.
- **Type-K probe:** no panel jack was bought. The probe lead comes in through the old jack opening below the MCP9601. Send the lead diameter to turn that opening into a proper cable hole with strain relief.
- **P13 foot stand-in:** edits made in its Fusion file don't flow back into `design_v6.py` or the machined C01 foot.
- **Guessed sizes** (no vendor 3D model): the Atlas EZO circuits and carriers (stack set from the fit test: 15.5 mm pitch), the MCP9601 terminal block, and the mic mounting-hole spacing (photo-measured). Check with calipers before a print that depends on them.
- **Parts never bought** (removed from the model): Rev P wind sensor, ADS1115, 12 V boost, 1N4148, USB-C breakout 4090, MF-R250, Omega MPJ-K-F jack.

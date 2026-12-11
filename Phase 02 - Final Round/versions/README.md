# GuardianBot versions

The **latest version always lives in the top-level folders** of `Phase 02 - Final Round`
(`firmware/`, `hardware/`, `simulation/`, `docs/`). This folder keeps every earlier version, plus
one `spec.yaml` per version, so bodies, PCBs, budgets, speed, weight and parts can be compared.

| Version | Git tag | What changed | END reached (sim) | Budget |
|---|---|---|---|---|
| v1.0 TwoWheelRobot | `v1.0-twowheel` | first Webots robot | did not finish | - |
| v1.1 GuardianBot ToF | `v1.1-tof` | 130 mm round body, rear pocket, 10 ToF | did not finish (stopped in S3) | ≈ USD 330 |
| v2.0 GuardianBot | `v2.0` | HC-SR04 + Sharp, custom round PCB | 180.7 s | ≈ USD 230 |
| v3.0 Mega Guardian (draft) | `v3.0-mega-draft` | Mega-only firmware, assumed parts | not simulated | Rs 10,500-14,000 |
| v3.1 Mega + ESP32-S3 | `v3.1` | the team's real parts, 3 decks | 182.9 s | Rs 5,700 |
| v3.2 + ESP32-CAM | `v3.2-camera` | camera reads dead ends from a distance | 152.1 s | Rs 10,050 |
| v3.3 + Mega shield PCB | `v3.3-pcb` | all wiring on a local-made PCB | 152.1 s | Rs 13,750 |
| v4.0 ESP32-CAM brain + PCB deck | `v4.0` / `v4.0.1` | real inventory: 8 ToF, QTR-8RC, DRV8833 + 2S, PCB middle floor | 153.6 s | Rs 20,000 (vero: 15,500) |
| v4.1 ESP32-S3 + OV7670 brain | `v4.1` / `v4.1.1` | the team's own S3 + OV7670 instead of a bought ESP32-CAM; S3 flat on the top deck; Wi-Fi test-bench page; Fixes 1–3 | 153.6 s (firmware: 187.7 s) | Rs 15,900 (vero: 11,400) |
| v4.2 camera tilt servo | `v4.2` | SG90 lifts the camera 14°: one look reads the whole Section 3 board; no stops at line crossings (Fix 4); printed tilting camera mast | 97.7 s (firmware: 102.4 s) | Rs 16,000 (vero: 11,500) |
| v4.3 lift claw | - | geared two-jaw claw (SG90) + 15 mm rod lift (SG90), all acrylic; folded into the v4.4 card | not re-run | - |
| **v4.4 all-acrylic, 3S, final wiring** | - (branch `feature/v4.2`) | no 3-D printing (one 600 × 400 acrylic sheet), 3S pack + 7.4 V motor buck, electronics bench-tested, schematics + single-dot perfboard deck and S3 carrier soldering pictures (`versions/v4.4_acrylic_3s/archive/hardware/electronics_v4.4`) | not re-run | not totalled |

Times come from one neutral "judge" supervisor on the same arena for every version
(`judge/judge.py`).

**Path pictures:** the judge also writes `judge_path.csv` (position every 0.1 s). Put a version's copy in
`<version>/path/judge_path.csv` and run `python make_path_plots.py`; it draws `<version>/images/path.png`, which
the site shows on the card and in the comparison. The latest version uses the official-arena run in `test/results/runs`.
So far: v3.2, v4.0, v4.1 and v4.2. The other versions still need a re-run with the new judge.

**Wiring pictures:** a version can list pictures from anywhere in `Phase 02 - Final Round` under `gallery:` and files under `downloads:` in its spec.yaml; the card shows them (v4.4: the schematics and the soldering steps).

**Website:** the GitHub Pages site that `.github/workflows/versions-site.yml` rebuilds on every push
(or run `python build_site.py` and open `_site/index.html` through a local server, e.g. `python -m http.server`
inside `_site`). It has these pages (how to add a result: `UPDATE_SITE.md`):

- `index.html`: version cards (with the tests done on each version), charts and a side-by-side comparison.
- `progress.html`: **progress per section** (robot, Section 1, 2, 3): status, real runs, Webots results, open
  problems, the run files in `docs/runs/` and the matching hardware-log entries. Data: `progress/*.yaml`.
- `viewer.html`: **hardware in 3-D** for v2.0, v3.3, v4.0, v4.1 and v4.2 (v4.2 adds the tilting camera mast and bracket). You can turn and zoom the PCB with every part (and
  the Arduino Mega / ESP32 board where it sits), every 3-D printed part, and every laser-cut deck in 3-D or as its
  cut drawing. It also has the downloads: Gerbers, schematic, BOM, DXF, STL and the build guide.

The 3-D files come from `export_models.py`. Run it after a board or CAD file changes; it needs KiCad 7 and
`pip install trimesh mapbox_earcut shapely pillow ezdxf matplotlib`. It writes `<version>/models/` (`pcb.glb`,
the deck drawings and `manifest.json`). The PCB model is built from the board file itself: real copper,
solder-mask openings, silkscreen and holes on both sides, plus a simple body for every part made from its
footprint. three.js is included in `viewer_lib/` (MIT licence), so the page needs no CDN.

**Add a version:**

1. Create `vX.Y_name/spec.yaml` (copy the latest one) and `images/iso.jpg`.
   List the tests run on that version under `tests:` (name, result, status pass/partial/fail/info, optional
   repo-relative `link`). Leave it as `tests: []` if none were run; the site then shows "-".
2. If it has hardware, add it to `VERSIONS` in `export_models.py` and run that script.
3. Push.
Run `python build_site.py` to preview locally (`pip install pyyaml`).

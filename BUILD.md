# NightOwl build bundle

This branch is a complete source set for building a NightOwl. It contains:

- **Upstream NightOwl** at [`mjonuschat/NightOwl@a76cacb`](https://github.com/mjonuschat/NightOwl/tree/a76cacb3448e2e7fd152af4f0c35304b542952d5), unmodified: CAD, STLs, assembly manual, BOM, and license.
- **Pinned external parts and docs**: Dual Nightwatch, TurtleNeck, Fysetc ERB 2.0, AFC config, and Filamentalist docs. These are listed by exact commit in [`deps/manifest.json`](deps/manifest.json) and fetched by [`tools/fetch_deps.py`](tools/fetch_deps.py).
- **This index**: what to print, buy, and flash for each variant, and where each file comes from.

## Quick start

```sh
git clone -b build-bundle https://github.com/jpapiez/NightOwl.git
cd NightOwl
python tools/fetch_deps.py --variant standalone          # or: backpack | all
python tools/fetch_deps.py --variant standalone --bundle dist/NightOwl-standalone.zip
```

Add `--optional` to also fetch the printer-side sensor extruder options. The script fetches only the listed files from each dependency into `vendor/<id>/`, checks every expected file, and can write a single zip with `SHA256SUMS.txt`. `--verify` re-checks a previous fetch without network access. Requirements: Python 3.8+ and git 2.27+.

## Why a manifest instead of submodules

Submodules pin whole repositories. Two of the sources are large: `hartk1213/MISC` is about 0.8 GB and `ERCF_v2` about 3 GB, while the NightOwl needs a few megabytes from each. The manifest keeps the same guarantee as a submodule, an exact commit per source, but fetches only the needed paths with a shallow, sparse, blob-less checkout. Trade-offs:

- The external files are **not stored in this repo**, so a build still depends on those GitHub repos staying available. If you need an offline or archival copy, run `--bundle` and keep or attach the zip.
- To move a dependency forward, change its `commit` in the manifest, run the script, and re-check the parts list below. Upstream file renames will make verification fail loudly rather than silently.

## Variants

| | Standalone | Backpack |
|---|---|---|
| Use | Self-contained unit with two built-in 80mm Filamentalist rewinders | Mounted to the printer, fed from separate spool holders |
| Top panel | `STL/Panels/top_panel_filamentalist.stl` | `STL/Panels/top_panel_backpack.stl` |
| Extra prints | `STL/Accessories/[a]_foot_x4.stl`, `STL/Filamentalist/*` | `STL/Accessories/[a]_knob_x4.stl` |
| Extra hardware | 2x 80mm Filamentalist kit (or the Filamentalist BOM) | Your spool holders |

## Print list

Print settings are in the upstream [README](README.md#print-settings): 0.2 mm layers, 0.4 mm width, 40% infill, 4 walls, 5 top/bottom layers, no supports. `[a]` marks accent-colour parts, and `_xN` in a filename is the print quantity.

### NightOwl enclosure (this repo)

| Part | File | Qty |
|---|---|---|
| Base plate | `STL/Panels/bottom_panel.stl` | 1 |
| Blank corners | `STL/Corners/corner_blank_x3.stl` | 3 |
| Connector corner | `STL/Corners/corner_connectors.stl` | 1 |
| Connector insert, choose one | `STL/Corners/[a]_connector_insert_dual_microfit.stl` (recommended upstream), `..._single_microfit.stl`, or `..._xt30_microfit.stl` | 1 |
| Y-splitter mount | `STL/Accessories/y_splitter_mount.stl` | 1 |
| Sensed hub | `Mods/D2F Hub/STL/NightOwl_Sensed_Hub_D2F.stl` | 1 |
| MCU mount (ERB 2.0) | `STL/Electronics/mcu_mount_fysetc_erb2.stl` | 1 |
| Skirts: front, rear, left, right | `STL/Skirts/[a]_skirt_*.stl` plus matching `_modifier.stl`, **or** PrusaSlicer `STL/Skirts/Pre-Sliced/*.3mf` | 4 |
| Top panel | See [Variants](#variants) | 1 |
| Feet (standalone) or knobs (backpack) | See [Variants](#variants) | 4 |

The upstream print list doesn't mention the MCU mount. It's included here because the recommended ERB 2.0 needs one; confirm placement in the assembly manual. The BTT MMB mount (`STL/Electronics/mcu_mount_btt_mmb.stl`) is for the alternative board only.

### Filamentalist rewinders, standalone only (this repo)

Use `STL/Filamentalist/`, **not** the ERCF originals. These were re-exported to fit 74 mm-wide spools instead of 68 mm. Filename quantities produce **two** rewinders. `axle_depth_tool.stl` and `test_block.stl` are aids/tests, not structural parts. See the [folder README](STL/Filamentalist/README.md); the assembly steps are in the Filamentalist manual fetched as `vendor/filamentalist-docs/`.

### Dual Nightwatch extruder (`vendor/dual-nightwatch/`)

From `Voron Mods/Extruders/Dual_Nightwatch/STLs/Dual_Nightwatch/`, following NightOwl's upstream guidance:

- Use the **two-part guidler**: `[a]_guidler_a_x1.stl` and `[a]_guidler_b_x1.stl`.
- Use `mid_body_x1.stl`, the version **with collets**, not `mid_body_no_collet_x1.stl`.
- Also print `main_housing_x1.stl`, `motor_plate_a_x1.stl`, `motor_plate_b_x1.stl`, `[a]_latch_x1.stl`, `[a]_latch_mirror_x1.stl`, `[a]_shuttle_x1.stl`, and `[a]_shuttle_mirror_x1.stl`.

### TurtleNeck buffer (`vendor/turtleneck/STLs/`)

`frame.stl`, `lid.stl`, and `[a]_slide.stl`. `TN_horizontal mount.stl` is a mounting option; check it against your printer before printing.

## Hardware (BOM sources)

| What | Source |
|---|---|
| Enclosure, electronics, connectors, Filamentalist kit | [`BOM.md`](BOM.md) |
| Sensed hub: D2F switch, 5.5 mm ball, 2x M2x10 self-tapping | [`Mods/D2F Hub/README.md`](Mods/D2F%20Hub/README.md) |
| Dual Nightwatch: NEMA14 pancakes, BMG gear sets, fasteners, collets, sensors | `vendor/dual-nightwatch/Voron Mods/Extruders/Dual_Nightwatch/readme.md` |
| TurtleNeck: D2F switches, ECAS04 collets, fasteners | `vendor/turtleneck/README.md` |
| Filamentalist, if not buying the kit | `vendor/filamentalist-docs/.../Filamentalist_Classic_Rewinder/readme.md` and the manual |

These BOMs overlap; for example, D2F/KW10 switches and 5.5 mm balls appear in several. Sum them before ordering. Nothing here combines them into one order list.

## Electronics and firmware

1. **Board:** Fysetc ERB 2.0. Docs, pinout, schematic, and Klipper `menuconfig` screenshots for USB, CAN, and Katapult are in `vendor/fysetc-erb-v2/V2.0/`.
2. **Klipper + AFC:** install AFC on the printer host with its own installer (`install-afc.sh` in [AFC-Klipper-Add-On](https://github.com/AFCProject/AFC-Klipper-Add-On)) and select the NightOwl unit with the ERB 2.0 board. `vendor/afc-klipper-addon/` holds the pinned NightOwl templates, `config/mcu/ERB_2.0.cfg`, and `extras/AFC_NightOwl.py` **for reference only**. The installer, not a manual copy, is the supported path, and newer AFC versions may differ from the pin.
3. **Before powering on:** check every connector against the ERB pinout and the AFC pin config. A wrong pinout or reversed 24 V can damage the board.

## Printer-side choices (not part of the NightOwl)

Your toolhead needs a **toolhead sensor and an entry sensor**. Two options are pinned and fetched with `--optional`:

- `clockwork2-sensors`: Clockwork 2 with toolhead and entry sensors (`ERCF_v2/Recommended_Options/Toolhead_Modifications`).
- `wristwatch-g2-sensor`: WristWatch G2 dual filament sensor (`bythorsthunder/Voron_Mods`).

Which one fits depends on your printer and toolhead. Neither has been checked against a specific printer here.

## Not included

- Upstream `Mods/` other than the D2F hub, including NightOwl-XL, the D2HW hub, and the BTT MMB/Fly-MMU mounts. They are in this repo but not part of the standard build or the bundle zip.
- The upstream `1.0` release zip. It predates the pinned upstream commit.
- Spool holders for the backpack variant.

## What this does and doesn't verify

`fetch_deps.py` checks that every listed local file is present and non-empty, and that each fetched dependency is at its pinned commit with no missing or modified files. It does **not** check physical fit, print orientation, wiring, or that upstream guidance is still current. Treat the counts above as a checklist derived from filenames and upstream READMEs; the [assembly manual](Manual/NightOwl%20Assembly%20Manual.pdf) is authoritative where they disagree.

## Licenses and attribution

Each source keeps its own license, and fetched files retain their upstream `LICENSE` files:

| Source | License |
|---|---|
| NightOwl (mjonuschat), this repo | GPL-3.0, see [`LICENSE`](LICENSE) |
| Dual Nightwatch (hartk1213/MISC) | GPL-3.0 |
| TurtleNeck (ArmoredTurtle) | GPL-3.0 |
| AFC Klipper Add-On (AFCProject) | GPL-3.0 |
| Filamentalist / ERCF v2 (Carrot-collective, formerly Enraged-Rabbit-Community) | GPL-3.0 |
| WristWatch G2 (bythorsthunder) | GPL-3.0 |
| Fysetc ERB 2.0 (`V2.0/LICENSE`) | GPL-2.0 |

If you redistribute a `--bundle` zip, include the license files it contains and a link to each source at its pinned commit; the manifest has both.

# NightOwl build bundle

This bundle uses [NightOwl upstream main at `a76cacb`](https://github.com/mjonuschat/NightOwl/tree/a76cacb3448e2e7fd152af4f0c35304b542952d5) as its baseline. It covers the standard dual-spool **80 mm Filamentalist standalone** and **backpack** builds with the **Fysetc ERB 2.0**, **D2F sensed hub**, **TurtleNeck**, and **AFC for Klipper**. The printer-side hardware and wiring are not universal.

## Get the files

```sh
git clone https://github.com/jpapiez/NightOwl.git
```

No submodules, Git LFS, or Windows long-path settings are needed. GitHub's **Download ZIP** includes everything, including the vendored Dual Nightwatch and TurtleNeck files in [`components`](components) (see [Vendored components](#vendored-components)). If you cloned this fork when it used submodules, the old `components/hartk-misc` and `components/turtleneck` submodule checkouts are replaced by ordinary files (the Dual Nightwatch files now live in `components/Dual_Nightwatch`). Before pulling `main`, run `git submodule deinit --all --force`, then delete those two directories so Git can write the vendored copies in their place.

Start with the [NightOwl assembly manual](Manual/NightOwl%20Assembly%20Manual.pdf), upstream [printing guidance](README.md#printing), and [enclosure BOM](BOM.md). Editable enclosure CAD: [Fusion archive](CAD/NightOwl%201.0.f3z) or [zipped STEP](CAD/NightOwl%201.0.step.zip).

## Generate a print pack

After cloning with submodules, run one of these commands from the repository root with Python 3.10 or newer. The output directory must not already exist.

```text
python tools/print_pack.py standalone NightOwl-standalone-print
python tools/print_pack.py backpack NightOwl-backpack-print --skirts 3mf
```

Open `PRINT-LIST.md` in the output for quantities and links to the files, grouped by the manual's assembly sections. The pack includes the assembly manual and source licenses. By default, each skirt STL is paired with its modifier; select `--skirts 3mf` to get only the existing PrusaSlicer projects instead. Add `--turtleneck-horizontal-mount` only if that mount fits your printer. Standalone fit tools are listed separately from installed parts.

This exports models for the standard ERB 2.0 build with the D2F sensed hub, TurtleNeck, and dual Micro-Fit insert. It doesn't arrange new build plates, slice models, generate G-code, or select printer-specific parts.

## Print list

Paths are relative to the checkout. An `_xN` suffix is a quantity, not a lane number.

| Both variants | Files and quantities |
|---|---|
| Panels and corners | One [`bottom_panel.stl`](STL/Panels/bottom_panel.stl), three `corner_blank_x3.stl` and one `corner_connectors.stl` from [`STL/Corners`](STL/Corners). |
| Connector insert | One `[a]_connector_insert_dual_microfit.stl` from [`STL/Corners`](STL/Corners) for the recommended TurtleNeck build. Single Micro-Fit and XT30/Micro-Fit inserts are alternatives; choose only one to suit your wiring. |
| Skirts | One each front, rear, left and right from [`STL/Skirts`](STL/Skirts). Use the four [PrusaSlicer 3MF projects](STL/Skirts/Pre-Sliced), or pair each skirt STL with its matching inlay modifier in your slicer. Modifiers are not separately printed parts. |
| Mounts | One [`y_splitter_mount.stl`](STL/Accessories/y_splitter_mount.stl) and one [`mcu_mount_fysetc_erb2.stl`](STL/Electronics/mcu_mount_fysetc_erb2.stl). |
| AFC hub | One [`NightOwl_Sensed_Hub_D2F.stl`](Mods/D2F%20Hub/STL/NightOwl_Sensed_Hub_D2F.stl). Use this **instead of** the plain Y-splitter for the recommended sensed-hub build. |

| Choose one | Files and quantities |
|---|---|
| Standalone | One [`top_panel_filamentalist.stl`](STL/Panels/top_panel_filamentalist.stl), four `[a]_foot_x4.stl` from [`STL/Accessories`](STL/Accessories), and the [NightOwl-adjusted rewinders](STL/Filamentalist). Print two each of the center drive roller, idler axle, female idler roller, male idler roller, tensioner mount, left support, right support, left tensioner arm and right tensioner arm; print four each of the rim roller and CDR spacer. `axle_depth_tool.stl` and `test_block.stl` are assembly/fit tools, not installed parts. The 80 mm dimension is the **axle** length; NightOwl documents spool widths up to 74 mm. |
| Backpack | One [`top_panel_backpack.stl`](STL/Panels/top_panel_backpack.stl) and four `[a]_knob_x4.stl` from [`STL/Accessories`](STL/Accessories); omit the integrated rewinders. Supply separate spool rollers and a printer-specific mounting arrangement. |

### Dual Nightwatch and TurtleNeck

- **Hartk's Dual Nightwatch v19** ([pinned source and BOM][nightwatch]): in `components/Dual_Nightwatch/STLs/Dual_Nightwatch/`, print one each of `main_housing_x1.stl`, the collet `mid_body_x1.stl`, `motor_plate_a_x1.stl`, `motor_plate_b_x1.stl`, `[a]_guidler_a_x1.stl`, `[a]_guidler_b_x1.stl`, `[a]_latch_x1.stl`, `[a]_latch_mirror_x1.stl`, `[a]_shuttle_x1.stl` and `[a]_shuttle_mirror_x1.stl`. Skip `mid_body_no_collet_x1.stl`. CAD: `components/Dual_Nightwatch/CAD/Dual_Nightwatch v19.step`.
- **Plain Bowden Y-splitter alternative** (not vendored; from the [pinned upstream `STLs/Bowden_Y/`][bowden-y]): print one each of `[a]_mid_body_x1.stl` and `[a]_rear_cover_x1.stl`; do not print the V0 mounting parts for NightOwl. CAD: [`CAD/bowden_y_splitter_and_V0_motor_panel.step`][bowden-y-cad]. This alternative does not provide the D2F hub sensor; don't assume the default AFC hub configuration applies.
- **ArmoredTurtle TurtleNeck** ([pinned source and BOM][turtleneck]): `components/turtleneck/TN_Assembled.step` and `components/turtleneck/STLs/`. Print one each of `frame.stl`, `lid.stl` and `[a]_slide.stl`. `TN_horizontal mount.stl` is available if that mount fits your printer.

## Source the hardware

Use the enclosure BOM plus the separate [Dual Nightwatch][nightwatch], [D2F hub](Mods/D2F%20Hub/README.md), and [TurtleNeck][turtleneck] BOMs. Count one dual extruder assembly (two motors), one hub and one buffer. For the recommended AFC sensor layout, include the Dual Nightwatch's four pre/post switches and four balls even though its general-purpose BOM calls those optional. The hub and buffer have their own switch counts.

For standalone, source hardware for **two** Classic 80 mm rewinders using the two kits in the [NightOwl BOM](BOM.md#filamentalist-rewinder-80mm) or the [pinned Filamentalist Classic BOM][classic] (quantities there are per rewinder). Check that ECAS locking clips are included; if not, buy clips or print the [Classic ECAS clip][clip]. For CAD edits, start with the [Classic 80 mm STEP and parametric Fusion source, v3.0.5][classic-cad] and the [NightOwl export parameters](STL/Filamentalist/Parameters/ExportedParameters.csv). The Classic CAD is the unmodified source, not a substitute for the wider NightOwl print files.

Supply a suitable 24 V DC source, cabling, and a USB or CAN connection for your installation. Check connector and fan voltage against the actual board header and the manual before powering on; the manual's servo-port option calls for a 5 V four-wire PWM fan. Don't infer cable pin assignments from the shell or wire color.

## Firmware and printer integration

1. Use the [Fysetc ERB 2.0 board docs, CAD and schematic][erb] for your board revision and USB/CAN choice. Use AFC's ERB mapping alongside the manual, not a generic MMU example. **Manual erratum (p. 40, Pinout):** the AFC labels for the two lane switches are reversed. The pre-extruder switch (PRE) is AFC `prep`; the post-extruder switch (POST) is AFC `load`. With the pinned [NightOwl template][afc-unit] and [ERB 2.0 mapping][afc-erb], `prep` maps to GPIO4/GPIO6 and `load` to GPIO3/GPIO5 for lanes 1/2 respectively. Verify each switch reports the expected AFC state before enabling automatic loading.
2. Follow the [pinned AFC Klipper Add-On documentation][afc] for the NightOwl unit and ERB 2.0. Review the [NightOwl template][afc-unit], [NightOwl hardware template][afc-hw] and [ERB 2.0 MCU mapping][afc-erb] at that same revision. These are references, not a drop-in `printer.cfg`; verify board identity, switches, motor directions and lane assignments before feeding filament.
3. Use a toolhead with both entry and toolhead filament sensors. [Clockwork 2 with both sensors][cw2] and [WristWatch G2 Dual Filament Sensor][wwg2] are examples, not mandatory parts. Select mounts, routing, sensor wiring and Klipper settings for your printer.

Electronics/firmware and optional printer-side designs are linked to their source rather than mirrored. The [optional mods](Mods), including NightOwl-XL and alternate MCU mounts, are preserved but aren't part of this print list. The NightOwl [license](LICENSE) and original attributions are unchanged; vendored components keep their upstream license files and attribution. This bundle indexes source files; it does not certify CAD fit, wiring, or a physical build.

## Vendored components

Only the files this build needs are copied from upstream, byte-for-byte. TurtleNeck keeps its upstream relative paths; the Dual Nightwatch project directory is moved up to `components/Dual_Nightwatch`:

| Directory | Upstream | Copied paths |
|---|---|---|
| `components/Dual_Nightwatch` | [hartk1213/MISC][nightwatch] | `LICENSE` (from the repository root), and `readme.md`, `CAD/Dual_Nightwatch v19.step`, `STLs/Dual_Nightwatch/` from `Voron Mods/Extruders/Dual_Nightwatch/` |
| `components/turtleneck` | [ArmoredTurtle/TurtleNeck][turtleneck] | `LICENSE.md`, `README.md`, `TN_Assembled.step`, `STLs/` |

[`components/vendor.json`](components/vendor.json) records each source's repository, branch, pinned commit and paths. Don't edit the copied files by hand. [`tools/vendor_update.py`](tools/vendor_update.py) maintains them with Python 3.10+ and Git (no API token):

```sh
python tools/vendor_update.py check    # list upstream changes to the copied paths; exit 10 if any
python tools/vendor_update.py update   # copy changed sources from the branch head and advance their pins
python tools/vendor_update.py verify   # confirm the local copies exactly match their pins
python tools/vendor_update.py restore  # rewrite the local copies from their pins
```

The script fetches only commit and tree metadata, compares the pin with the branch head on just the listed paths, and downloads the blobs it needs. Upstream commits that don't touch those paths don't move the pin. Add a source by adding a manifest entry with its own `components/<id>` directory and running `restore`. To store an upstream path somewhere else under that directory, write the entry as `{"upstream": "Voron Mods/Extruders/Dual_Nightwatch/readme.md", "local": "readme.md"}` instead of a plain string.

The [**Vendored files update**](.github/workflows/vendor-update.yml) workflow runs this every Monday and on demand. When upstream changed a copied file, it commits the refresh to the `vendor/auto-update` branch and opens or updates a pull request listing the changes. That pull request means upstream changed, not that the parts still fit NightOwl or that this guide still matches: review the compare link, check fit and the print list, then merge. The workflow force-pushes `vendor/auto-update`, so don't commit your own work there.

On a fork, enable workflows on the repository's **Actions** tab. GitHub also disables scheduled workflows after 60 days without repository activity; re-enable them there, or run the workflow manually. To let it open pull requests, enable **Settings > Actions > General > Allow GitHub Actions to create and approve pull requests**. Pull requests opened by the workflow don't trigger other workflows, so the [verify workflow](.github/workflows/vendor-verify.yml) won't run on them automatically; the update job runs the same tests before opening the pull request.

[nightwatch]: https://github.com/hartk1213/MISC/tree/cabaa95b303cacd00176aab108f44c59a3ad4684/Voron%20Mods/Extruders/Dual_Nightwatch
[turtleneck]: https://github.com/ArmoredTurtle/TurtleNeck/tree/30a29547a1a57e764bedcb25d7e29c5a7ed6e048
[bowden-y]: https://github.com/hartk1213/MISC/tree/cabaa95b303cacd00176aab108f44c59a3ad4684/Voron%20Mods/Extruders/Dual_Nightwatch/STLs/Bowden_Y
[bowden-y-cad]: https://github.com/hartk1213/MISC/blob/cabaa95b303cacd00176aab108f44c59a3ad4684/Voron%20Mods/Extruders/Dual_Nightwatch/CAD/bowden_y_splitter_and_V0_motor_panel.step
[classic]: https://github.com/Carrot-collective/ERCF_v2/blob/aa1e1c9cbf3d5f4104a77bf17d468486419d4613/Recommended_Options/Filamentalist_Rewinder/Filamentalist_Classic_Rewinder/readme.md
[classic-cad]: https://github.com/Carrot-collective/ERCF_v2/tree/aa1e1c9cbf3d5f4104a77bf17d468486419d4613/Recommended_Options/Filamentalist_Rewinder/Filamentalist_Classic_Rewinder/CAD
[clip]: https://github.com/Carrot-collective/ERCF_v2/blob/aa1e1c9cbf3d5f4104a77bf17d468486419d4613/Recommended_Options/Filamentalist_Rewinder/Filamentalist_Classic_Rewinder/Stls/%5Ba%5D_ECAS_Clip.stl
[erb]: https://github.com/FYSETC/FYSETC-ERB/tree/b878bf741eacb0285a8144d542b47f2c99d8439d/V2.0
[afc]: https://github.com/AFCProject/AFC-Klipper-Add-On/tree/790e74d4567e351c1716b7f1f723348e22287546
[afc-unit]: https://github.com/AFCProject/AFC-Klipper-Add-On/blob/790e74d4567e351c1716b7f1f723348e22287546/templates/AFC_NightOwl_1.cfg
[afc-hw]: https://github.com/AFCProject/AFC-Klipper-Add-On/blob/790e74d4567e351c1716b7f1f723348e22287546/templates/AFC_Hardware-NightOwl.cfg
[afc-erb]: https://github.com/AFCProject/AFC-Klipper-Add-On/blob/790e74d4567e351c1716b7f1f723348e22287546/config/mcu/ERB_2.0.cfg
[cw2]: https://github.com/Carrot-collective/ERCF_v2/tree/aa1e1c9cbf3d5f4104a77bf17d468486419d4613/Recommended_Options/Toolhead_Modifications/Stls/1_Toolhead_And_Entry_Sensors
[wwg2]: https://github.com/bythorsthunder/Voron_Mods/tree/7be44f0a8e23e4b8d938e2354b8bfd3ad595644b/Wristwatch_G2_Dual_Filament_Sensor

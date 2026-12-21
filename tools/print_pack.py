"""Export an assembly-ordered NightOwl print pack without slicing any models."""

import argparse
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote


ROOT = Path(__file__).resolve().parents[1]
NIGHTWATCH = "components/Dual_Nightwatch"
TURTLENECK = "components/turtleneck"
MANUAL = "Manual/NightOwl Assembly Manual.pdf"
BUILD_GUIDE = "https://github.com/jpapiez/NightOwl/blob/main/BUILD.md"

SECTIONS = (
    ("01-assembly-preparation", "Assembly Preparation (pp. 11-17)"),
    ("02-enclosure", "Enclosure (pp. 18-22)"),
    ("03-dual-nightwatch-and-mcu", "Dual Nightwatch & MCU (pp. 23-29)"),
    ("04-skirts", "Skirts (pp. 30-34)"),
    ("05-top-panel", "Top Panel (pp. 35-38)"),
    ("06-wiring", "Wiring (p. 39 onward)"),
)
VARIANTS = {
    "standalone": ("top_panel_filamentalist.stl", "[a]_foot_x4.stl"),
    "backpack": ("top_panel_backpack.stl", "[a]_knob_x4.stl"),
}
SKIRTS = {
    "stl": (
        ("STL/Skirts/[a]_skirt_{side}.stl", "Part"),
        ("STL/Skirts/[a]_skirt_{side}_modifier.stl", "Slicer modifier"),
    ),
    "3mf": (("STL/Skirts/Pre-Sliced/[a]_{side}.3mf", "Slicer project"),),
}
REFERENCES = {
    MANUAL: "NightOwl Assembly Manual.pdf",
    "LICENSE": "licenses/NightOwl.txt",
    "components/Dual_Nightwatch/LICENSE": "licenses/Hartk-MISC.txt",
    f"{TURTLENECK}/LICENSE.md": "licenses/TurtleNeck.md",
}


@dataclass(frozen=True)
class PrintFile:
    source: str
    group: str
    role: str = "Part"

    @property
    def destination(self) -> Path:
        return Path(self.group) / Path(self.source).name

    @property
    def quantity(self) -> int:
        if self.role == "Slicer modifier":
            return 0
        match = re.search(r"_x(\d+)$", self.destination.stem)
        return int(match[1]) if match else 1


def print_files(variant: str, skirt_format: str, horizontal_mount: bool) -> list[PrintFile]:
    preparation, enclosure, internals, skirts, top, wiring = (folder for folder, _ in SECTIONS)
    top_panel, feet = VARIANTS[variant]
    turtle_files = ["frame.stl", "lid.stl", "[a]_slide.stl"]
    if horizontal_mount:
        turtle_files.append("TN_horizontal mount.stl")

    files = [
        *(PrintFile(f"{TURTLENECK}/STLs/{name}", f"{preparation}/turtleneck") for name in turtle_files),
        PrintFile("STL/Panels/bottom_panel.stl", f"{enclosure}/frame"),
        PrintFile("STL/Corners/corner_blank_x3.stl", f"{enclosure}/frame"),
        PrintFile("STL/Corners/corner_connectors.stl", f"{enclosure}/frame"),
        PrintFile(f"STL/Accessories/{feet}", f"{enclosure}/frame"),
        PrintFile("STL/Electronics/mcu_mount_fysetc_erb2.stl", f"{internals}/erb-2.0-mount"),
    ]
    for name in (
        "main_housing_x1.stl", "mid_body_x1.stl", "motor_plate_a_x1.stl", "motor_plate_b_x1.stl",
        "[a]_guidler_a_x1.stl", "[a]_guidler_b_x1.stl", "[a]_latch_x1.stl",
        "[a]_latch_mirror_x1.stl", "[a]_shuttle_x1.stl", "[a]_shuttle_mirror_x1.stl",
    ):
        files.append(PrintFile(f"{NIGHTWATCH}/STLs/Dual_Nightwatch/{name}", f"{internals}/dual-nightwatch"))
    files.extend((
        PrintFile("Mods/D2F Hub/STL/NightOwl_Sensed_Hub_D2F.stl", f"{internals}/filament-hub"),
        PrintFile("STL/Accessories/y_splitter_mount.stl", f"{internals}/filament-hub"),
    ))
    for side in ("front", "rear", "left", "right"):
        for pattern, role in SKIRTS[skirt_format]:
            files.append(PrintFile(pattern.format(side=side), f"{skirts}/{side}", role))
    files.append(PrintFile(f"STL/Panels/{top_panel}", f"{top}/panel"))

    if variant == "standalone":
        for name in (
            "[a]_center_drive_roller_x2.stl", "[a]_idler_roller_axle_x2.stl", "[a]_idler_roller_female_x2.stl",
            "[a]_idler_roller_male_x2.stl", "[a]_rim_roller_x4.stl", "[a]_tensioner_mount_x2.stl",
            "cdr_spacer_x4.stl", "left_support_x2.stl", "right_support_x2.stl", "tensioner_arm_left_x2.stl",
            "tensioner_arm_right_x2.stl",
        ):
            files.append(PrintFile(f"STL/Filamentalist/{name}", f"{top}/filamentalist-80mm"))
        for name in ("axle_depth_tool.stl", "test_block.stl"):
            files.append(PrintFile(f"STL/Filamentalist/{name}", f"{preparation}/filamentalist-fit-tools", "Fit tool"))

    files.append(PrintFile("STL/Corners/[a]_connector_insert_dual_microfit.stl", f"{wiring}/connector-insert"))
    return files


def checklist(variant: str, files: list[PrintFile]) -> str:
    installed = sum(file.quantity for file in files if file.role != "Fit tool")
    tools = sum(file.quantity for file in files if file.role == "Fit tool")
    lines = [
        f"# NightOwl print checklist: {variant}",
        "",
        f"**{installed} installed pieces; {tools} fit tools.**",
        "",
        f"Follow the [assembly manual]({quote(REFERENCES[MANUAL])}) in the order below and use the "
        f"[build guide]({BUILD_GUIDE}) for hardware, source attribution, and print settings.",
        "Prepare the Dual Nightwatch, filament hub and (standalone only) rewinders before installing them.",
        "The pack does not slice models or select printer settings. `[a]` marks accent parts; "
        "print the listed quantity, not merely one copy of each file.",
        "For skirt STLs, load each modifier with its matching skirt; do not print the modifier separately. "
        "For 3MF projects, check the slicer profile before slicing.",
        "",
        "**Manual p. 40 erratum:** The pre-extruder lane switch is AFC `prep`; "
        "the post-extruder switch is AFC `load`. Verify switch states before enabling automatic loading.",
    ]
    for folder, title in SECTIONS:
        lines.extend(("", f"## {title}", ""))
        groups: dict[str, list[PrintFile]] = {}
        for file in files:
            if file.destination.parts[0] == folder:
                groups.setdefault(file.destination.parts[1], []).append(file)
        for group, items in groups.items():
            lines.extend((f"### {group}", ""))
            for file in items:
                link = f"[`{file.destination.name}`]({quote(file.destination.as_posix())})"
                if file.role == "Slicer modifier":
                    lines.append(f"- {link} (slicer modifier; no separate print)")
                else:
                    lines.append(f"- [ ] {file.quantity} x {link} ({file.role.lower()})")
            lines.append("")
    lines.extend((
        "## Model sources",
        "",
        "- NightOwl enclosure and variants: [mjonuschat/NightOwl](https://github.com/mjonuschat/NightOwl).",
        "- Dual Nightwatch: [hartk1213/MISC](https://github.com/hartk1213/MISC).",
        "- Toolhead buffer: [ArmoredTurtle/TurtleNeck](https://github.com/ArmoredTurtle/TurtleNeck).",
        "- License files are included in `licenses/`.",
    ))
    return "\n".join(lines) + "\n"


def create_pack(root: Path, output: Path, variant: str, skirt_format: str, horizontal_mount: bool) -> None:
    files = print_files(variant, skirt_format, horizontal_mount)
    copies = [(file.source, file.destination) for file in files]
    copies.extend((source, Path(destination)) for source, destination in REFERENCES.items())
    missing = [source for source, _ in copies if not (root / source).is_file() or not (root / source).stat().st_size]
    if missing:
        raise FileNotFoundError(
            "Missing or empty bundle files:\n  " + "\n  ".join(missing)
            + "\nUse a complete clone of this repository; run `python tools/vendor_update.py restore` to repair vendored components."
        )

    output.mkdir()
    try:
        for source, destination in copies:
            target = output / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / source, target)
        (output / "PRINT-LIST.md").write_text(checklist(variant, files), encoding="utf-8")
    except OSError as error:
        raise OSError(f"{error}\nThe newly created output directory may be incomplete: {output}") from error


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=VARIANTS)
    parser.add_argument("output", type=Path, help="new directory for the print pack (parent must exist)")
    parser.add_argument("--skirts", choices=SKIRTS, default="stl", help="skirt input format (default: stl)")
    parser.add_argument("--turtleneck-horizontal-mount", action="store_true", help="include the optional mount")
    args = parser.parse_args()
    try:
        create_pack(ROOT, args.output, args.variant, args.skirts, args.turtleneck_horizontal_mount)
    except OSError as error:
        parser.exit(1, f"Could not export print pack: {error}\n")
    print(f"Print pack created: {args.output / 'PRINT-LIST.md'}")


if __name__ == "__main__":
    main()

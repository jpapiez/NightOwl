import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

from tools.print_pack import ROOT, create_pack


class PrintPackTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.output = self.scratch / "NightOwl print pack"

    def run_cli(self, variant, *options):
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "tools" / "print_pack.py"),
             variant, str(self.output), *options],
            cwd=self.scratch,
            capture_output=True,
            text=True,
        )

    def test_standalone_groups_models_and_tools_without_printing_modifiers(self):
        result = self.run_cli("standalone")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (self.output / "PRINT-LIST.md").read_text(encoding="utf-8")
        self.assertIn("57 installed pieces; 2 fit tools", text)
        self.assertIn("3 x [`corner_blank_x3.stl`]", text)
        self.assertIn("4 x [`[a]_rim_roller_x4.stl`]", text)
        self.assertEqual(re.findall(r"^## (.+)$", text, re.MULTILINE)[:6], [
            "Assembly Preparation (pp. 11-17)",
            "Enclosure (pp. 18-22)",
            "Dual Nightwatch & MCU (pp. 23-29)",
            "Skirts (pp. 30-34)",
            "Top Panel (pp. 35-38)",
            "Wiring (p. 39 onward)",
        ])
        for link in re.findall(r"\]\(([^)]+)\)", text):
            if not link.startswith("https://"):
                self.assertTrue((self.output / unquote(link)).is_file(), link)
        self.assertTrue((self.output / "03-dual-nightwatch-and-mcu/filament-hub/NightOwl_Sensed_Hub_D2F.stl").is_file())
        self.assertTrue((self.output / "05-top-panel/panel/top_panel_filamentalist.stl").is_file())
        self.assertFalse(list(self.output.rglob("*no_collet*")))
        self.assertFalse(list(self.output.rglob("*.3mf")))
        self.assertEqual(len(list(self.output.rglob("*_modifier.stl"))), 4)
        self.assertEqual(len(list(self.output.glob("licenses/*"))), 3)
        self.assertNotRegex(text, r"- \[ \].*_modifier\.stl")

    def test_backpack_can_export_slicer_projects_and_optional_buffer_mount(self):
        result = self.run_cli("backpack", "--skirts", "3mf", "--turtleneck-horizontal-mount")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (self.output / "PRINT-LIST.md").read_text(encoding="utf-8")
        self.assertIn("32 installed pieces; 0 fit tools", text)
        self.assertTrue((self.output / "02-enclosure/frame/[a]_knob_x4.stl").is_file())
        self.assertTrue((self.output / "05-top-panel/panel/top_panel_backpack.stl").is_file())
        self.assertTrue((self.output / "01-assembly-preparation/turtleneck/TN_horizontal mount.stl").is_file())
        self.assertFalse(list(self.output.rglob("*filamentalist*")))
        self.assertFalse(list((self.output / "04-skirts").rglob("*.stl")))
        projects = {file.name for file in (self.output / "04-skirts").rglob("*.3mf")}
        self.assertEqual(projects, {"[a]_front.3mf", "[a]_rear.3mf", "[a]_left.3mf", "[a]_right.3mf"})

    def test_incomplete_checkout_fails_before_creating_output(self):
        checkout = self.scratch / "checkout"
        checkout.mkdir()
        with self.assertRaisesRegex(FileNotFoundError, "complete recursive clone") as error:
            create_pack(checkout, self.output, "standalone", "stl", False)
        self.assertIn("components/turtleneck/STLs/frame.stl", str(error.exception))
        self.assertFalse(self.output.exists())

    def test_existing_output_directory_is_not_touched(self):
        self.output.mkdir()
        existing = self.output / "PRINT-LIST.md"
        existing.write_text("keep this", encoding="utf-8")
        result = self.run_cli("backpack")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Could not export print pack", result.stderr)
        self.assertEqual(existing.read_text(encoding="utf-8"), "keep this")
        self.assertEqual(list(self.output.iterdir()), [existing])


if __name__ == "__main__":
    unittest.main()

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import vendor_update  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


class VendorUpdateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.upstream = self.tmp / "upstream"
        self.upstream.mkdir()
        git(self.upstream, "init", "-q", "-b", "main")
        for key, value in [("user.name", "t"), ("user.email", "t@example.com"), ("core.autocrlf", "false"),
                           ("uploadpack.allowFilter", "true"), ("uploadpack.allowAnySHA1InWant", "true")]:
            git(self.upstream, "config", key, value)
        self.root = self.tmp / "fork"
        (self.root / "components").mkdir(parents=True)
        self.manifest = self.root / "components" / "vendor.json"
        self.pin = self.commit({
            "LICENSE": b"license\r\n",
            "parts/[a]_latch.stl": b"latch v1",
            "parts/frame.stl": b"frame v1",
            "other/unrelated.txt": b"x",
        })
        self.manifest.write_text(json.dumps({"sources": [{
            "id": "up", "url": self.upstream.as_uri(), "branch": "main", "commit": self.pin,
            "dest": "components/up", "paths": ["LICENSE", "parts"],
        }]}))
        self.assertEqual(self.run_cmd("restore")[0], 0)

    def commit(self, files, delete=()):
        for name, data in files.items():
            path = self.upstream / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        for name in delete:
            (self.upstream / name).unlink()
        git(self.upstream, "add", "-A")
        git(self.upstream, "commit", "-q", "-m", "change")
        return git(self.upstream, "rev-parse", "HEAD")

    def run_cmd(self, command):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = vendor_update.main([command, "--manifest", str(self.manifest), "--root", str(self.root)])
        return code, out.getvalue()

    def pinned(self):
        return json.loads(self.manifest.read_text())["sources"][0]["commit"]

    def test_restore_copies_only_listed_paths_byte_for_byte(self):
        dest = self.root / "components" / "up"
        self.assertEqual((dest / "LICENSE").read_bytes(), b"license\r\n")
        self.assertEqual((dest / "parts" / "[a]_latch.stl").read_bytes(), b"latch v1")
        self.assertFalse((dest / "other").exists())

    def test_unrelated_upstream_commit_is_not_an_update(self):
        self.commit({"other/unrelated.txt": b"y"})
        code, out = self.run_cmd("check")
        self.assertEqual(code, 0)
        self.assertIn("no vendored file changed", out)
        self.assertEqual(self.run_cmd("update")[0], 0)
        self.assertEqual(self.pinned(), self.pin)

    def test_check_reports_and_update_applies_path_changes(self):
        head = self.commit({"parts/[a]_latch.stl": b"latch v2", "parts/new.stl": b"new"},
                           delete=["parts/frame.stl"])
        code, out = self.run_cmd("check")
        self.assertEqual(code, vendor_update.UPDATES_AVAILABLE)
        self.assertIn("modified `parts/[a]_latch.stl`", out)
        self.assertIn("added `parts/new.stl`", out)
        self.assertIn("deleted `parts/frame.stl`", out)
        self.assertEqual(self.pinned(), self.pin)

        self.assertEqual(self.run_cmd("update")[0], 0)
        dest = self.root / "components" / "up" / "parts"
        self.assertEqual((dest / "[a]_latch.stl").read_bytes(), b"latch v2")
        self.assertTrue((dest / "new.stl").is_file())
        self.assertFalse((dest / "frame.stl").exists())
        self.assertEqual(self.pinned(), head)
        self.assertEqual(self.run_cmd("verify")[0], 0)

    def test_local_edits_fail_verify_and_block_update(self):
        (self.root / "components" / "up" / "parts" / "frame.stl").write_bytes(b"edited")
        (self.root / "components" / "up" / "extra.txt").write_bytes(b"extra")
        code, out = self.run_cmd("verify")
        self.assertEqual(code, 1)
        self.assertIn("modified `parts/frame.stl`", out)
        self.assertIn("unexpected `extra.txt`", out)
        self.commit({"parts/frame.stl": b"frame v2"})
        code, out = self.run_cmd("update")
        self.assertEqual(code, 1)
        self.assertIn("run restore first", out)
        self.assertEqual(self.pinned(), self.pin)

    def test_removed_upstream_path_is_an_error(self):
        self.commit({}, delete=["LICENSE"])
        code, out = self.run_cmd("update")
        self.assertEqual(code, 1)
        self.assertIn("'LICENSE' does not exist", out)
        self.assertEqual(self.pinned(), self.pin)

    def test_manifest_rejects_unsafe_destinations_and_paths(self):
        base = {"url": "u", "branch": "main", "commit": "c", "paths": ["a"]}
        bad = [{"id": "a", "dest": d} for d in ("../x", ".", ".git", "components", "C:/x", "components/b")]
        bad += [{"id": i, "dest": f"components/{i}"} for i in (".", "..", "vendor.json", "_a")]
        bad += [{"id": "a", "dest": "components/a", "paths": [p]} for p in ("..", "a/../..", "a\\..", "C:x", "")]
        bad += [{"id": "a", "dest": "components/a", "paths": p} for p in (
            [{"upstream": "x", "local": "../y"}], [{"upstream": "x"}], [{"upstream": "x", "local": "y"}, "Y/z"],
            ["a", {"upstream": "a/b", "local": "c"}], [])]
        for entry in bad:
            self.manifest.write_text(json.dumps({"sources": [{**base, **entry}]}))
            with self.assertRaises(vendor_update.VendorError, msg=entry):
                vendor_update.load_manifest(self.manifest)
        same_dir = [{**base, "id": "Ab", "dest": "components/Ab"}, {**base, "id": "aB", "dest": "components/aB"}]
        self.manifest.write_text(json.dumps({"sources": same_dir}))
        with self.assertRaises(vendor_update.VendorError):
            vendor_update.load_manifest(self.manifest)

    def test_mapped_paths_are_stored_under_their_local_names(self):
        data = json.loads(self.manifest.read_text())
        data["sources"][0]["paths"] = ["LICENSE", {"upstream": "parts", "local": "STLs/parts"}]
        self.manifest.write_text(json.dumps(data))
        self.assertEqual(self.run_cmd("verify")[0], 1)
        self.assertEqual(self.run_cmd("restore")[0], 0)
        dest = self.root / "components" / "up"
        self.assertEqual((dest / "STLs" / "parts" / "[a]_latch.stl").read_bytes(), b"latch v1")
        self.assertFalse((dest / "parts").exists())
        head = self.commit({"parts/[a]_latch.stl": b"latch v2"})
        code, out = self.run_cmd("check")
        self.assertEqual(code, vendor_update.UPDATES_AVAILABLE)
        self.assertIn("modified `parts/[a]_latch.stl`", out)
        self.assertEqual(self.run_cmd("update")[0], 0)
        self.assertEqual((dest / "STLs" / "parts" / "[a]_latch.stl").read_bytes(), b"latch v2")
        self.assertEqual(self.pinned(), head)
        self.assertEqual(self.run_cmd("verify")[0], 0)

    def test_upstream_name_that_could_escape_is_rejected(self):
        blob = subprocess.run(["git", "-C", str(self.upstream), "hash-object", "-w", "--stdin"], input=b"x",
                              check=True, capture_output=True).stdout.decode().strip()

        def mktree(entries):
            return subprocess.run(["git", "-C", str(self.upstream), "mktree", "-z"], input=entries,
                                  check=True, capture_output=True).stdout.decode().strip()

        parts = git(self.upstream, "rev-parse", "HEAD:parts")
        listing = subprocess.run(["git", "-C", str(self.upstream), "ls-tree", "-z", parts],
                                 check=True, capture_output=True).stdout
        parts = mktree(listing + f"100644 blob {blob}\t..\\..\\..\\PWNED\0".encode())
        root = subprocess.run(["git", "-C", str(self.upstream), "ls-tree", "-z", "HEAD"],
                              check=True, capture_output=True).stdout.split(b"\0")
        root = b"".join((f"040000 tree {parts}\tparts".encode() if r.endswith(b"\tparts") else r) + b"\0"
                        for r in root if r)
        commit = git(self.upstream, "commit-tree", mktree(root), "-p", "HEAD", "-m", "evil")
        git(self.upstream, "update-ref", "refs/heads/main", commit)
        code, out = self.run_cmd("update")
        self.assertEqual(code, 1)
        self.assertIn("unsafe upstream path", out)
        self.assertEqual(self.pinned(), self.pin)


if __name__ == "__main__":
    unittest.main()

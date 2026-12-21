#!/usr/bin/env python3
"""Keep vendored third-party files in sync with their upstream Git repositories.

Sources are listed in components/vendor.json. Each entry names an upstream
repository, the branch to follow, the pinned commit the local copy came from,
the local destination directory, and the upstream paths (files or directories)
to copy. Files are copied byte-for-byte. A path given as a string keeps its
upstream relative path; {"upstream": "a/b", "local": "b"} stores the file or
directory a/b as b under the destination instead.

Commands:
  verify   Check that each local copy matches its pinned commit exactly.
  restore  Rewrite each local copy from its pinned commit.
  check    Report upstream changes to the vendored paths without editing files.
  update   Refresh changed sources to the branch head and advance their pins.

Exit codes: 0 = nothing to report, 10 = check found upstream changes,
1 = error, including a local copy that doesn't match its pin.
Needs only Python 3.10+ and git; no API token.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "components" / "vendor.json"
UPDATES_AVAILABLE = 10
REQUIRED_KEYS = {"id", "url", "branch", "commit", "dest", "paths"}
STATUS_NAMES = {"A": "added", "M": "modified", "D": "deleted", "T": "type changed"}


class VendorError(Exception):
    pass


@dataclass
class Source:
    id: str
    url: str
    branch: str
    commit: str
    dest: str
    paths: list
    raw: dict = field(repr=False)

    @property
    def upstream_paths(self) -> list:
        return [up for up, _ in self.paths]

    def localize(self, files: dict) -> dict:
        """Turn {upstream path: blob id} into {path under dest: blob id}."""
        result = {}
        for path, oid in files.items():
            up, local = next((up, local) for up, local in self.paths if covers([up], path))
            result[local + path[len(up):]] = oid
        return result


@dataclass
class Report:
    source: Source
    head: str = ""
    new_commit: str = ""
    changes: list = field(default_factory=list)
    drift: list = field(default_factory=list)


def safe_relative(value: str) -> bool:
    """True for a plain relative path that can't leave its base directory on POSIX or Windows."""
    if not isinstance(value, str) or any(c in value for c in "\\:\0"):
        return False
    parts = value.strip("/").split("/")
    return not value.startswith("/") and all(p not in ("", ".", "..") for p in parts)


def parse_paths(source_id: str, entries) -> list:
    """Return [(upstream, local)] pairs, rejecting unsafe or overlapping local paths."""
    pairs = []
    for entry in entries or []:
        if isinstance(entry, str):
            upstream, local = entry, entry
        elif isinstance(entry, dict):
            upstream, local = entry.get("upstream"), entry.get("local")
        else:
            upstream = local = None
        if not (safe_relative(upstream) and safe_relative(local)):
            raise VendorError(f"{source_id}: paths must be non-empty relative paths, got {entry!r}")
        pairs.append((upstream.strip("/"), local.strip("/")))
    if not pairs:
        raise VendorError(f"{source_id}: paths must not be empty")
    locals_ = [p[1].lower() for p in pairs]
    for i, a in enumerate(locals_):
        if any(a == b or b.startswith(a + "/") or a.startswith(b + "/") for b in locals_[i + 1:]):
            raise VendorError(f"{source_id}: local path {pairs[i][1]!r} overlaps another entry")
    ups = [p[0] for p in pairs]
    for i, a in enumerate(ups):
        if any(covers([a], b) or covers([b], a) for b in ups[i + 1:]):
            raise VendorError(f"{source_id}: upstream path {a!r} overlaps another entry")
    return pairs


def load_manifest(path: Path) -> tuple:
    data = json.loads(path.read_text(encoding="utf-8"))
    sources = []
    for entry in data.get("sources", []):
        missing = REQUIRED_KEYS - entry.keys()
        if missing:
            raise VendorError(f"source {entry.get('id', '?')} is missing {sorted(missing)}")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", str(entry["id"])):
            raise VendorError(f"{entry['id']!r}: id must be letters, digits, underscores and hyphens")
        # Each source owns exactly components/<id>; restore and update replace that whole directory.
        if entry["dest"] != f"components/{entry['id']}":
            raise VendorError(f"{entry['id']}: dest must be components/{entry['id']}")
        # Case-insensitive so two sources can't share a directory on Windows or macOS.
        if entry["id"].lower() in {s.id.lower() for s in sources}:
            raise VendorError(f"duplicate source id {entry['id']}")
        sources.append(Source(entry["id"], entry["url"], entry["branch"], entry["commit"], entry["dest"],
                              parse_paths(entry["id"], entry["paths"]), entry))
    return data, sources


def git(repo: Path, *args: str, input: bytes = None) -> bytes:
    # --literal-pathspecs: upstream names such as "[a]_latch.stl" contain glob characters.
    cmd = ["git", "-C", str(repo), "--literal-pathspecs", "-c", "core.autocrlf=false",
           "-c", "advice.detachedHead=false", *args]
    result = subprocess.run(cmd, input=input, capture_output=True)
    if result.returncode != 0:
        detail = result.stderr.decode(errors="replace").strip()
        raise VendorError(f"git {' '.join(args)} failed: {detail}")
    return result.stdout


def blob_id(data: bytes, object_format: str = "sha1") -> str:
    algo = hashlib.sha256 if object_format == "sha256" else hashlib.sha1
    return algo(b"blob %d\0" % len(data) + data).hexdigest()


def covers(paths, file: str) -> bool:
    return any(file == p or file.startswith(p + "/") for p in paths)


class Upstream:
    """A blob-less scratch repository holding only the commits we fetch."""

    def __init__(self, source: Source, workdir: Path):
        self.source = source
        self.repo = workdir / source.id
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "remote", "add", "origin", source.url)
        # Mark origin as a partial-clone promisor so checkout can download the blobs it needs.
        git(self.repo, "config", "extensions.partialClone", "origin")
        git(self.repo, "config", "remote.origin.promisor", "true")
        git(self.repo, "config", "remote.origin.partialclonefilter", "blob:none")
        self.object_format = git(self.repo, "rev-parse", "--show-object-format").decode().strip()

    def head(self) -> str:
        ref = f"refs/heads/{self.source.branch}"
        out = git(self.repo, "ls-remote", "origin", ref).decode().split()
        if not out:
            raise VendorError(f"{self.source.id}: branch {self.source.branch!r} not found upstream")
        return out[0]

    def fetch(self, *commits: str) -> None:
        git(self.repo, "fetch", "-q", "--no-tags", "--depth=1", "--filter=blob:none", "origin", *commits)

    def files(self, commit: str) -> dict:
        """Map each upstream file under the manifest paths to its blob id at commit."""
        out = git(self.repo, "ls-tree", "-r", "-z", "--full-tree", commit, "--", *self.source.upstream_paths)
        files = {}
        for record in filter(None, out.decode("utf-8").split("\0")):
            meta, path = record.split("\t", 1)
            mode, kind, oid = meta.split()
            if kind != "blob" or mode == "120000":
                raise VendorError(f"{self.source.id}: {path} at {commit[:12]} is not a regular file")
            # Tree entry names come from upstream; reject any that could escape the destination.
            if not safe_relative(path):
                raise VendorError(f"{self.source.id}: unsafe upstream path {path!r} at {commit[:12]}")
            files[path] = oid
        for p in self.source.upstream_paths:
            if not any(covers([p], f) for f in files):
                raise VendorError(f"{self.source.id}: path {p!r} does not exist at {commit[:12]}")
        return files

    def changes(self, old: str, new: str) -> list:
        out = git(self.repo, "diff", "--no-renames", "--name-status", "-z", old, new, "--",
                  *self.source.upstream_paths)
        parts = out.decode("utf-8").split("\0")
        return [(parts[i], parts[i + 1]) for i in range(0, len(parts) - 1, 2)]

    def materialize(self, commit: str, files: dict, staging: Path) -> None:
        # Fetch every needed blob up front in one request, then read exact bytes from the object store.
        oids = sorted(set(files.values()))
        for i in range(0, len(oids), 500):
            git(self.repo, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags",
                "--no-write-fetch-head", "--recurse-submodules=no", "--filter=blob:none", "origin", *oids[i:i + 500])
        blobs = self.read_blobs(oids)
        for path, oid in files.items():
            data = blobs[oid]
            if blob_id(data, self.object_format) != oid:
                raise VendorError(f"{self.source.id}: {path} doesn't match upstream blob {oid}")
            target = staging / path
            if not target.resolve().is_relative_to(staging.resolve()):
                raise VendorError(f"{self.source.id}: {path!r} resolves outside the staging directory")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

    def read_blobs(self, oids: list) -> dict:
        out = git(self.repo, "cat-file", "--batch", input="".join(o + "\n" for o in oids).encode())
        blobs, pos = {}, 0
        for oid in oids:
            end = out.index(b"\n", pos)
            header = out[pos:end].decode().split()
            if len(header) != 3 or header[0] != oid or header[1] != "blob":
                raise VendorError(f"{self.source.id}: couldn't read blob {oid}: {' '.join(header)}")
            size = int(header[2])
            blobs[oid] = out[end + 1:end + 1 + size]
            pos = end + 2 + size
        return blobs


def local_drift(dest: Path, expected: dict, object_format: str = "sha1") -> list:
    """Compare every file under dest with the expected {relative path: blob id}."""
    actual = {f.relative_to(dest).as_posix(): f for f in dest.rglob("*") if f.is_file()} if dest.is_dir() else {}
    problems = []
    for path, oid in sorted(expected.items()):
        if path not in actual:
            problems.append(f"missing `{path}`")
        elif blob_id(actual[path].read_bytes(), object_format) != oid:
            problems.append(f"modified `{path}`")
    problems.extend(f"unexpected `{p}`" for p in sorted(actual.keys() - expected.keys()))
    return problems


def process(command: str, source: Source, root: Path, tmp: Path) -> Report:
    report = Report(source)
    up = Upstream(source, tmp)
    if command in ("verify", "restore"):
        up.fetch(source.commit)
    else:
        report.head = up.head()
        up.fetch(*dict.fromkeys([source.commit, report.head]))
    pinned = source.localize(up.files(source.commit))
    if command == "restore":
        replace_tree(up, source.commit, pinned, root / source.dest, tmp)
    report.drift = local_drift(root / source.dest, pinned, up.object_format)
    if command in ("verify", "restore") or report.head == source.commit:
        return report
    report.changes = up.changes(source.commit, report.head)
    if command == "update" and report.changes:
        if report.drift:
            raise VendorError(f"{source.id}: local copy doesn't match its pin; run restore first")
        replace_tree(up, report.head, source.localize(up.files(report.head)), root / source.dest, tmp)
        source.raw["commit"] = report.new_commit = report.head
    return report


def replace_tree(up: Upstream, commit: str, files: dict, dest: Path, tmp: Path) -> None:
    staging = tmp / f"{up.source.id}-staging"
    up.materialize(commit, files, staging)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(staging, dest)


def render(command: str, reports: list) -> list:
    lines = []
    for r in reports:
        s = r.source
        lines.append(f"### {s.id}")
        lines.append(f"Upstream: {s.url} (branch `{s.branch}`), vendored in `{s.dest}`.")
        if r.drift:
            lines.append(f"Local copy doesn't match pinned commit `{s.commit}`:")
            lines.extend(f"- {p}" for p in r.drift)
        elif command in ("verify", "restore"):
            lines.append(f"Local copy matches pinned commit `{s.commit}`.")
        if command not in ("verify", "restore"):
            if not r.changes:
                if r.head == s.commit:
                    lines.append(f"Up to date: branch head is the pin `{s.commit[:12]}`.")
                else:
                    lines.append(f"Branch head `{r.head[:12]}` is newer than pin `{s.commit[:12]}`, "
                                 "but no vendored file changed. Pin left as is.")
            else:
                verb = "Updated" if r.new_commit else "Changes available"
                compare = compare_url(s.url, s.commit, r.head)
                lines.append(f"{verb}: `{s.commit[:12]}` -> `{r.head[:12]}` ([compare]({compare}))")
                lines.extend(f"- {STATUS_NAMES.get(st[:1], st)} `{p}`" for st, p in r.changes)
        lines.append("")
    return lines


def compare_url(url: str, old: str, new: str) -> str:
    base = url[:-4] if url.endswith(".git") else url
    return f"{base}/compare/{old}...{new}"


def run(command: str, manifest_path: Path, root: Path, only, summary) -> int:
    data, sources = load_manifest(manifest_path)
    unknown = set(only) - {s.id for s in sources}
    if unknown:
        raise VendorError(f"unknown source(s): {sorted(unknown)}")
    sources = [s for s in sources if not only or s.id in only]
    reports = []
    with tempfile.TemporaryDirectory(prefix="vendor-update-", ignore_cleanup_errors=True) as tmp:
        for source in sources:
            reports.append(process(command, source, root, Path(tmp)))
            if reports[-1].new_commit:
                # Save each pin as soon as its files change so a later failure can't leave them out of step.
                manifest_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    text = "\n".join(render(command, reports))
    print(text)
    if summary:
        summary.write_text(text + "\n", encoding="utf-8", newline="\n")
    if any(r.drift for r in reports):
        return 1
    if command == "check" and any(r.changes for r in reports):
        return UPDATES_AVAILABLE
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["verify", "restore", "check", "update"])
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (default: this checkout)")
    parser.add_argument("--source", action="append", default=[], help="limit to this source id (repeatable)")
    parser.add_argument("--summary", type=Path, help="also write the Markdown report to this file")
    args = parser.parse_args(argv)
    try:
        return run(args.command, args.manifest, args.root, args.source, args.summary)
    except VendorError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

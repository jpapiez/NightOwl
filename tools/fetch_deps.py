#!/usr/bin/env python3
"""Fetch, verify, and bundle everything needed to build a NightOwl.

Dependencies are pinned by commit in deps/manifest.json and fetched with a
shallow, blob-less, sparse git checkout, so only the listed files are
downloaded (several source repos are hundreds of MB to GBs in full).

Examples:
  python tools/fetch_deps.py                         # fetch deps for both variants
  python tools/fetch_deps.py --variant standalone --optional
  python tools/fetch_deps.py --verify --variant all --optional
  python tools/fetch_deps.py --bundle dist/NightOwl-standalone.zip --variant standalone

Requires Python 3.8+ and git 2.27+.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "deps" / "manifest.json"
VARIANTS = ("standalone", "backpack")


def load_manifest():
    with MANIFEST.open(encoding="utf-8") as fh:
        return json.load(fh)


def selected_variants(choice):
    return VARIANTS if choice == "all" else (choice,)


def selected_deps(manifest, variants, include_optional):
    return [
        d for d in manifest["dependencies"]
        if (include_optional or not d["optional"]) and set(d["variants"]) & set(variants)
    ]


def local_paths(manifest, variants):
    paths = list(manifest["local"]["common"])
    for v in variants:
        paths += manifest["local"][v]
    return paths


def git(args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True)


def git_out(args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def sparse_pattern(path):
    # Sparse-checkout patterns use gitignore syntax; escape glob characters such as "[a]".
    escaped = "".join("\\" + c if c in "[]*?!#\\" else c for c in path)
    return "/" + escaped


def fetch_dep(dep, dest):
    target = dest / dep["id"]
    url = f"https://github.com/{dep['repo']}.git"
    if not (target / ".git").exists():
        target.mkdir(parents=True, exist_ok=True)
        git(["init", "--quiet"], target)
        git(["remote", "add", "origin", url], target)
    else:
        git(["remote", "set-url", "origin", url], target)
    git(["config", "core.sparseCheckout", "true"], target)
    patterns = "\n".join(sparse_pattern(p) for p in dep["paths"]) + "\n"
    subprocess.run(["git", "sparse-checkout", "set", "--no-cone", "--stdin"],
                   cwd=target, input=patterns, text=True, check=True)
    git(["fetch", "--quiet", "--depth", "1", "--filter=blob:none", "origin", dep["commit"]], target)
    git(["-c", "advice.detachedHead=false", "checkout", "--quiet", "--force", "--detach", dep["commit"]], target)


def check_path(base, rel):
    p = base / rel.rstrip("/")
    if rel.endswith("/"):
        return p.is_dir() and any(f.is_file() for f in p.rglob("*"))
    return p.is_file() and p.stat().st_size > 0


def verify(manifest, variants, deps, dest):
    problems = []
    for rel in local_paths(manifest, variants):
        if not check_path(ROOT, rel):
            problems.append(f"missing local file: {rel}")
    for dep in deps:
        target = dest / dep["id"]
        if not (target / ".git").exists():
            problems.append(f"{dep['id']}: not fetched (run without --verify first)")
            continue
        head = git_out(["rev-parse", "HEAD"], target)
        if head != dep["commit"]:
            problems.append(f"{dep['id']}: at {head}, manifest pins {dep['commit']}")
        for rel in dep["paths"]:
            if not check_path(target, rel):
                problems.append(f"{dep['id']}: missing {rel}")
        # Catches deleted or edited files inside fetched directories, which the path check can't see.
        changed = git_out(["status", "--porcelain", "--untracked-files=no"], target)
        if changed:
            problems.append(f"{dep['id']}: files differ from the pinned commit:\n    " + changed.replace("\n", "\n    "))
    return problems


def iter_files(base, rel):
    p = base / rel.rstrip("/")
    if rel.endswith("/"):
        yield from sorted(f for f in p.rglob("*") if f.is_file() and ".git" not in f.relative_to(base).parts)
    else:
        yield p


def bundle(manifest, variants, deps, dest, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    sums = []
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        def add(src, arc):
            zf.write(src, arc)
            sums.append(f"{hashlib.sha256(src.read_bytes()).hexdigest()}  {arc}")

        for rel in local_paths(manifest, variants) + ["deps/manifest.json"]:
            add(ROOT / rel, f"NightOwl/{rel}")
        for dep in deps:
            base = dest / dep["id"]
            for rel in dep["paths"]:
                for f in iter_files(base, rel):
                    add(f, f"deps/{dep['id']}/{f.relative_to(base).as_posix()}")
        zf.writestr("SHA256SUMS.txt", "\n".join(sums) + "\n")
    return len(sums)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variant", choices=(*VARIANTS, "all"), default="all")
    ap.add_argument("--optional", action="store_true", help="include optional printer-side sensor options")
    ap.add_argument("--dest", type=Path, default=ROOT / "vendor", help="where dependencies are checked out")
    ap.add_argument("--verify", action="store_true", help="only verify; do not fetch")
    ap.add_argument("--bundle", type=Path, metavar="ZIP", help="after fetching and verifying, write a zip")
    args = ap.parse_args()

    manifest = load_manifest()
    variants = selected_variants(args.variant)
    deps = selected_deps(manifest, variants, args.optional)
    dest = args.dest.resolve()

    if not args.verify:
        for dep in deps:
            print(f"fetching {dep['id']} ({dep['repo']} @ {dep['commit'][:12]})", flush=True)
            fetch_dep(dep, dest)

    problems = verify(manifest, variants, deps, dest)
    if problems:
        print("VERIFY FAILED:", *problems, sep="\n  ", file=sys.stderr)
        return 1
    print(f"verified: variants={','.join(variants)} deps={len(deps)} "
          f"local_files={len(local_paths(manifest, variants))}")

    if args.bundle:
        count = bundle(manifest, variants, deps, dest, args.bundle.resolve())
        print(f"wrote {args.bundle} ({count} files, checksums in SHA256SUMS.txt)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

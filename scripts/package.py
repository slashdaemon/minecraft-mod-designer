#!/usr/bin/env python3
"""Package the skill payload into dist/minecraft-mod-designer.skill (stdlib only).

usage: python -I scripts/package.py [ref]      (ref defaults to HEAD)

A .skill file is a zip holding one top-level `minecraft-mod-designer/` folder with SKILL.md, references/
and LICENSE, the format Claude's skill upload and the skill-creator packager use. Files come from git at
`ref` (never the working tree), with fixed timestamps and sorted order, so the same commit always gives the
same bytes. Prints the path and its sha256.
"""
import hashlib
import pathlib
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = "minecraft-mod-designer"
PAYLOAD = ["SKILL.md", "references", "LICENSE"]
EPOCH = (1980, 1, 1, 0, 0, 0)


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True).stdout


def main(argv):
    ref = argv[0] if argv else "HEAD"
    paths = sorted(git("ls-tree", "-r", "--name-only", ref, "--", *PAYLOAD).decode("utf-8").splitlines())
    if "SKILL.md" not in paths:
        sys.exit(f"package: no SKILL.md at {ref}")
    out = ROOT / "dist" / f"{NAME}.skill"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            info = zipfile.ZipInfo(f"{NAME}/{p}", EPOCH)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, git("show", f"{ref}:{p}"))
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"{out.relative_to(ROOT).as_posix()}  {len(paths)} files  {out.stat().st_size} B  sha256 {digest}")


if __name__ == "__main__":
    main(sys.argv[1:])

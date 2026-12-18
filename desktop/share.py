"""Produce compact or split offline installers from the frozen Windows build."""

import argparse
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from bluefish.paths import ASSETS, ICON, ROOT
from build import DIST, check_install, checksum, verify
from prepare import INNO

ANIM = Path("_internal/shenshen/anim")
SIZE = (384, 216)


def share_clip(source: Path, target: Path):
    # The chat avatar uses a fixed crop of the original 640 x 360 idle frame.
    if source.parent.name == "idle":
        shutil.copytree(source, target)
        return
    meta = json.loads((source / "meta.json").read_text(encoding="utf-8"))
    target.mkdir(parents=True)
    for i in range(1, meta["frames"] + 1):
        name = f"f_{i:04}.webp"
        with Image.open(source / name) as image:
            frame = image.convert("RGBA").resize(SIZE, Image.Resampling.LANCZOS)
            frame.save(target / name, quality=80, alpha_quality=70, method=4)
    meta["encoder"] = "libwebp lossy (384x216, quality 80, alpha 70)"
    (target / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stage_payload(source: Path, target: Path):
    def skip_anim(directory, names):
        return ["anim"] if Path(directory) == source / ANIM.parent else []

    shutil.copytree(source, target, ignore=skip_anim)
    clips = sorted(p.parent.relative_to(source) for p in (source / ANIM).glob("*/*/meta.json"))
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [pool.submit(share_clip, source / clip, target / clip) for clip in clips]
        for index, job in enumerate(jobs, 1):
            job.result()
            if index % 10 == 0 or index == len(jobs):
                print(f"Converted {index}/{len(jobs)} clips", flush=True)


def package(source: Path, output: Path, destination: Path, *, split: bool):
    name = output.name
    output.mkdir()
    script = (ROOT / "BigBlueFish.iss").read_text(encoding="utf-8")
    if split:
        script = "[Setup]\nDiskSpanning=yes\nDiskSliceSize=95000000\n" + script
    print(f"Building {name}", flush=True)
    subprocess.run([INNO / "ISCC.exe", "--quiet", f"--output-dir={output}",
                    f"--output-filename={name}", "-"], cwd=source, input=script.encode("utf-8"), check=True)
    check_install(output / f"{name}.exe")
    files = sorted(output.iterdir())
    destination.mkdir(parents=True, exist_ok=True)
    manifest = "".join(checksum(path) for path in files)
    for path in files:
        print(f"{path.name}: {path.stat().st_size:,} bytes", flush=True)
        path.replace(destination / path.name)
    (destination / f"{name}.sha256").write_text(manifest, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--split", action="store_true", help="Also split the compact installer into 95 MB parts")
    modes.add_argument("--full-split", action="store_true", help="Only split the full-quality build into 95 MB parts")
    args = parser.parse_args()
    with TemporaryDirectory(dir=ASSETS, prefix="share-") as temp:
        stage = Path(temp)
        if args.full_split:
            package(ROOT, stage / "BigBlueFish-Full-Parts", DIST / "full/parts", split=True)
            return
        for path in (ICON, ROOT / "README.md", ROOT / "NOTICE.md"):
            dest = stage / path.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
        target = stage / "dist/BigBlueFish"
        stage_payload(DIST / "BigBlueFish", target)
        verify(target / "BigBlueFish.exe")
        package(stage, stage / "BigBlueFish-Share", DIST / "share", split=False)
        if args.split:
            package(stage, stage / "BigBlueFish-Share-Parts", DIST / "share/parts", split=True)


if __name__ == "__main__":
    main()

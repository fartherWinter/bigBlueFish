"""Build and check the Windows application, installer and source archive."""

import argparse
import shutil
import subprocess
import sys
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from bluefish.paths import ASSETS, FISH, ICON, MODEL, ROOT
from prepare import COMMIT, INNO, UPSTREAM

DIST = ROOT / "dist"
INSTALLER = DIST / "BigBlueFish-Setup.exe"
SOURCE = DIST / "BigBlueFish-Source.zip"


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def freeze():
    args = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--windowed",
        "--log-level", "WARN", "--specpath", "build", "--name", "BigBlueFish",
        "--icon", ICON, "--paths", UPSTREAM, "--hidden-import", "keyring.backends.Windows",
        "--collect-all", "sherpa_onnx", "--collect-submodules", "win32ctypes",
        "--collect-all", "certifi", "--exclude-module", "pet.app",
        "--exclude-module", "imageio_ffmpeg",
        "--exclude-module", "pet.screen_capture", "--exclude-module", "pytest",
        "--exclude-module", "PySide6.QtWebEngineCore",
    ]
    for src in (
        ICON, UPSTREAM / "LICENSE", UPSTREAM / "THIRD_PARTY_NOTICES.md",
        MODEL / "LICENSE", MODEL / "tokens.txt", MODEL / "model.int8.onnx",
        MODEL / "test_wavs/zh.wav",
    ):
        dest = (src if src.is_dir() else src.parent).relative_to(ASSETS)
        args.extend(["--add-data", f"{src}:{dest}"])
    # Retain the license texts shipped by the runtime wheels.
    site = Path(sys.prefix) / "Lib/site-packages"
    for info in sorted(site.glob("*.dist-info")):
        for item in info.glob("[Ll][Ii][Cc][Ee][Nn][Ss]*"):
            dest = Path("licenses") / info.name
            args.extend(["--add-data", f"{item}:{dest}"])
    run(*args, ROOT / "main.py")
    # These are already prepared WebP frames, not Python dependencies. Avoid
    # classifying every frame as a potential binary in PyInstaller's analysis.
    shutil.copytree(FISH.parent, DIST / "BigBlueFish/_internal/shenshen")


def source_archive():
    sources = [
        "main.py", "prepare.py", "build.py", "share.py", "requirements.txt", "pytest.ini",
        "BigBlueFish.iss", "README.md", "NOTICE.md", "docs/roadmap.md", ".gitignore",
        ".cache/upstream/packs-index.json", ".cache/upstream/assets/icon.ico",
        ".cache/upstream/LICENSE", ".cache/upstream/THIRD_PARTY_NOTICES.md",
    ]
    with ZipFile(SOURCE, "w", ZIP_DEFLATED) as archive:
        for name in sources:
            archive.write(ROOT / name, name)
        for directory in (ROOT / "bluefish", ROOT / "tests", UPSTREAM / "pet"):
            for path in sorted(directory.rglob("*")):
                if "graphify-out" not in path.parts and path.suffix in {".py", ".json", ".qss"}:
                    archive.write(path, path.relative_to(ROOT))
        archive.writestr(".cache/upstream/REVISION", COMMIT + "\n")


def verify(exe: Path):
    print(f"Checking {exe}", flush=True)
    subprocess.run([exe, "--self-test"], cwd=exe.parent, timeout=90, check=True)


def check_install(installer: Path):
    with TemporaryDirectory(dir=ASSETS, prefix="安装验证-") as target:
        run(installer, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
            "/NOICONS", "/CHECKONLY=1", f"/DIR={target}")
        verify(Path(target) / "BigBlueFish.exe")


def checksum(artifact: Path):
    with artifact.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    return f"{digest}  {artifact.name}\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-prepare", action="store_true")
    parser.add_argument("--skip-freeze", action="store_true")
    parser.add_argument("--check-install", action="store_true")
    args = parser.parse_args()
    if not args.skip_prepare:
        run(sys.executable, "prepare.py", "--installer")
    if not args.skip_freeze:
        freeze()
    verify(DIST / "BigBlueFish/BigBlueFish.exe")
    run(INNO / "ISCC.exe", "--quiet", "BigBlueFish.iss")
    if args.check_install:
        check_install(INSTALLER)
    source_archive()
    for artifact in (INSTALLER, SOURCE):
        line = checksum(artifact)
        artifact.with_suffix(artifact.suffix + ".sha256").write_text(line, encoding="utf-8")
        print(line, end="")


if __name__ == "__main__":
    main()

"""Fetch and verify build inputs. Never called when starting the installed app."""

import json
import subprocess
import sys
import tarfile
from hashlib import file_digest
from zipfile import ZipFile

from bluefish.actions import ALL_ACTIONS
from bluefish.originals import SCENES, generate
from bluefish.paths import ASSETS, FISH, MODEL

UPSTREAM = ASSETS / "upstream"
COMMIT = "59c8bda3d1078155564267fbcb34fff9d2d80aff"
INNO = ASSETS / "inno"


def fetch(name, url, sha256):
    path = ASSETS / name
    partial = path.with_suffix(".partial")
    if not path.exists():
        subprocess.run(["curl.exe", "-fLsS", "--retry", "3", "--retry-all-errors", "--max-time", "3600",
                        "--continue-at", "-", "-o", str(partial), url], check=True)
    source = path if path.exists() else partial
    with source.open("rb") as file:
        if file_digest(file, "sha256").hexdigest() != sha256:
            raise ValueError(f"SHA-256 mismatch: {source}")
    if source == partial:
        partial.replace(path)
    return path


def upstream():
    git = ["git", "-c", "core.autocrlf=false", "-c", "http.sslBackend=schannel",
           "-c", "http.version=HTTP/1.1"]
    if not UPSTREAM.exists():
        subprocess.run([*git, "clone", "--branch", "v4.4.0", "--depth", "1",
                        "--sparse", "--filter=blob:none",
                        "https://github.com/MerZlin/dsh-pet-indesktop.git", str(UPSTREAM)], check=True)
    if (UPSTREAM / ".git").exists():
        rev = subprocess.check_output([*git, "rev-parse", "HEAD"], cwd=UPSTREAM, text=True)
        if rev.strip() != COMMIT:
            raise ValueError("Unexpected dsh-pet-indesktop revision")
        if not (UPSTREAM / "pet/chat/memory.py").exists():
            subprocess.run([*git, "sparse-checkout", "set", "pet", "assets/sounds"],
                           cwd=UPSTREAM, check=True)
    elif (UPSTREAM / "REVISION").read_text(encoding="utf-8").strip() != COMMIT:
        raise ValueError("Unexpected packaged source revision")


def character():
    packs = json.loads((UPSTREAM / "packs-index.json").read_text(encoding="utf-8"))["packs"]
    pack = next(p for p in packs if p["id"] == "shenshen" and p["variant"] == "base")
    missing = ALL_ACTIONS.difference(SCENES)
    for part in pack["parts"]:
        filename = "shenshen.zip" if part["name"] == "core" else f"{part['name']}.zip"
        archive = fetch(filename, part["urls"][0], part["sha256"])
        with ZipFile(archive) as z:
            for clip in json.loads(z.read("part.json"))["clips"]:
                if clip["name"] not in missing:
                    continue
                directory = clip["dir"]
                for i in range(1, clip["frames"] + 1):
                    z.extract(f"{directory}/f_{i:04}.webp", FISH.parent)
                z.extract(f"{directory}/meta.json", FISH.parent)
                missing.discard(clip["name"])
            if part["name"] == "core":
                z.extract("manifest.json", FISH.parent)
    if missing:
        raise ValueError(f"Missing animations: {sorted(missing)}")
    generate(FISH)


def prepare():
    ASSETS.mkdir(exist_ok=True)
    upstream()
    character()
    archive = fetch("sense-voice.tar.bz2",
                    f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{MODEL.name}.tar.bz2",
                    "7d1efa2138a65b0b488df37f8b89e3d91a60676e416f515b952358d83dfd347e")
    with tarfile.open(archive) as tar:
        for name in ("LICENSE", "tokens.txt", "model.int8.onnx", "test_wavs/zh.wav"):
            tar.extract(f"{MODEL.name}/{name}", ASSETS, filter="data")
    if "--installer" in sys.argv and not (INNO / "ISCC.exe").exists():
        installer = fetch("innosetup.exe",
                          "https://github.com/jrsoftware/issrc/releases/download/is-7_1_1/innosetup-7.1.1-x64.exe",
                          "8a5a6711c3766a6e5fb74f280ba0e3551e719ce94538d901fdbd1f8f9920b3f0")
        subprocess.run([str(installer), "/CURRENTUSER", "/VERYSILENT", "/SUPPRESSMSGBOXES",
                        "/NORESTART", "/PORTABLE=1", f"/DIR={INNO}"], check=True)


if __name__ == "__main__":
    prepare()

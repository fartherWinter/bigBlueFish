import json
import shutil
import sys

import pytest
from PIL import Image

import build
import share
from share import ANIM, stage_payload


def test_share_preserves_timing_transparency_and_originals(tmp_path):
    source, target = tmp_path / "full", tmp_path / "small"
    idle = ANIM / "idle/待机"
    action = ANIM / "original/月牙摇篮"
    frame = Image.new("RGBA", (640, 360))
    frame.paste((26, 102, 255, 255), (200, 80, 440, 320))
    frame.paste((255, 220, 128, 128), (20, 80, 120, 180))
    meta = {"frames": 2, "fps": 24, "source": "demo", "encoder": "lossless"}
    for clip in (idle, action):
        (source / clip).mkdir(parents=True)
        (source / clip / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        for i in (1, 2):
            frame.save(source / clip / f"f_{i:04}.webp", lossless=True)
    (source / "_internal/model.onnx").write_bytes(b"model")
    originals = {p.relative_to(source): p.read_bytes() for p in source.rglob("*") if p.is_file()}

    stage_payload(source, target)

    assert {p.relative_to(target) for p in target.rglob("*") if p.is_file()} == originals.keys()
    for path, data in originals.items():
        assert (source / path).read_bytes() == data
        if action not in path.parents:
            assert (target / path).read_bytes() == data
    info = json.loads((target / action / "meta.json").read_text(encoding="utf-8"))
    assert (info["frames"], info["fps"], info["source"]) == (2, 24, "demo")
    assert "lossy" in info["encoder"]
    for path in (target / action).glob("*.webp"):
        with Image.open(path) as compressed:
            assert compressed.size == (384, 216)
            alpha = compressed.getchannel("A")
            assert alpha.getpixel((0, 0)) == 0
            assert alpha.getpixel((190, 100)) == 255
            assert 115 <= alpha.getpixel((40, 70)) <= 140


def test_full_split_installs_original_frame(tmp_path, monkeypatch):
    if not (share.INNO / "ISCC.exe").is_file():
        pytest.skip("Run prepare.py --installer to test the Windows installer")
    for name in ("BigBlueFish.iss", "NOTICE.md", "README.md", ".cache/upstream/assets/icon.ico"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(share.ROOT / name, tmp_path / name)
    dist = tmp_path / "dist"
    frame = ANIM / "original/月牙摇篮/f_0001.webp"
    original = dist / "BigBlueFish" / frame
    original.parent.mkdir(parents=True)
    Image.new("RGBA", (640, 360), (5, 10, 40, 140)).save(original, lossless=True)
    expected = original.read_bytes()
    single = dist / "BigBlueFish-Setup.exe"
    single.write_bytes(b"existing installer")
    installed = []
    monkeypatch.setattr(share, "ROOT", tmp_path)
    monkeypatch.setattr(share, "DIST", dist)
    monkeypatch.setattr(sys, "argv", ["share.py", "--full-split"])
    # The small fixture has no executable, so inspect its actual installed frame instead.
    monkeypatch.setattr(build, "verify", lambda exe: installed.append((exe.parent / frame).read_bytes()))

    share.main()

    assert installed == [expected]
    assert original.read_bytes() == expected
    assert single.read_bytes() == b"existing installer"
    assert not (dist / "share").exists()
    parts = dist / "full/parts"
    assert (parts / "BigBlueFish-Full-Parts.exe").is_file()
    assert (parts / "BigBlueFish-Full-Parts-1.bin").is_file()
    manifest = parts / "BigBlueFish-Full-Parts.sha256"
    assert manifest.read_text(encoding="utf-8") == "".join(
        build.checksum(p) for p in sorted(parts.iterdir()) if p != manifest
    )

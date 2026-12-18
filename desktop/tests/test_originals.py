import json

import pytest
from PIL import Image, ImageChops, ImageStat
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter

from bluefish.actions import DRAGON, FESTIVALS, IDLE, ORIGINALS
from bluefish.festivals import RED
from bluefish.originals import FRAMES, SCENES, render
from bluefish.painting import hold, pose
from bluefish.paths import FISH


@pytest.mark.parametrize("fist", [True, False])
def test_grip_preserves_prop_occlusion_and_outer_clip(fist):
    sources = {p.parent.name: p.parent for p in FISH.glob("*/*/meta.json")}
    frame = QImage(160, 100, QImage.Format_ARGB32_Premultiplied)
    frame.fill(Qt.transparent)
    prop = QColor("#16b59c")
    with QPainter(frame) as painter:
        painter.setClipRect(0, 0, 160, 65)
        body = pose(painter, sources, IDLE, 1, 85, 124, free_arms=True)
        with hold(painter, sources, body, [(45, 61), (115, 61)], fist=fist):
            painter.translate(15, 30)
            painter.fillRect(0, 0, 130, 55, prop)
        assert painter.transform().isIdentity()
    for x in (45, 115):
        # The prop covers both sleeves. Only the fingers overlap its front.
        assert frame.pixelColor(x, 39) == prop
        finger = frame.pixelColor(x, 61)
        assert finger.alpha() == 255 and finger.red() > finger.blue()
        assert frame.pixelColor(x, 67).alpha() == 0


@pytest.mark.parametrize("tilt", [-7, 0, 7])
def test_raised_sleeves_leave_the_original_apron_straps_visible(tilt):
    sources = {p.parent.name: p.parent for p in FISH.glob("*/*/meta.json")}
    frame = QImage(640, 360, QImage.Format_ARGB32_Premultiplied)
    frame.fill(Qt.transparent)
    with QPainter(frame) as painter:
        painter.setRenderHint(QPainter.Antialiasing)
        body = pose(painter, sources, IDLE, 1, tilt=tilt, squash=.05, free_arms=True)
        before = frame.copy()
        with hold(painter, sources, body, [(250, 207), (380, 207)], fist=True):
            pass
    for x in (295, 335):
        for y in range(218, 230):
            point = body.map(QPointF(x, y)).toPoint()
            assert frame.pixel(point) == before.pixel(point)
    assert frame != before


@pytest.mark.parametrize("number, x, y, hit", [(24, 298, 228, -1), (39, 273, 227, 1), (136, 275, 223, 0)])
def test_dragon_boat_drum_skin_is_clear_of_sleeves(number, x, y, hit):
    # Drum centres sampled in the finished clip: left beat, right beat, recovery.
    with Image.open(FISH / "original" / DRAGON / f"f_{number:04}.webp") as frame:
        for side in (-1, 1):
            cx = x + side * 24
            if side == hit:
                assert frame.getpixel((cx, y - 8)) == QColor(RED).getRgb()
            else:
                skin = frame.crop((cx - 4, y - 7, cx + 4, y - 3))
                assert skin.getcolors() == [(32, QColor("#ffe0a3").getRgb())]


def test_dragon_boat_jump_keeps_a_mallet_on_each_side_of_the_face():
    red = QColor(RED).getRgb()
    for number in range(112, 127):
        with Image.open(FISH / "original" / DRAGON / f"f_{number:04}.webp") as frame:
            for left, right in ((170, 255), (255, 334), (334, 412)):
                area = frame.crop((left, 75, right, 195))
                pixels = sum(n for n, color in area.getcolors(65536) if color == red)
                if left == 255:
                    assert pixels == 0, number
                else:
                    assert pixels > 100, number


@pytest.mark.parametrize("name", (*ORIGINALS, *FESTIVALS))
def test_original_animation_is_transparent_and_returns_to_idle(name):
    sources = {p.parent.name: p.parent for p in FISH.glob("*/*/meta.json")}
    directory = sources[name]
    meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
    assert meta["frames"] == FRAMES and meta["fps"] == 24
    assert (directory / "f_0001.webp").read_bytes() == (directory / f"f_{FRAMES:04}.webp").read_bytes()
    bounds = set()
    for t in range(FRAMES):
        frame = render(SCENES[name], sources, t)
        if t == 0:
            idle = frame.convert("RGBa")
        elif t in (1, FRAMES - 2):
            # Matching endpoints alone misses a hard cut on either side of idle.
            delta = ImageStat.Stat(ImageChops.difference(idle, frame.convert("RGBa")))
            assert max(delta.mean) < 1, (name, t, delta.mean)
        left, top, right, bottom = frame.getbbox()
        assert min(left, top, 640 - right, 360 - bottom) >= 8, (name, t)
        bounds.add((left, top, right, bottom))
        with Image.open(directory / f"f_{t + 1:04}.webp") as baked:
            assert baked.size == (640, 360) and baked.mode == "RGBA"
            # WebP may change hidden RGB where alpha is zero. Compare display pixels.
            assert baked.convert("RGBa").tobytes() == frame.convert("RGBa").tobytes()
    assert len(bounds) > FRAMES // 2

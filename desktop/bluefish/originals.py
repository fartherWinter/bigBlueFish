"""Bake new choreography from the pinned Shenshen poses. See NOTICE.md for credits."""

import json
from contextlib import nullcontext
from math import cos, pi, sin, tau
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath

from .actions import CLICKS, DIVE, IDLE, MOON, PLANE, SLEEP, SPIN, STAR
from .festivals import FESTIVAL_SCENES
from .painting import DANCE, arc, ease, hold, outline, pose, shade, sparkle
from .paths import FISH

FRAMES = 168


def pool(p, x, size, t):
    if not size:
        return
    p.save()
    p.translate(x, 321)
    p.scale(size, size)
    p.setBrush(shade(-19, 19, "#5270cb", "#65e6ef"))
    p.setPen(outline("#427ac0", 3))
    p.drawEllipse(QRectF(-138, -19, 276, 38))
    p.setBrush(Qt.NoBrush)
    for r, color in ((143, "#85eaff"), (126, "#efffff"), (101, "#8fe9ff")):
        p.setPen(outline(color, 4))
        ring = QRectF(-r, -r / 7, 2 * r, 2 * r / 7)
        for angle in (0, 180):
            p.drawArc(ring, (angle + 6 * t + 3 * r) * 16, 134 * 16)
    p.restore()


def splash(p, x, t):
    for i in range(14):
        u = (t - i % 4 * 2) / (22 + i % 3 * 5)
        if not 0 < u < 1:
            continue
        cx = x + (-1 if i % 2 else 1) * (34 + (68 + i * 5) * u)
        cy = 322 - (72 + 23 * (i % 5)) * 4 * u * (1 - u)
        radius = (6 + i % 4 * 2) * sin(pi * u) ** 0.5
        p.setBrush(shade(cy - radius, cy + radius, "#deffff", "#4ac9ff"))
        p.setPen(outline("#509bdd", 1.8))
        p.drawEllipse(QPointF(cx, cy), radius, radius)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("white"))
        p.drawEllipse(QPointF(cx - radius * 0.3, cy - radius * 0.35), radius / 4, radius / 4)


def dive(p, sources, t):
    x = 320 - 138 * ease(t, 44, 73)
    pool(p, x, ease(t, 3, 23) - ease(t, 87, 108), t)
    pool(p, 320, ease(t, 106, 121) - ease(t, 127, 153), t)
    p.save()
    if 32 <= t <= 87:
        surface = QPainterPath()
        surface.addRect(QRectF(0, 0, 640, 335 - 12 * ease(t, 32, 39)))
        p.setClipPath(surface)
    if t < 49:
        sink = ease(t, 32, 49)
        # The source crouch snaps from standing to seated. Compress into the water
        # first, then let the waterline hide the change of silhouette.
        crouch = ease(t, 16, 35)
        pose(p, sources, IDLE, 1 + t, x, 330 + 195 * sink, 1 - .19 * sink,
             -6 * sink, squash=.26 * crouch)
    if 44 <= t <= 73:
        wave = (t - 44) / 29
        p.save()
        p.translate(x, 332 - 103 * sin(pi * wave))
        p.rotate(24 * sin(tau * wave))
        fin = QPainterPath()
        fin.moveTo(-12, 120)
        fin.cubicTo(1, 56, -72, 76, -76, 0)
        fin.cubicTo(-50, 15, -27, -1, 0, 38)
        fin.cubicTo(27, -1, 50, 15, 76, 0)
        fin.cubicTo(72, 76, -1, 56, 12, 120)
        p.fillPath(fin, shade(0, 102, "#85dafa", "#284581"))
        p.strokePath(fin, outline("#2d4a80", 4))
        for side in (-1, 1):
            p.setPen(outline("#bcf5ff", 4))
            p.drawLine(QPointF(56 * side, 22), QPointF(42 * side, 38))
        p.restore()
    if t >= 69:
        jump = ease(t, 69, 91)
        travel = ease(t, 81, 123)
        height = 543 - 274 * jump + 61 * ease(t, 99, 123)
        spin = 72 + 61 * ease(t, 69, 111) + 107 * ease(t, 111, 165)
        impact = .10 * arc(t, 122, 130) - .035 * arc(t, 130, 139)
        pose(p, sources, SPIN, spin, x + travel * 138, height,
             0.8 + 0.2 * travel, 12 * sin(tau * travel), squash=impact)
    p.restore()
    splash(p, 320, t - 34)
    splash(p, 182, t - 72)
    splash(p, 320, (t - 120) * 1.4)


def star(p, x, y, radius, angle=0):
    if radius < 1:
        return
    p.save()
    p.translate(x, y)
    p.rotate(angle)
    p.scale(radius / 32, radius / 32)
    shape = QPainterPath()
    shape.moveTo(0, -32)
    for i in range(1, 11):
        r = 18 if i % 2 else 32
        shape.lineTo(r * sin(i * pi / 5), -r * cos(i * pi / 5))
    shape.closeSubpath()
    p.strokePath(shape, outline("#a66441", 7))
    p.fillPath(shape, shade(-23, 25, "#fff89c", "#ffa433"))
    p.strokePath(shape, outline("#fff3bf", 3))
    p.setPen(outline("#674155", 4))
    for side in (-1, 1):
        p.drawLine(QPointF(side * 8, -3), QPointF(side * 8, 1))
    p.drawArc(QRectF(-3, 1, 6, 6), 198 * 16, 144 * 16)
    p.restore()


def star_pose(t):
    jump = arc(t, 43, 83)
    hop = arc(t, 98, 131)
    x = 320 + 89 * (ease(t, 42, 79) - ease(t, 98, 131))
    y = 330 - 62 * jump - 33 * hop
    size = 1 - 0.11 * jump
    return x, y, size, -7 * hop


def star_position(t):
    x, y, size, tilt = star_pose(t)
    catch = ease(t, 47, 65)
    flight = ease(t, 4, 47)
    hand_x = x + (99 * sin(tilt * pi / 180) - 5) * size
    hand_y = y - 99 * size + 6 * arc(t, 65, 75)
    return (60 + 432 * flight + (hand_x - 492) * catch,
            163 - 107 * flight - 56 * sin(pi * flight) + (hand_y - 56) * catch)


def shooting_star(p, sources, t):
    x, y, size, tilt = star_pose(t)
    if 98 <= t <= 143:
        for i in range(12):
            u = ease(t, 98 + i % 3 * 2, 135 + i % 5 * 2)
            a = tau * i / 12
            sx = 397 + 191 * u * cos(a)
            sy = 219 + 97 * u * sin(a) - 93 * sin(pi * u)
            sparkle(p, sx, sy, (12 + i % 4 * 4) * sin(pi * u), "#ffac56" if i % 2 else "#ffe380")
    if t < 43:
        pose(p, sources, "东张西望", 1 + 37 * sin(pi * t / 43))
    else:
        frame = 1 + 45 * ease(t, 43, 82) - 45 * ease(t, 107, 157)
        impact = .065 * arc(t, 83, 91) + .06 * arc(t, 131, 140)
        body = pose(p, sources, DANCE, frame, x, y, size, tilt, squash=impact, free_arms=True)

    # The star turns in the air before meeting the heart-shaped hands.
    for i in range(11, 0, -1):
        u = t - i
        if not 4 < u < 65:
            continue
        sx, sy = star_position(u)
        r = ease(u, 4, 13) * (1 - ease(u, 58, 65))
        sparkle(p, sx, sy + 9 * sin(i * 2), (16 - i) * r, "#ffa946")
    grip = nullcontext()
    if t >= 43:
        catch = ease(t, 47, 65) - ease(t, 100, 119)
        cx = x + (99 * sin(tilt * pi / 180) - 5) * size
        palms = [(cx + side * (49 - 27 * catch) * size,
                  y - (66 + 25 * catch) * size + 6 * arc(t, 65, 75)) for side in (-1, 1)]
        grip = hold(p, sources, body, palms, size, bend=12 * catch)
    with grip:
        if not 4 < t < 109:
            return
        burst = ease(t, 95, 109)
        radius = 25 + 3 * cos(max(0, t - 65) / 4) + 10 * burst
        star(p, *star_position(t), radius * ease(t, 4, 13) * (1 - burst ** 3),
             360 * ease(t, 4, 47) + 12 * sin(pi * burst))


def cradle(p, sources, t):
    lift = ease(t, 14, 54) - ease(t, 113, 154)
    swing = tau * (t - 54) / 76
    p.save()
    p.translate(320 + 34 * lift * sin(swing), 330 - (64 + 9 * cos(2 * swing)) * lift)
    p.rotate(7 * lift * sin(swing))
    if lift:
        p.save()
        p.scale(lift ** 0.5, lift)
        moon = QPainterPath()
        moon.moveTo(-172, -131)
        moon.cubicTo(-136, 36, 136, 36, 172, -131)
        moon.cubicTo(191, 108, -191, 108, -172, -131)
        p.strokePath(moon, outline("#af6746", 8))
        p.fillPath(moon, shade(-76, 44, "#fff6a0", "#ffad4e"))
        p.strokePath(moon, outline("#fff7c7", 3.5))
        for side in (-1, 1):
            cx = 151 * side
            tip = cx - 17 * sin(swing - .85) + side * 3 * sin(2 * swing)
            p.setPen(outline("#b77952", 3))
            p.drawLine(QPointF(cx, -32), QPointF(tip, 13))
            star(p, tip, 17, 17, 15 * sin(swing - 0.7))
            sparkle(p, 121 * side, -18, 11, "white")
            sparkle(p, 163 * side, -101, 16, "#ffd87e")
        p.restore()
    # Stay in the seated section until the wake-up, without toggling sleep mode.
    if t < 54:
        frame = 1 + t * 1.22
    elif t < 113:
        frame = 67 + 5 * (1 - cos(2 * swing))
    else:
        frame = 182 + 0.8 * (t - 113)
    pose(p, sources, SLEEP, frame, 0, -7 * lift, 1 - 0.18 * lift,
         -2.5 * lift * sin(swing - .55), squash=.023 * lift * cos(swing * 1.5))
    p.restore()
    for i in range(8):
        a = i * 0.79
        sparkle(p, 320 + (146 + 43 * sin(a)) * (-1 if i % 2 else 1),
                58 + i * 16 + 11 * cos(swing + a), lift * (10 + 7 * sin(2 * swing + a)), "#ffb44f")


def heart(p, x, y, size):
    p.save()
    p.translate(x, y)
    p.scale(size, size)
    shape = QPainterPath()
    shape.moveTo(0, 12)
    shape.cubicTo(-26, -6, -7, -17, 0, -7)
    shape.cubicTo(7, -17, 26, -6, 0, 12)
    p.fillPath(shape, QColor("#f16183"))
    p.strokePath(shape, outline("#fff0eb", 2))
    p.restore()


def paper_plane(p, sources, t):
    path = QPainterPath()
    path.moveTo(346, 234)
    path.cubicTo(445, 228, 582, 207, 516, 108)
    path.cubicTo(444, 0, 156, 48, 104, 148)
    path.cubicTo(52, 248, 244, 314, 432, 266)
    path.cubicTo(530, 241, 558, 148, 560, 65)
    distance = path.length()
    flight = ease(t, 29, 146)
    along = path.percentAtLength(distance * flight)
    lean = sin(tau * flight) * 6 - 3 * arc(t, 14, 29)
    frame = 1 + 1.25 * t + 26 * ease(t, 116, 151)
    behind = .26 <= along <= .53
    grip = nullcontext()
    if t < 43:
        launch = ease(t, 6, 26) - ease(t, 29, 42)
        body = pose(p, sources, CLICKS[0], frame, tilt=lean, free_arms=True)
        palms = [(266 + 22 * launch, 265 - 16 * launch), (364 - 25 * launch, 265 - 24 * launch)]
        grip = hold(p, sources, body, palms, .94)
    elif not behind:
        pose(p, sources, CLICKS[0], frame, tilt=lean)
    for i in range(1, 15):
        u = flight - i * .011
        if u <= 0 or t >= 151:
            break
        point = path.pointAtPercent(path.percentAtLength(distance * u))
        size = (1 - i / 16) * (1 - ease(t, 134, 151))
        if i % 5 == 0:
            heart(p, point.x(), point.y(), size * 1.3)
        else:
            p.setBrush(QColor("#ff92ad"))
            p.setPen(outline("#fff8fb", 1.2))
            p.drawEllipse(point, 5 * size, 5 * size)
    size = (ease(t, 6, 26) - ease(t, 122, 146)) * (1 - .27 * arc(t, 55, 96))
    with grip:
        if size <= 0:
            return
        p.save()
        point = path.pointAtPercent(along)
        p.translate(point.x(), point.y() + 22 * (1 - ease(t, 6, 26)))
        p.rotate(-path.angleAtPercent(along) - 8 * arc(t, 20, 35))
        p.scale(size, size * (1 - .42 * sin(2 * tau * flight) ** 2))
        for color, points in (
            ("#fff4fa", [(-43, -35), (52, 0), (-24, -1)]),
            ("#cf7396", [(-24, -1), (52, 0), (-21, 21)]),
            ("#ffafc8", [(-43, 25), (52, 0), (-14, 3)]),
        ):
            fold = QPainterPath(QPointF(*points[0]))
            fold.lineTo(*points[1])
            fold.lineTo(*points[2])
            fold.closeSubpath()
            p.fillPath(fold, QColor(color))
            p.strokePath(fold, outline("#994e72", 2.8))
        heart(p, -16, -14, 0.6)
        p.restore()
    if behind:
        pose(p, sources, CLICKS[0], frame, tilt=lean)


SCENES = {DIVE: dive, STAR: shooting_star, MOON: cradle, PLANE: paper_plane, **FESTIVAL_SCENES}


def _draw(scene, sources, t):
    image = QImage(640, 360, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        if t in (0, FRAMES - 1):
            pose(p, sources, IDLE, 1)
        else:
            scene(p, sources, t)
    rgba = image.convertToFormat(QImage.Format_RGBA8888)
    return Image.frombytes("RGBA", (640, 360), bytes(rgba.constBits()))


def render(scene, sources, t):
    frame = _draw(scene, sources, t)
    edge = min(t, FRAMES - 1 - t)
    if 0 < edge < 6:
        # Even neutral poses have different hair and eye positions. Blend only
        # the transition to idle, in premultiplied alpha to avoid dark fringes.
        idle = _draw(scene, sources, 0)
        return Image.blend(idle.convert("RGBa"), frame.convert("RGBa"), ease(edge, 0, 6)).convert("RGBA")
    return frame


def generate(root: Path, scenes=SCENES):
    sources = {path.parent.name: path.parent for path in root.glob("*/*/meta.json")}
    for name, scene in scenes.items():
        directory = root / "original" / name
        directory.mkdir(parents=True, exist_ok=True)
        for t in range(FRAMES):
            frame = render(scene, sources, t)
            frame.save(directory / f"f_{t + 1:04}.webp", lossless=True, method=1)
        module = "festivals" if name in FESTIVAL_SCENES else "originals"
        meta = {"fps": 24.0, "frames": FRAMES, "source": f"bluefish.{module}:{scene.__name__}"}
        (directory / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--festivals", action="store_true", help="Bake only the six festival clips")
    generate(FISH, FESTIVAL_SCENES if parser.parse_args().festivals else SCENES)

"""The same bay at sunset and after dark, in the theater's 640 × 360 coordinates."""

from functools import lru_cache
from itertools import pairwise
from math import pi, sin
from random import Random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QRadialGradient

from .painting import outline, shade


def glow(p, x, y, radius, color, height=None):
    p.save()
    p.translate(x, y)
    p.scale(radius, height or radius)
    light = QRadialGradient(0, 0, 1)
    light.setColorAt(0, QColor(color))
    light.setColorAt(1, Qt.transparent)
    p.fillRect(QRectF(-1, -1, 2, 2), light)
    p.restore()


def glint(p, x, y, radius, color="#fff7c5"):
    shape = QPainterPath(QPointF(x, y - radius))
    for dx, dy in ((.72, 0), (0, 1), (-.72, 0), (0, -1)):
        shape.quadTo(x, y, x + dx * radius, y + dy * radius)
    p.fillPath(shape, QColor(color))


def _sky(p, rng, dusk):
    sky = shade(0, 193, "#374681" if dusk else "#0c1745", "#ffd493" if dusk else "#f6beba")
    sky.setColorAt(.47, QColor("#bc7caa" if dusk else "#294f95"))
    sky.setColorAt(.78, QColor("#ffad9e" if dusk else "#7e82c2"))
    p.fillRect(0, 0, 640, 195, sky)
    glow(p, 390, 184, 310, "#94ffb589" if dusk else "#9876e2ff", 123)
    for _ in range(420):
        x, y = rng.uniform(0, 640), rng.uniform(0, 152)
        r = rng.uniform(.18, 1.18)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(233, 251, 255, rng.randint(48, 231)))
        p.drawEllipse(QPointF(x, y), r, r)
        if r > 1.08 and y < 126:
            glow(p, x, y, 8, "#5280d5ff")
            glint(p, x, y, rng.uniform(2, 4))
    if not dusk:
        glow(p, 485, 77, 137, "#96ffccaa")
        glow(p, 485, 77, 75, "#b3fff1b7")
        disk = QPainterPath()
        disk.addEllipse(QPointF(485, 77), 39, 39)
        shadow = QPainterPath()
        shadow.addEllipse(QPointF(474, 64), 35, 35)
        p.fillPath(disk, QColor("#394d5caa"))
        p.fillPath(disk.subtracted(shadow), shade(43, 113, "#ffffef", "#ffe2a1"))
        glint(p, 469, 67, 9)
        glint(p, 487, 55, 3)
    # The crowns of the clouds catch the last light from beyond the headland.
    for x, y, width, high in ((-26, 148, 265, 51), (438, 137, 275, 28),
                              (170, 155, 173, 11), (318, 172, 241, 19), (-5, 172, 169, 18)):
        for layer in range(3):
            bank = QPainterPath(QPointF(x, y))
            for i in range(24):
                dx = width / 24
                h = high * (.9 - .23 * layer) * (.69 + .24 * sin(i * .57 + layer)
                                                 + rng.uniform(-.16, .16)) * sin(i * .136)
                bank.quadTo(x + dx * i, y - h * 1.18, x + dx * (i + 1), y - h * .85)
            bank.quadTo(x + width * .7, y + 7, x, y)
            p.fillPath(bank, shade(y - high, y + 5, "#a6ffd9cd", "#226455ae"))
        for _ in range(19):
            a, b = x + rng.uniform(0, width), y + rng.uniform(-1, 7)
            p.setPen(outline("#44ffe8db", rng.uniform(.4, 1.3)))
            p.drawLine(QPointF(a, b), QPointF(a + rng.uniform(5, 46), b - 1))


def _shore(p, rng):
    for color, peaks in (
        ("#6769a2", (151, 137, 156, 144, 168, 157, 172, 181, 163, 151, 154, 125, 140)),
        ("#384980", (149, 161, 151, 177, 175, 168, 185, 191, 177, 169, 156, 165, 147)),
        ("#162c5a", (148, 155, 168, 171, 182, 185, 194, 194, 194, 188, 178, 153, 161)),
    ):
        ridge = QPainterPath(QPointF(0, 196))
        for i, (a, b) in enumerate(pairwise(peaks)):
            for k in range(20):
                x = (20 * i + k) * 640 / 239
                y = a + (b - a) * k / 20 + 1.7 * sin(x / 6) + rng.uniform(-1.5, 1.5)
                ridge.lineTo(x, y)
        ridge.lineTo(640, 196)
        p.fillPath(ridge, QColor(color))
    for _ in range(70):
        x = rng.choice((rng.uniform(0, 273), rng.uniform(463, 640)))
        y = 190 - rng.uniform(0, .17) * max(0, abs(x - 331) - 92)
        w = rng.randint(4, 10)
        p.fillRect(QRectF(x, y, w, 194 - y), QColor(rng.choice(("#162953", "#223462", "#303f71"))))
        roof = QPainterPath(QPointF(x - 1, y))
        roof.lineTo(x + w * .5, y - w * .54)
        roof.lineTo(x + w + 1, y)
        p.fillPath(roof, QColor("#12264d"))
        if rng.random() < .78:
            glow(p, x + 2, y + 3, 5, "#8effa448")
            p.fillRect(QRectF(x + 1, y + 2, 1.8, 2.3), QColor("#ffe9a9"))
    p.save()
    p.translate(584, 159)
    tower = QPainterPath(QPointF(-9, 0))
    tower.lineTo(-5, -44)
    tower.lineTo(5, -44)
    tower.lineTo(9, 0)
    p.fillPath(tower, QColor("#ffe0bb"))
    p.save()
    p.setClipPath(tower)
    for y in (-38, -19):
        p.fillRect(-9, y, 18, 8, QColor("#b95760"))
    p.fillRect(0, -44, 10, 44, QColor("#87322d5e"))
    p.restore()
    p.fillRect(-9, -45, 18, 3, QColor("#12264d"))
    p.fillRect(-12, -3, 24, 5, QColor("#152958"))
    p.fillRect(-5, -55, 10, 10, QColor("#fff6b7"))
    roof = QPainterPath(QPointF(-8, -55))
    roof.lineTo(0, -63)
    roof.lineTo(8, -55)
    p.fillPath(roof, QColor("#172c58"))
    glow(p, 0, -50, 25, "#faffcd79")
    glint(p, 0, -50, 9)
    p.restore()


def _sea(p, rng, dusk):
    water = shade(192, 360, "#efac9c" if dusk else "#9a9ddd", "#091a40")
    water.setColorAt(.14, QColor("#626499" if dusk else "#347eb0"))
    water.setColorAt(.45, QColor("#253867" if dusk else "#194a79"))
    p.fillRect(0, 192, 640, 168, water)
    for _ in range(470):
        x, y = rng.uniform(-10, 640), rng.uniform(192, 360)
        width = rng.uniform(3, 29) * (y - 158) / 116
        wave = QPainterPath(QPointF(x, y))
        wave.quadTo(x + width * .5, y - width * .08, x + width, y)
        wave.quadTo(x + width * .8, y + width * .1, x, y)
        p.fillPath(wave, QColor(rng.choice(("#50122057", "#65223562", "#3966c5f2", "#4591dded"))))
    for x, spread, count in ((482 if not dusk else 338, 47, 146), (584, 15, 38),
                             (541, 7, 25), (224, 9, 31), (128, 16, 37)):
        glow(p, x, 199, spread * 2, "#80ffda92", spread * 2)
        for i in range(count):
            u = i / count
            y = 192 + u * count
            offset = rng.gauss(0, .48) * spread * (1 + u)
            w = rng.uniform(1, 6 + spread * .21)
            p.setPen(outline(QColor(255, 227, 164, int(rng.uniform(58, 220) * (1 - u))), 1 + u))
            p.drawLine(QPointF(x + offset - w, y), QPointF(x + offset + w, y))
    for _ in range(65):
        x, y = rng.uniform(0, 640), rng.uniform(208, 360)
        glow(p, x, y, 6, "#8358e9ff", 3)
        glint(p, x, y, rng.uniform(.7, 2.7), "#78eaff")


@lru_cache(maxsize=2)
def harbor(dusk=False):
    """Paint fine details once, even when the curtain or mist is moving."""
    image = QImage(1280, 720, QImage.Format_RGB32)
    image.setDevicePixelRatio(2)
    rng = Random(29)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        _sky(p, rng, dusk)
        _shore(p, rng)
        _sea(p, rng, dusk)
    return image


def ripples(p, x, y, width, color="#99b1f6ff"):
    p.save()
    p.setBrush(Qt.NoBrush)
    for scale, angle in ((1, 7), (.8, 188), (.66, 17), (.47, 157)):
        r = width * scale
        p.setPen(outline(color, 1.4 if scale < .9 else .8))
        p.drawArc(QRectF(x - r, y - r * .16, r * 2, r * .32), angle * 16, 125 * 16)
    p.restore()


def bubble(p, x, y, r):
    p.setPen(outline("#bcf8ff", 1.3))
    p.setBrush(shade(y - r, y + r, "#2848cbff", "#bb8cdeff"))
    p.drawEllipse(QPointF(x, y), r, r)
    p.setPen(outline("#ffffff", 1.8))
    p.drawArc(QRectF(x - .72 * r, y - .72 * r, 1.44 * r, 1.44 * r), 102 * 16, 48 * 16)


def basin(p, rise):
    """A floating coopered tub. The water line at y=202 masks the surfacing whale."""
    p.save()
    p.translate(453, 202)
    glow(p, 0, 37, 107, "#e30c173b", 21)
    ripples(p, 0, 36, 104)
    hull = QPainterPath(QPointF(-80, -3))
    hull.cubicTo(-70, 43, -77, 43, 0, 46)
    hull.cubicTo(77, 43, 70, 43, 80, -3)
    p.fillPath(hull, shade(2, 46, "#ed9469", "#613352"))
    p.strokePath(hull, outline("#252346", 2))
    for i in range(-4, 5):
        x = i * 17
        p.setPen(outline("#a15e2d3e", 1.6))
        p.drawLine(QPointF(x, 7), QPointF(x * .88, 43 - i * i * .75))
    for y, w in ((-4, 80), (17, 74)):
        rim = QRectF(-w, y - 12, 2 * w, 30)
        p.setBrush(Qt.NoBrush)
        p.setPen(outline("#59274a", 6))
        p.drawArc(rim, 185 * 16, 170 * 16)
        p.setPen(outline("#ffbd72", 3))
        p.drawArc(rim, 185 * 16, 170 * 16)
    p.setPen(outline("#54335b", 2))
    p.setBrush(shade(-22, 11, "#ffd79a", "#ffebbc"))
    p.drawEllipse(QPointF(0, -5), 81, 18)
    p.setBrush(shade(-18, 9, "#225384", "#78e6ee"))
    p.drawEllipse(QPointF(0, -4), 75, 13)
    ripples(p, -2, -3, 55)
    if rise < 1:
        for x, y, r in ((-25, -21, 7), (-7, -40, 4), (12, -59, 12), (32, -36, 3)):
            bubble(p, x + 4 * sin(pi * rise), y - rise * 32, r * (1 - rise))
    p.restore()


def splash(p, x, y, phase, size=1.):
    if not 0 < phase < 1:
        return
    p.save()
    p.translate(x, y)
    p.scale(size, size)
    p.setOpacity(sin(pi * phase) ** .65)
    ripples(p, 0, 0, 51 + phase * 80, "#bbe3ffff")
    for side in (-1, 1):
        p.save()
        p.scale(side, 1)
        p.translate(41 + phase * 32, 0)
        height = (32 + 6 * side) * sin(pi * phase) * (1 - phase)
        foam = QPainterPath(QPointF(-20, 2))
        foam.quadTo(2, 0, 15, -height)
        foam.cubicTo(24, -height * 1.23, 12, -height * .25, 23, -height * .52)
        foam.quadTo(33, -height * .72, 27, -height * .22)
        foam.quadTo(35, 1, 42, 2)
        p.fillPath(foam, shade(-height, 3, "#e5ffffff", "#336beaff"))
        p.strokePath(foam, outline("#cbccfcff", 1.3))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ddf4ffff"))
        for i, (dx, h, r) in enumerate(((8, 37, 2), (23, 52, 3), (39, 25, 2.4),
                                         (47, 34, 1.6), (58, 11, 1.5))):
            t = min(1, phase * (1.1 + .15 * sin(i + side)))
            dy = (h + 9 * sin(3 * i + side)) * 4 * t * (1 - t)
            p.drawEllipse(QPointF(10 + dx * t, -dy), r, r * 1.39)
        p.restore()
    p.restore()

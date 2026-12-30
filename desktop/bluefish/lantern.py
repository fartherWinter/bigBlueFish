"""One paper lantern, shared by the journal, a desktop performance and the pier."""

from math import pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QRadialGradient

from .diving import paint_fish
from .painting import ease, outline, shade, sparkle, star
from .postcards import paint_hat

NAMES = {"star": "纸星", "hat": "纸帽", "partial": "小鱼", "complete": "小鱼"}


def paint_lantern(p, kind, lit=True):
    """Center at the origin, with the ring at y=-62 and tassel at y=63."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    if lit:
        glow = QRadialGradient(0, 0, 94)
        glow.setColorAt(0, QColor("#fff5b3"))
        glow.setColorAt(.52, QColor(255, 200, 96, 92))
        glow.setColorAt(1, QColor(255, 193, 88, 0))
        p.setBrush(glow)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(), 94, 94)
        for x, y, r in ((-54, -25, 7), (55, 19, 5), (38, -47, 4), (-36, 45, 4)):
            sparkle(p, x, y, r)
    rim = outline("#31395a", 3)
    p.setBrush(Qt.NoBrush)
    p.setPen(outline("#e2ac66", 4))
    p.drawEllipse(QPointF(0, -50), 12, 12)
    for dx in (-5, 0, 5):
        p.drawLine(0, 42, dx, 61)
    p.setBrush(QColor("#ff8e76"))
    p.setPen(rim)
    p.drawEllipse(QPointF(0, 49), 5, 5)
    glass = shade(-40, 40, "#fffce7", "#ffc373") if lit else shade(-40, 40, "#829abb", "#49628e")
    p.setBrush(glass)
    p.drawRoundedRect(QRectF(-44, -41, 88, 82), 32, 32)
    p.setBrush(QColor("#428795"))
    for top in (-45, 35):
        p.drawRoundedRect(QRectF(-29, top, 58, 10), 5, 5)
    p.setPen(outline("#ffedb8", 2))
    p.drawLine(-17, -40, 17, -40)
    p.drawLine(-17, 40, 17, 40)
    if not lit:
        p.setOpacity(.55 * p.opacity())
    if kind == "star":
        star(p, 0, 1, 29, -9)
    elif kind == "hat":
        p.translate(0, 8)
        p.scale(.58, .58)
        paint_hat(p)
    else:
        p.scale(.36, .36)
        p.translate(-100, -56)
        paint_fish(p, kind == "complete", awake=lit)
        if kind == "partial" and lit:
            sparkle(p, 169, 57, 14, "#f6a351")
    p.restore()


def paint_star_lamp(p, kind, frame):
    # The baked star leaves her palms at frame 108; follow a single spark out.
    if not 102 < frame < 162:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    appear = ease(frame, 108, 123) - ease(frame, 148, 162)
    if appear:
        p.save()
        p.setOpacity(appear)
        p.translate(504, 229 + 15 * (1 - appear) + 4 * sin((frame - 123) / 7))
        p.rotate(6 * sin((frame - 123) / 6))
        size = .92 + .08 * sin(pi * ease(frame, 123, 136))
        p.scale(size, size)
        paint_lantern(p, kind, lit=frame >= 123)
        p.restore()
    for delay in (6, 3, 0):
        t = ease(frame - delay, 102, 124)
        x, y = 389 + 115 * t, 211 + 18 * t + 42 * sin(pi * t)
        sparkle(p, x, y, (14 - 1.5 * delay) * sin(pi * t))
    p.restore()

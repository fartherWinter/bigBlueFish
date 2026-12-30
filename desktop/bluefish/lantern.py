"""One paper lantern, shared by the journal, a desktop performance and the pier."""

from math import pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath

from .diving import paint_fish
from .harbor import glint, glow
from .painting import ease, outline, shade, sparkle, star
from .postcards import paint_hat

NAMES = {"star": "纸星", "hat": "纸帽", "partial": "小鱼", "complete": "小鱼"}


def paint_lantern(p, kind, lit=True):
    """Center at the origin, with the ring at y=-62 and tassel at y=63."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    if lit:
        glow(p, 0, 0, 98, "#aaff9936")
        glow(p, 0, 0, 70, "#d4ffde76")
        for x, y, r in ((-54, -25, 6), (55, 19, 4), (38, -47, 4), (-36, 45, 3)):
            glint(p, x, y, r)
    rim = outline("#292747", 2)
    p.setBrush(Qt.NoBrush)
    p.setPen(outline("#ffcb7e", 2.8))
    p.drawEllipse(QPointF(0, -52), 9, 10)
    for dx in range(-4, 5, 2):
        p.setPen(outline("#ed674a" if dx else "#ffcd83", 2.4))
        p.drawLine(0, 46, dx, 64 - abs(dx))
    p.setBrush(QColor("#ffbf62"))
    p.setPen(rim)
    p.drawEllipse(QPointF(0, 49), 4, 4)
    paper = shade(-41, 41, "#ffaf54", "#f18140") if lit else shade(-41, 41, "#8aaace", "#36517e")
    paper.setColorAt(.44, QColor("#fff9d9" if lit else "#a6cbe4"))
    p.setBrush(paper)
    p.setPen(outline("#ffe18d" if lit else "#c1e4f7", 1.6))
    p.drawRoundedRect(QRectF(-46, -40, 92, 80), 35, 35)
    for side in (-1, 1):
        for x in (28, 40):
            rib = QPainterPath(QPointF(side * 17, -37))
            rib.cubicTo(side * x * 1.3, -24, side * x * 1.3, 24, side * 17, 37)
            p.strokePath(rib, outline("#77974b28" if lit else "#55304365", 1.4))
    for top in (-46, 36):
        p.setPen(rim)
        p.setBrush(shade(top, top + 10, "#3e6679", "#142743"))
        p.drawRoundedRect(QRectF(-24, top, 48, 10), 3, 3)
        p.setPen(outline("#f5bd71", 1.4))
        p.drawLine(-22, top + 5, 22, top + 5)
        for x in (-16, 0, 16):
            glint(p, x, top + 5, 4)
    if not lit:
        p.setOpacity(.55 * p.opacity())
    else:
        glow(p, 0, 0, 41, "#fffefbd8")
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

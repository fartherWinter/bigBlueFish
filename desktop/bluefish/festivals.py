"""Offline festival scenes. Coordinates are in the original 640 by 360 frame."""

from contextlib import nullcontext
from math import cos, pi, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath

from .actions import (
    COUPLETS,
    DRAGON,
    DUMPLING,
    IDLE,
    LANTERN,
    LOOK,
    RABBIT,
    SHY,
    SPIN,
    STOCKING,
    WAVE,
)
from .painting import DANCE, arc, ease, hold, outline, pose, shade, sparkle

INK = "#69394d"
GOLD = "#ffcf63"
CREAM = "#fff5cf"
RED = "#d53247"


def line(p, a, b, color, width):
    p.setPen(outline(color, width))
    p.drawLine(QPointF(*a), QPointF(*b))


def oval(p, x, y, w, h, fill, edge=INK, width=3):
    p.setPen(outline(edge, width) if edge else Qt.NoPen)
    p.setBrush(QColor(fill) if isinstance(fill, str) else fill)
    p.drawEllipse(QPointF(x, y), w, h)


def paint(p, path, fill, edge=INK, width=3):
    p.fillPath(path, QColor(fill) if isinstance(fill, str) else fill)
    p.strokePath(path, outline(edge, width))


def burst(p, x, y, radius, u, count=8):
    if not 0 < u < 1:
        return
    for i in range(count):
        a = tau * i / count + .31
        r = radius * (.42 + .58 * u) * (1 - .16 * (i % 2))
        sparkle(p, x + r * cos(a), y + r * .64 * sin(a) - 18 * u,
                (10 + i % 3 * 3) * sin(pi * u), GOLD if i % 2 else "#ff9d72")


def fish_lamp(p, t, facing):
    # Project one lamp through the turn. The far eye comes into view while
    # the tail passes behind the round paper body.
    profile = abs(facing)
    p.save()
    p.scale(facing, 1)
    p.translate(-33, 0)
    p.rotate((13 + 14 * arc(t, 36, 116)) * sin(t / 3.8))
    fin = QPainterPath(QPointF(6, 0))
    fin.cubicTo(-9, -22, -24, -27, -43, -27)
    fin.quadTo(-40, -9, -27, 0)
    fin.quadTo(-43, 13, -43, 30)
    fin.quadTo(-12, 27, 6, 0)
    paint(p, fin, shade(-22, 20, "#ffa540", RED))
    for side in (-1, 1):
        line(p, (-9, 0), (-34, side * 19), GOLD, 3)
    p.restore()
    p.save()
    p.scale(.72 + .28 * profile, 1)
    crest = QPainterPath(QPointF(-33, -12))
    crest.quadTo(-33, -49, 2, -40)
    crest.quadTo(12, -40, 19, -19)
    paint(p, crest, RED)
    oval(p, 2, 0, 48, 34, shade(-31, 30, "#ff7243", "#d01f3f"))
    oval(p, 3, 5, 43, 25, shade(-17, 27, "#ff9a33", "#ffec8d"), "#f37a32", 1.5)
    oval(p, -4, 8, 24 + 3 * sin(t / 4), 17, "#5cfff6ad", None)
    for i in (-27, -13, 1, 14):
        rib = QPainterPath(QPointF(i, -29 + abs(i) * .2))
        rib.quadTo(i - 15 * facing, 0, i, 29 - abs(i) * .2)
        p.strokePath(rib, outline("#fff395", 2.6))
    line(p, (-19, -27), (-7, -30), "#fffad2", 3)
    oval(p, -24, -24, 2, 2, "#fffad2", None)
    for side in (-1, 1):
        eye = 1 - ease(-side * facing, .04, .68)
        if not eye:
            continue
        ex = 11 * facing + side * 17
        p.save()
        p.translate(ex, -3)
        p.scale(eye, eye)
        oval(p, 0, 0, 12, 13, CREAM, "#ac3430", 2.5)
        oval(p, 3 * facing, -1, 7, 8, "#36334a", None)
        oval(p, 3 * facing + 2, -5, 2.6, 2.6, "white", None)
        oval(p, 0, 16, 7, 3, "#f36952", None)
        p.restore()
    oval(p, 49 * facing, 6, 6, 4, RED, INK, 2)
    p.restore()
    p.save()
    p.translate(0, 32)
    p.rotate(14 * sin((t - 3) / 5) - 21 * arc(t, 49, 81) + 25 * arc(t, 82, 120))
    for x in (-5, 0, 5):
        line(p, (0, 2), (x + 4 * sin((t - 5) / 4), 25 - abs(x) / 2), RED, 4)
    oval(p, 0, 5, 6, 6, GOLD, INK, 2)
    p.restore()


def lantern(p, sources, t):
    lift = ease(t, 4, 25)
    launch = ease(t, 34, 52)
    cross = ease(t, 49, 82)
    home = ease(t, 83, 121)
    catch = ease(t, 112, 123)
    finish = ease(t, 145, 162)
    x = 320 - 48 * lift + 80 * ease(t, 47, 76) - 32 * ease(t, 83, 115)
    y = 330 - 18 * arc(t, 49, 78) - 11 * arc(t, 85, 108)
    swing = sin((t - 12) / 5) * (lift - launch)
    cradle = 6 * sin((t - 121) / 5) * (catch - finish)
    fx = 320 + 116 * lift + 12 * swing + 59 * launch - 366 * cross + 191 * home + cradle
    fy = 225 + 5 * swing - 75 * launch - 77 * sin(pi * cross) + 95 * home + 9 * arc(t, 121, 131)
    scale = lift * (1 - finish) * (.89 - .19 * sin(pi * cross) + .13 * sin(pi * home) - .20 * catch)
    behind = 54 <= t <= 80
    if not behind:
        body = lantern_pose(p, sources, t, x, y)
    if t < 42:
        reach = lift - ease(t, 35, 42)
        grip = (x + 42 + 12 * reach, 266 - 38 * reach - 6 * swing)
        tip = (grip[0] + 110 * reach, grip[1] - 84 * reach)
        if t < 34:
            fx = tip[0] + 12 * swing
            fy = tip[1] + 81 * lift + 11 * swing
        with hold(p, sources, body, ((x - 53, 266 - 8 * reach), grip), .91, fist=True):
            if reach:
                line(p, grip, tip, INK, 7 * reach)
                line(p, grip, tip, "#e3a457", 3 * reach)
                thread = 1 - ease(t, 34, 40)
                if thread:
                    line(p, tip, (tip[0] + (fx - tip[0]) * thread,
                                  tip[1] + (fy - 32 * scale - tip[1]) * thread), "#a53b36", 2.5 * reach)
    angle = 8 * sin(t / 5) - 13 * sin(tau * cross) + 9 * sin(tau * home)
    if t >= 104:
        hug = ease(t, 108, 121) - ease(t, 147, 163)
        palms = [(315 + side * 50 + hug * (fx - 315 - side * 19),
                  265 + hug * (fy - 251 + side * 31 * sin(angle * pi / 180)))
                 for side in (-1, 1)]
        with hold(p, sources, body, palms, .93, bend=8 * hug):
            if scale > 0:
                p.translate(fx, fy)
                p.rotate(angle)
                p.scale(scale, scale)
                fish_lamp(p, t, 1)
    elif scale > 0:
        p.save()
        p.translate(fx, fy)
        p.rotate(angle)
        facing = 1 - 2 * ease(t, 41, 54) + 2 * ease(t, 76, 89)
        p.scale(scale, scale)
        fish_lamp(p, t, facing)
        p.restore()
    if behind:
        lantern_pose(p, sources, t, x, y)
    burst(p, fx, fy, 86, ease(t, 35, 55))
    burst(p, 320, 221, 151, ease(t, 115, 149))


def lantern_pose(p, sources, t, x, y):
    if t < 42:
        return pose(p, sources, IDLE, 1 + t, x, y, tilt=4 * arc(t, 4, 37), free_arms=True)
    elif t < 104:
        # Source poses 40, 55, 68 and 80 look right, back, left and front.
        frame = 1 + 31 * ease(t, 42, 50) + 48 * ease(t, 45, 96)
        return pose(p, sources, SPIN, frame, x, y, tilt=-4 * sin(t / 5) * arc(t, 46, 104),
                    squash=.045 * arc(t, 38, 49))
    else:
        frame = 1 + 44 * ease(t, 104, 130) - 44 * ease(t, 142, 164)
        return pose(p, sources, DANCE, frame, x, y, tilt=2 * sin(t / 5) * arc(t, 104, 164),
                    squash=.045 * arc(t, 120, 130), free_arms=True)


def stocking_body(p, t):
    sock = QPainterPath(QPointF(-91, -6))
    sock.lineTo(-80, 60)
    sock.cubicTo(-108, 60, -127, 40, -156, 56)
    sock.cubicTo(-219, 93, -169, 161, -71, 158)
    sock.cubicTo(93, 159, 101, 119, 90, -6)
    sock.closeSubpath()
    paint(p, sock, shade(25, 159, "#fb5361", "#ab1c42"), "#622940", 5)
    p.save()
    p.setClipPath(sock)
    oval(p, -192, 119, 63, 74, "#fff3d7", GOLD)
    oval(p, 107, 149, 75, 62, "#fff3d7", GOLD)
    for cx, cy, rx, ry, start in ((-192, 119, 70, 81, -34), (107, 149, 82, 69, 105)):
        p.setBrush(Qt.NoBrush)
        p.setPen(outline("#ffbfa1", 2.5))
        for a in range(start, start + 90, 10):
            p.drawArc(QRectF(cx - rx, cy - ry, rx * 2, ry * 2), a * 16, 5 * 16)
    seam = QPainterPath(QPointF(-73, 35))
    seam.quadTo(0, 50, 99, 30)
    p.strokePath(seam, outline("#52731b3d", 17))
    for y in (37, 44):
        line(p, (-111, y), (110, y), GOLD, 3)
    for side in (-1, 1):
        for i in range(3):
            oval(p, -18 + side * (49 + 8 * (i % 2)), 69 + 20 * i, 2.6, 2.6, "#ffdaac", None)
    p.restore()
    p.save()
    p.translate(-17, 91)
    p.rotate(5 * sin(t / 5))
    for _ in range(6):
        line(p, (0, 0), (0, -33), CREAM, 5)
        for i in (-1, 1):
            line(p, (0, -18), (i * 10, -26), CREAM, 4)
        p.rotate(60)
    p.restore()
    cuff = QPainterPath(QPointF(-101, -20))
    cuff.quadTo(0, 6, 101, -20)
    cuff.lineTo(101, 7)
    for i in range(5):
        cuff.quadTo(81 - 40 * i, 35 + (i % 2) * 8, 61 - 40 * i, 16)
    cuff.closeSubpath()
    paint(p, cuff, shade(-15, 24, "#fffef4", "#e6dbdf"), "#654259", 4)
    for side in (-1, 1):
        oval(p, 66 + side * 11, -4, 15, 8, "#398d68", "#275464", 2)
    for i, j in ((60, -6), (72, -8), (67, 2)):
        oval(p, i, j, 7, 7, RED, INK, 2)


def present(p, scale):
    p.save()
    p.scale(scale, scale)
    p.setPen(outline(INK, 3))
    p.setBrush(shade(-20, 28, "#6adbb5", "#1c877c"))
    p.drawRoundedRect(QRectF(-39, -18, 78, 51), 6, 6)
    p.setBrush(shade(-25, -7, "#a8f2c3", "#3cb992"))
    p.drawRoundedRect(QRectF(-44, -25, 88, 18), 5, 5)
    line(p, (0, -23), (0, 30), GOLD, 14)
    line(p, (-4, -21), (-4, 28), CREAM, 2.5)
    line(p, (-35, -20), (-19, -20), "#dfffdc", 3)
    for side in (-1, 1):
        oval(p, 13 * side, -32, 14, 9, RED, INK, 2.5)
        oval(p, 13 * side, -32, 7, 4, "#ffaf72", None)
    oval(p, 0, -28, 8, 8, GOLD, INK, 2.5)
    p.restore()


def stocking(p, sources, t):
    enter = ease(t, 5, 28)
    tip = ease(t, 33, 62)
    dive = ease(t, 48, 67)
    pop = ease(t, 98, 119)
    land = ease(t, 119, 138)
    leave = ease(t, 144, 162)
    wiggle = sin(pi * ease(t, 59, 99)) * sin(t * .65)
    squeeze = .095 * arc(t, 53, 68) + .12 * arc(t, 91, 104) - .055 * arc(t, 104, 114)
    cx = 472 - 144 * ease(t, 24, 62) + 7 * wiggle
    base = enter * (1 - ease(t, 103, 134))
    s = base * (1 - squeeze - .035 * wiggle)
    w = base * (1 + .7 * squeeze + .065 * wiggle)
    cy = 337 - 155 * s - 14 * arc(t, 99, 118)
    if s:
        oval(p, cx, cy - 15 * s, w * 102, 24 * s, "#642842", "#fff3dc", 6 * s)
    if t < 67:
        p.save()
        if t >= 44:
            p.setClipRect(QRectF(0, 0, 640, cy + 150 * (1 - ease(t, 44, 53))))
        x = 320 - 106 * enter + 115 * tip
        y = 330 - 197 * tip - 52 * sin(pi * tip) + 86 * dive
        peek = arc(t, 19, 33)
        pose(p, sources, LOOK, 1 + 24 * ease(t, 5, 34), x, y,
             1 - .49 * tip, 14 * enter + 6 * peek + 166 * tip, squash=.045 * peek)
        p.restore()
    if 56 < t < 101:
        for side in (-1, 1):
            kick = sin(t * .65 + side * pi / 2)
            p.save()
            p.translate(cx + side * 22, cy - 3)
            p.rotate(side * (21 + 19 * kick) - 9 * wiggle)
            legs = ease(t, 56, 67) - ease(t, 91, 101)
            p.scale(legs, legs * (1 + .16 * kick))
            line(p, (0, 0), (0, -62), "#38304e", 24)
            line(p, (0, -2), (0, -60), "#f9e9e1", 17)
            for y in (-25, -36, -47):
                line(p, (-8, y), (8, y), "#7884ba", 5)
            p.translate(0, -63)
            p.rotate(10 * kick)
            p.scale(side, 1)
            shoe = QPainterPath(QPointF(-11, 6))
            shoe.quadTo(-19, -14, -6, -15)
            shoe.cubicTo(7, -15, 29, -15, 21, 2)
            shoe.quadTo(18, 8, -11, 6)
            paint(p, shoe, shade(-15, 6, "#56577c", "#202244"), "#211e40", 3)
            line(p, (-8, -11), (14, -11), "#9fa7ce", 2)
            oval(p, 1, 2, 3.7, 3.2, GOLD, "#392749", 1.4)
            p.restore()
    if t >= 99:
        y = 452 - 181 * pop + 59 * land - 8 * arc(t, 144, 152)
        size = .74 + .10 * pop + .16 * land
        p.save()
        if s:
            p.setClipRect(QRectF(0, 0, 640, cy - 4 * s))
        p.translate(320, y)
        p.rotate(7 * sin(pi * land) - 5 * sin(pi * pop))
        p.scale(size, size)
        impact = .095 * arc(t, 138, 144) - .035 * arc(t, 144, 152)
        body = pose(p, sources, DANCE, 1 + 44 * pop - 44 * leave, 0, 0, squash=impact, free_arms=True)
        lift = 7 * arc(t, 114, 125) + 84 * impact
        angle = 8 * sin((t - 117) / 4) * (1 - land)
        release = ease(t, 150, 163)
        spread = 39 * (1 - leave) + 49 * release
        palms = [(-4 + side * spread,
                  -70 + lift + 6 * release + side * spread * sin(angle * pi / 180))
                 for side in (-1, 1)]
        with hold(p, sources, body, palms, .94, bend=10):
            p.translate(-4, -78 + lift)
            p.rotate(angle)
            present(p, 1 - leave)
        if leave < 1:
            p.translate(48, -234 * (1 - impact))
            p.scale(1 - leave, 1 - leave)
            p.rotate(29 * sin((t - 119) / 3) * (1 - .7 * leave))
            oval(p, 0, -9, 7, 8, RED, INK, 2)
            oval(p, 0, 14, 5, 6, GOLD, INK, 2)
            oval(p, 0, 1, 14, 13, shade(-9, 11, "#fff16c", "#fa9228"))
            line(p, (-13, 9), (13, 9), INK, 3)
            sparkle(p, -6, -4, 5, "white")
        p.restore()
    if s:
        p.save()
        p.translate(cx, cy)
        p.scale(w, s)
        stocking_body(p, t)
        p.restore()
    burst(p, 320, 153, 190, ease(t, 99, 139), 12)


def scroll(p, x, y, length, tilt, glyphs):
    if length <= 0:
        return
    p.save()
    p.translate(x, y)
    p.rotate(tilt)
    height = 226 * length
    p.setPen(outline(INK, 4))
    p.setBrush(shade(0, height, "#ff5144", "#be153c"))
    p.drawRoundedRect(QRectF(-33, 0, 66, height), 4, 4)
    p.setPen(outline(GOLD, 2))
    p.setBrush(Qt.NoBrush)
    p.drawRect(QRectF(-27, 5, 54, max(0, height - 10)))
    p.save()
    p.setClipRect(QRectF(-27, 0, 54, height))
    for row, glyph in enumerate(glyphs):
        for stroke in glyph:
            path = QPainterPath()
            for j, (a, b) in enumerate(zip(stroke[::2], stroke[1::2])):
                point = QPointF(a * 4.3 - 19, b * 4.3 + 13 + row * 53)
                if j:
                    path.lineTo(point)
                else:
                    path.moveTo(point)
            p.strokePath(path, outline(CREAM, 4))
    p.restore()
    for cy in (0, height):
        line(p, (-37, cy), (37, cy), INK, 10)
        line(p, (-36, cy), (36, cy), GOLD, 6)
    p.restore()


# Hand-lettered 春回大地 / 年年有余, on a 10 x 10 brush grid.
SPRING = (
    ((1, 1, 8, 1), (2, 2.6, 7, 2.6), (0, 4, 9, 4), (5, 0, 3, 4, 0, 6.5),
     (6, 4, 9, 6.5), (2.5, 9, 2.5, 5.5, 6.5, 5.5, 6.5, 9, 2.5, 9), (3, 7, 6, 7)),
    ((.5, 9, .5, 0, 8.5, 0, 8.5, 9, .5, 9), (3, 6, 3, 3, 6, 3, 6, 6, 3, 6)),
    ((.5, 3, 8.5, 3), (4.5, 0, 4.5, 3, 3, 7, 0, 9), (5, 3, 6, 6, 9, 9)),
    ((0, 3, 3, 3), (1.5, 0, 1.5, 7), (0, 8, 3, 6.5), (3, 5, 8.5, 2, 8.5, 5, 8, 5.5),
     (4, 1, 4, 8, 5, 9, 8, 9, 9, 7.5), (6.3, 0, 6.3, 7)),
)
YEAR = ((2, 0, 0, 3), (2, 1, 8, 1), (2, 6, 2, 3.5, 8, 3.5), (0, 6, 9, 6), (5, 1, 5, 9))
BOUNTY = (
    YEAR, YEAR,
    ((0, 1.5, 9, 1.5), (4, 0, 2, 4, 0, 6), (2.5, 9, 2.5, 3.5, 7.5, 3.5, 7.5, 9, 6, 9),
     (3, 5.3, 7, 5.3), (3, 7.2, 7, 7.2)),
    ((0, 3.5, 4.5, 0, 9, 3.5), (2.5, 3.5, 6.5, 3.5), (1, 5.5, 8, 5.5),
     (4.5, 3.5, 4.5, 9, 3.5, 9), (2.5, 7, .5, 8.5), (6.5, 7, 8.5, 8.5)),
)


def couplets(p, sources, t):
    raise_arms = ease(t, 0, 28) - ease(t, 36, 54)
    inspect = ease(t, 53, 68) - ease(t, 68, 80)
    jump = arc(t, 78, 111)
    reach = ease(t, 78, 94) - ease(t, 103, 124)
    x = 320 + 84 * raise_arms - 34 * inspect + 94 * reach
    y = 330 - 13 * raise_arms - 54 * jump
    present = ease(t, 3, 23) - ease(t, 142, 162)
    if present > 0:
        p.save()
        p.setOpacity(present)
        scroll(p, 149, 62, present, 0, BOUNTY)
        skew = (ease(t, 27, 41) - ease(t, 90, 100)) * (1 + .08 * sin(t / 4))
        skew -= .22 * sin(pi * ease(t, 100, 109))
        scroll(p, 491, 62, ease(t, 17, 36) - ease(t, 142, 162), 14 * skew, SPRING)
        p.restore()
    if t < 55:
        pose(p, sources, WAVE, 1 + 74 * raise_arms, x, y, tilt=6 * raise_arms)
    elif t < 78:
        pose(p, sources, LOOK, 1 + 23 * inspect, x, y, tilt=-8 * inspect,
             squash=.075 * arc(t, 70, 78))
        for i in range(3):
            sparkle(p, 399 + 17 * i, 115 - 19 * i, 10 * inspect, "#ff904c")
    elif t < 124:
        pose(p, sources, WAVE, 1 + 73 * reach, x, y, 1 - .11 * jump, 6 * reach,
             squash=.09 * arc(t, 111, 119))
    else:
        proud = ease(t, 124, 138) - ease(t, 149, 163)
        body = pose(p, sources, DANCE, 1 + 44 * proud, x, y, tilt=-3 * proud, free_arms=True)
        palms = [(315 - 4 * proud + side * (48 - 16 * proud), 266 - 13 * proud)
                 for side in (-1, 1)]
        with hold(p, sources, body, palms, .95, fist=True, bend=40 * proud):
            sparkle(p, 399, 176, 12 * arc(t, 132, 153))
    burst(p, 487, 120, 95, ease(t, 94, 122))


def boat(p, t):
    hull = QPainterPath(QPointF(-187, -81))
    hull.cubicTo(-112, -48, 104, -46, 181, -92)
    hull.quadTo(150, 4, 66, 0)
    hull.lineTo(-72, 0)
    hull.quadTo(-163, -3, -187, -81)
    paint(p, hull, shade(-76, 1, "#49cead", "#12617a"), "#243655", 5)
    p.save()
    p.setClipPath(hull)
    for i in range(3):
        for j in range(-4, 5):
            p.setBrush(Qt.NoBrush)
            p.setPen(outline("#93ecd2", 3))
            p.drawArc(QRectF(j * 38 - 18 - 19 * (i % 2), -76 + 20 * i, 36, 31), 180 * 16, 180 * 16)
    p.restore()
    rail = QPainterPath(QPointF(-185, -80))
    rail.cubicTo(-112, -47, 104, -45, 184, -91)
    p.strokePath(rail, outline(INK, 14))
    p.strokePath(rail, outline(GOLD, 9))
    p.save()
    p.translate(181, -105)
    p.rotate(5 * sin(t / 4))
    mane = QPainterPath(QPointF(7, 23))
    mane.cubicTo(-32, 61, -59, 17, -65, -18)
    mane.lineTo(-41, -12)
    mane.lineTo(-62, -55)
    mane.quadTo(-15, -46, 7, -17)
    paint(p, mane, shade(-43, 30, "#ffac42", RED))
    for x in (-20, 10):
        line(p, (x, -20), (x - 20, -58), INK, 12)
        line(p, (x, -20), (x - 20, -58), GOLD, 7)
    oval(p, 0, -5, 40, 36, "#45c2a6")
    oval(p, 29, 18, 35, 16, "#ffb749")
    oval(p, 35, 6, 34, 16, "#ffdb74")
    oval(p, 52, 2, 5, 4, INK, None)
    oval(p, -2, -10, 16, 17, CREAM)
    oval(p, 2, -8, 9, 11, "#293157", None)
    oval(p, 5, -13, 4, 4, "white", None)
    line(p, (-22, -31), (7, -23), INK, 8)
    line(p, (-22, -31), (7, -23), GOLD, 4)
    whisker = QPainterPath(QPointF(35, 18))
    whisker.cubicTo(4, 53, -29, 17, -45, 42)
    p.strokePath(whisker, outline(INK, 7))
    p.strokePath(whisker, outline(GOLD, 4))
    p.restore()


def _boat_drum(p, t, show):
    p.save()
    p.scale(show, show)
    boat(p, t)
    p.setPen(outline(INK, 4))
    p.setBrush(shade(-93, -34, "#fe6748", "#a41f49"))
    p.drawRoundedRect(QRectF(-61, -99, 104, 58), 14, 14)
    oval(p, -9, -97, 52, 14, "#ffe0a3")
    for i in range(7):
        oval(p, -51 + i * 14, -77 - (i - 3) ** 2 * .6, 3, 3, GOLD, None)
    line(p, (-53, -51), (35, -51), GOLD, 4)
    p.restore()


def _drum_grip(side, stroke, ready, airborne, rest, shoulder):
    # At contact the 33 px shaft puts the bottom of the head on the drum skin.
    # Open the elbow first, then lift the wrist once the tip clears the cheek.
    open_arm = ease(stroke, 0, .42)
    center = -9 + (shoulder.x() + 9) * open_arm
    spread = 53 + 12 * open_arm - 10 * ease(stroke, .68, 1) + 6 * airborne
    height = -117 - 15 * ease(stroke, .55, 1)
    height += (shoulder.y() - 10 - height) * airborne
    angle = -.33 + 2.16 * stroke + .42 * airborne
    x = rest[0] + (center + side * spread - rest[0]) * ready
    y = rest[1] + (height - rest[1]) * ready
    return (x, y), (x - side * 33 * cos(angle) * ready, y - 33 * sin(angle) * ready)


def dragon_boat(p, sources, t):
    show = ease(t, 2, 24) - ease(t, 137, 165)
    beat = max(0, min(1, (t - 23) / 79))
    phase = tau * (2 * beat + 3 * beat ** 2)
    jump = arc(t, 100, 127)
    crest = sin(pi * ease(t, 87, 111))
    x = 320 + show * (-18 + 15 * sin(t / 8))
    y = 330 - show * (7 + 5 * sin(t / 4)) - 22 * crest
    p.save()
    p.translate(x, y)
    p.rotate(-6 * crest + 3 * sin(t / 8) * show)
    if show:
        oval(p, 0, 1, 218 * show, 11 * show, "#6cd7f2", "#3b83bd", 2)
    size = 1 - .24 * show
    airborne = ease(t, 101, 109) - ease(t, 120, 131)
    seat = (-51 + 18 * airborne + 3 * cos(phase * 2)) * show - 51 * jump
    if t < 101:
        body = pose(p, sources, IDLE, 1 + t * .53, -10 * show, seat, size,
                    4 * sin(phase), free_arms=True)
    else:
        surprise = 52 * ease(t, 101, 115) + 186 * ease(t, 125, 164)
        body = pose(p, sources, "被吓一跳", 1 + surprise, -10 * show, seat,
                    size, -5 * jump, squash=.09 * arc(t, 127, 135), free_arms=t < 144)
    close = ease(t, 132, 144)
    ready = ease(t, 11, 23) - close
    grips = []
    if t < 144:
        to_boat, _ = p.worldTransform().inverted()
        shoulder = to_boat.map(body.map(QPointF(315, 226)))
        # Release both sticks after the final beat, including during landing.
        playing = 1 - ease(t, 101, 108)
        for side in (-1, 1):
            stroke = 1 - (1 - side * cos(phase)) * .5 * playing
            rest = (-5 - 7 * show + side * (49 * size - 29 * close), seat - 66 * size - 29 * close)
            palm, tip = _drum_grip(side, stroke, ready, airborne, rest, shoulder)
            grips.append((palm, tip, stroke))
    # Sleeves go behind the rim; the sticks and gripping fingers stay in front.
    palms = [palm for palm, _, _ in grips]
    with hold(p, sources, body, palms, size, fist=True, bend=12) if palms else nullcontext():
        if show:
            _boat_drum(p, t, show)
        if ready:
            for side, (palm, tip, stroke) in zip((-1, 1), grips):
                line(p, palm, tip, INK, 8 * ready)
                line(p, palm, tip, "#ffc16c", 4 * ready)
                oval(p, *tip, 9 * ready, 9 * ready, RED, INK, 2 * ready)
                oval(p, tip[0] - 2, tip[1] - 3, 3 * ready, 2 * ready, "#ffab82", None)
                if 23 <= t <= 101:
                    sparkle(p, tip[0] + side * 13, -103, 10 * max(0, 1 - 12 * stroke))
    if show:
        for i in range(12):
            u = (t / 16 + i / 12) % 1
            side = (-1) ** i
            dx = side * (146 + 91 * u)
            dy = -12 - (25 + i % 3 * 17 + 66 * crest) * sin(pi * u)
            r = show * sin(pi * u) * (7 + 6 * crest)
            oval(p, dx * show, dy, r, r * 1.35, "#74daff", "#eafcff", 2 * show)
    p.restore()


def moon(p, x, y, r, smiling=False):
    oval(p, x, y, r, r, shade(y - r, y + r, "#fffac8", "#ffc75b"), "#d18644", 3)
    oval(p, x - .54 * r, y - .45 * r, .18 * r, .17 * r, "#ffdc86", None)
    oval(p, x - .18 * r, y - .70 * r, .09 * r, .09 * r, "#ffdc86", None)
    if smiling:
        for side in (-1, 1):
            oval(p, x + side * .4 * r, y, 2.5, 4, INK, None)
            oval(p, x + side * .6 * r, y + 7, 4, 2.5, "#ff8a65", None)
        p.setPen(outline(INK, 2))
        p.drawArc(QRectF(x - 4, y + 1, 8, 7), 180 * 16, 180 * 16)


def moon_mortar(p, sources, t):
    show = ease(t, 1, 22) - ease(t, 143, 166)
    beat = min(1, max(0, (t - 19) / 70))
    thump = .5 - .5 * cos(tau * (2 * beat + 3 * beat ** 2))
    toss = ease(t, 87, 128)
    height = 330 - 8 * thump - 12 * sin(pi * toss)
    size = 1 - .15 * show
    if show:
        moon(p, 385 + 10 * sin(t / 18), 149 + 6 * cos(t / 15), 125 * show)
        for i in range(7):
            a = 2.3 + i * .54 + .19 * sin(t / 20)
            sparkle(p, 349 + 188 * cos(a), 168 + 128 * sin(a), show * (11 + 5 * sin(t / 5 + i)))
    p.save()
    p.translate(320, height)
    p.scale(size, size)
    if show:
        for side in (-1, 1):
            p.save()
            p.translate(side * 46, -211)
            p.rotate(side * (21 + 6 * sin((t - 3) / 5) + 14 * thump - 9 * arc(t, 127, 138)))
            p.scale(show, show)
            oval(p, 0, -45, 19, 52, "#fff4f2", "#714464")
            oval(p, 0, -47, 10, 39, "#f7a3b9", None)
            p.restore()
    if t < 90:
        body = pose(p, sources, IDLE, 1 + t * .45, 0, 0, squash=.035 * (1 - thump) * show,
                    free_arms=True)
    elif t < 121:
        pose(p, sources, "被吓一跳", 1 + 49 * (ease(t, 90, 103) - ease(t, 110, 121)), 0, 0)
    else:
        body = pose(p, sources, DANCE, 1 + 44 * (ease(t, 121, 136) - ease(t, 148, 164)), 0, 0,
                    squash=.045 * arc(t, 128, 137), free_arms=True)
    p.restore()
    work = ease(t, 1, 22) - ease(t, 90, 111)
    grip_x = (8 - 17 * thump) * work
    grip_y = -66 - (7 + 21 * thump) * work
    if work:
        oval(p, 320, 330 - 57 * work, 58 * work, 14 * work, "#497f85", "#294858")
    if t < 90 or work:
        grip = nullcontext()
        if t < 90:
            palms = [(316 + grip_x + side * (48 - 38 * work), 330 + grip_y + side * 4 * work)
                     for side in (-1, 1)]
            grip = hold(p, sources, body, palms, size, bend=12)
        with grip:
            if work:
                start = (320, 330 - (47 + 20 * thump) * work)
                end = (320 + (8 - 34 * thump - 54 * ease(t, 90, 103)) * work,
                       330 - (94 + 21 * thump - 23 * ease(t, 90, 103)) * work)
                line(p, start, end, INK, 21 * work)
                line(p, start, end, "#e8aa62", 16 * work)
                line(p, (start[0] - 4 * work, start[1]), (end[0] - 4 * work, end[1]), CREAM, 2 * work)
    if work:
        p.save()
        p.translate(320, 330)
        p.scale(work, work)
        bowl = QPainterPath(QPointF(-58, -57))
        bowl.quadTo(0, -35, 58, -57)
        bowl.cubicTo(56, -24, 25, -20, 30, -5)
        bowl.lineTo(-30, -5)
        bowl.cubicTo(-25, -20, -56, -24, -58, -57)
        paint(p, bowl, shade(-53, -5, "#d1fff1", "#55a99d"), "#33536b", 4)
        line(p, (-29, -6), (29, -6), GOLD, 5)
        sparkle(p, 1, -29, 13)
        p.restore()
    if t > 87:
        r = 31 * ease(t, 87, 98) * show
        x = 320 + 135 * sin(pi * toss)
        y = 269 - 196 * sin(pi * toss) - 17 * toss + 8 * arc(t, 128, 137)
        grip = nullcontext()
        if t >= 121:
            catch = ease(t, 121, 129) - ease(t, 146, 164)
            palms = [(316 + 4 * catch + side * (49 - 20 * catch),
                      265 + (y - 259) * catch) for side in (-1, 1)]
            grip = hold(p, sources, body, palms, size, bend=10 * catch)
        with grip:
            if r:
                moon(p, x, y, r, r > 17)
    burst(p, 320, 225, 143, ease(t, 121, 151))


def dumpling(p, t, fold):
    if fold > 0:
        p.save()
        p.translate(-42, 3)
        p.rotate(16 * sin(t / 4))
        p.scale(fold, fold)
        tail = QPainterPath(QPointF(0, 0))
        tail.quadTo(-9, -22, -31, -23)
        tail.quadTo(-33, -7, -19, 0)
        tail.quadTo(-33, 10, -29, 23)
        tail.quadTo(-8, 21, 0, 0)
        paint(p, tail, shade(-17, 20, "#94ecf5", "#4897d5"), "#325378")
        line(p, (-11, 0), (-25, -15), "white", 2)
        p.restore()
    p.save()
    p.scale(1, .44 + .56 * fold)
    dough = QPainterPath(QPointF(-52, 13))
    dough.quadTo(-57, -9, -33, -19)
    for i in range(4):
        dough.quadTo(-26 + 17 * i, -45, -16 + 17 * i, -21)
    dough.quadTo(55, -14, 52, 13)
    dough.cubicTo(46, 36, -43, 36, -52, 13)
    paint(p, dough, shade(-19, 30, "#fffefa", "#ffdb9c"), "#925347", 3.5)
    if fold > 0:
        for side in (-1, 1):
            oval(p, side * 17, 1, 3.7, 5, "#443449", None)
            oval(p, side * 28, 9, 7, 3.5, "#ff9984", None)
        p.setPen(outline(INK, 2.5))
        p.drawArc(QRectF(-5, 1, 10, 10), 180 * 16, 180 * 16)
    p.restore()


def winter(p, sources, t):
    board = ease(t, 1, 20) - ease(t, 78, 110)
    roll = sin(t * .46) * sin(pi * ease(t, 17, 73))
    fold = ease(t, 49, 78)
    bounce = arc(t, 78, 99) + .58 * arc(t, 99, 117)
    squash = .18 * arc(t, 72, 78) + .23 * arc(t, 97, 102) + .13 * arc(t, 115, 121)
    offer = ease(t, 115, 134) - ease(t, 142, 164)
    finish = ease(t, 145, 165)
    if t < 78:
        body = pose(p, sources, IDLE, 1 + t * .52, 320 + 7 * roll, 330, 1 - .04 * board, roll * 2,
                    squash=.025 * abs(roll), free_arms=True)
    elif t < 118:
        pose(p, sources, SHY, 1 + 61 * (ease(t, 78, 95) - ease(t, 103, 118)), 320, 330,
             1 - .04 * board, tilt=-3 * bounce)
    else:
        body = pose(p, sources, DANCE, 1 + 45 * offer, 320, 330, 1 + .075 * offer, free_arms=True)
    if board > 0:
        p.save()
        p.translate(320, 296)
        p.scale(board, board)
        p.setPen(outline("#743f47", 4))
        p.setBrush(shade(-15, 24, "#ffda93", "#b76947"))
        p.drawRoundedRect(QRectF(-116, -18, 232, 46), 13, 13)
        p.setPen(outline("#b87348", 3))
        p.drawRoundedRect(QRectF(-116, -26, 232, 39), 13, 13)
        for i in range(9):
            oval(p, (-1) ** i * (58 + i * 5), -12 + 10 * sin(i * 4), 4, 2, CREAM, None)
        p.restore()
    size = (ease(t, 6, 25) - finish) * (.62 + .17 * fold + .43 * offer + .06 * roll)
    x = 320 + 10 * roll + 83 * arc(t, 78, 99) - 68 * arc(t, 99, 117)
    y = 267 - 16 * fold - 87 * bounce - 5 * roll - 6 * offer + 13 * squash
    grip = nullcontext()
    if t < 78 or t >= 118:
        grasp = ease(t, 6, 23) - finish
        spread = 48 + (43 * size - 48 - 4 * roll) * grasp
        palms = [(x - 4 * (1 - grasp) + side * spread, 265 + (y - 265 + 5 * fold) * grasp)
                 for side in (-1, 1)]
        grip = hold(p, sources, body, palms, .93 + .14 * offer, bend=11)
    with grip:
        if size > 0:
            p.save()
            p.translate(x, y)
            p.rotate(16 * arc(t, 78, 99) - 11 * arc(t, 99, 117) + 3 * roll)
            p.scale(size * (1 + .7 * squash), size * (1 - squash))
            dumpling(p, t, fold)
            p.restore()
    burst(p, 320, 239, 152, ease(t, 118, 151))


FESTIVAL_SCENES = {
    COUPLETS: couplets, LANTERN: lantern, DRAGON: dragon_boat,
    RABBIT: moon_mortar, DUMPLING: winter, STOCKING: stocking,
}

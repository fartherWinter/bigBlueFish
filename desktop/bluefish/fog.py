"""Act two: a lamp on the pier guides the whale through the fog."""

from math import pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPolygonF

from .diving import paint_fish
from .harbor import basin, bubble, glint, glow, harbor, ripples, splash
from .lantern import NAMES, paint_lantern
from .painting import ease, heart, outline, shade, star
from .whale import swim

LIGHT = QRectF(137, 49, 108, 133)
TRAIL = QRectF(169, 254, 247, 86)
GUIDE = {
    "star": "一颗纸星",
    "hat": "纸帽翻成的小船",
    "partial": "还没画完尾巴的小鱼",
    "complete": "珊瑚尾小鱼",
}
ENDING = {
    "star": "天上也亮起了一条小鲸鱼",
    "hat": "一船的灯火慢慢升上了天空",
    "partial": "月光给小鱼画了一条长长的尾巴",
    "complete": "整群小鱼都来送它了",
}


def fog_cue(stage):
    if stage.step == 0:
        return "深深：雾把回家的路藏起来了。帮我点亮这盏灯吧。", f"点亮{NAMES[stage.lamp]}灯"
    if stage.step == 1:
        if stage.knocked:
            return "咚……雾里亮起了一圈波纹。再敲一下？", "点水盆"
        hint = "，也可以敲两下水面" if stage.knows_knock else ""
        return f"水盆里冒泡泡了！点点水盆{hint}。", "点水盆"
    if stage.step == 2:
        reply = "它听懂暗号了！" if stage.used_knock else "小鲸鱼探出头了！"
        return f"{reply}点亮航线，让{GUIDE[stage.lamp]}带路。", "点亮航线"
    if stage.motion.currentValue() < 1:
        return "深深：再近一点……这里，灯还亮着呢。", "再演一次"
    return f"小鲸鱼到家了。深深：看，{ENDING[stage.lamp]}！", "再演一次"


def fog_recap(stage):
    action = "敲了两下水面，小鲸鱼听懂了暗号" if stage.used_knock else "点了点水盆，小鲸鱼探出了头"
    return (f"在《雾里那一盏》里，我点亮了{NAMES[stage.lamp]}灯，{action}。"
            f"{GUIDE[stage.lamp]}带它回到灯下，{ENDING[stage.lamp]}。")


def _mist(p, cleared):
    if cleared >= 1:
        return
    p.save()
    p.setOpacity(1 - cleared)
    for i in range(12):
        x = 50 * i + (1 if i > 5 else -1) * 180 * cleared
        y = 154 + 23 * sin(i * 1.7)
        glow(p, x, y, 220, "#96bad7fd", 49 + i % 4 * 8)
        glow(p, x + 45, 203 + 12 * sin(i), 169, "#99cae9ff", 22)
    p.restore()


def _pier(p, stage, light, home):
    p.save()
    wood = outline("#1e1b39", 2)
    for x in (16, 127):
        ripples(p, x + 11, 340, 55, "#9b7db6dc")
        p.setPen(wood)
        p.setBrush(shade(278, 348, "#32213b", "#161935"))
        p.drawRoundedRect(QRectF(x, 272, 22, 72), 4, 4)
        p.setPen(outline("#65506c", 2))
        for y in (300, 304, 308):
            p.drawLine(x, y, x + 21, y + 1)
    p.setPen(wood)
    p.setBrush(shade(234, 281, "#ca8160", "#523952"))
    p.drawRoundedRect(QRectF(-12, 268, 188, 21), 3, 3)
    for i in range(4):
        y = 234 + 10 * i
        end = 149 + 8 * i
        p.setBrush(shade(y, y + 12, "#d58d64", "#794658"))
        p.drawRoundedRect(QRectF(-10, y, end + 10, 11), 2, 2)
        p.setPen(outline("#81ffcd86", 1))
        p.drawLine(0, y + 1, end - 2, y + 1)
        p.drawLine(end - 34, y + 5, end - 12, y + 5)
        p.setPen(wood)
        p.drawPoint(end - 7, y + 5)
    p.setBrush(shade(0, 247, "#593750", "#382440"))
    p.drawRoundedRect(QRectF(10, -4, 19, 262), 4, 4)
    p.setPen(outline("#36233d", 13))
    p.drawLine(18, 86, 81, 26)
    p.setPen(outline("#9d6052", 2))
    p.drawLine(29, 77, 87, 21)
    p.drawLine(27, 0, 27, 251)
    p.setPen(wood)
    p.setBrush(shade(15, 31, "#ae735b", "#482c47"))
    p.drawRoundedRect(QRectF(-4, 15, 222, 15), 4, 4)
    for x in (19, 191):
        p.setPen(outline("#cf956b", 2))
        for d in (-6, -2, 2, 6):
            p.drawLine(x + d - 2, 14, x + d, 31)
    p.translate(191, 31)
    p.rotate(7 * sin(2 * pi * light) + 4 * sin(3 * pi * home))
    p.setPen(outline("#f6c686", 2))
    p.drawLine(0, 0, 0, 25)
    p.translate(0, 81)
    p.scale(.94, .94)
    if light < 1:
        paint_lantern(p, stage.lamp, False)
    if light:
        p.setOpacity(light)
        paint_lantern(p, stage.lamp)
    p.restore()
    glow(p, 81, 262, 72, "#c61e142d", 10)
    if light:
        p.save()
        p.setOpacity(light)
        glow(p, 151, 253, 108, "#96ffad67", 47)
        for i in range(21):
            x, y = 196 + 13 * sin(i * 1.27), 202 + 4 * i
            glow(p, x, y, 18 + 9 * sin(i), "#c0ffbf60", 2)
        p.restore()
    stage.paint_pet(p, 80, 265, .6)


def _tail_beat(t):
    # Lift to gather, drive down, then catch up with the head after the dive.
    return (.95 * ease(t, 0, .084) - 1.92 * ease(t, .084, .19)
            + 1.84 * ease(t, .21, .43) - 1.81 * ease(t, .46, .585)
            + 1.62 * ease(t, .585, .69) - .91 * ease(t, .69, .8))


def _whale(p, stage, rise, run):
    home = ease(run, .1, .76)
    drift = ease(home, .03, .66)
    if drift < 1:
        p.save()
        p.translate(196 * drift, 39 * drift)
        p.setOpacity(1 - drift)
        basin(p, rise)
        p.restore()
    if not rise:
        return
    gather = ease(run, 0, .084) - ease(run, .084, .2)
    lift = ease(run, .08, .30)
    dive = ease(run, .30, .56)
    recover = ease(run, .56, .69)
    settle = ease(run, .69, .82)
    x = 449 + 7 * gather - 166 * home
    y = (248 - 75 * rise - 21 * sin(pi * rise) + 15 * gather
         - 73 * lift + 185 * dive - 58 * recover + 11 * settle)
    pitch = (-8 * gather + 24 * ease(run, .073, .19) - 49 * ease(run, .2, .46)
             + 39 * ease(run, .47, .635) - 14 * ease(run, .64, .8))
    size = .57 + .25 * home
    stroke = ease(run, 0, .064) - ease(run, .68, .83)
    blink = max(1 - ease(rise, .42, .72),
                ease(run, .036, .065) - ease(run, .095, .139),
                ease(run, .415, .45) - ease(run, .56, .62))
    joy = (sin(pi * rise) + ease(run, .13, .23) - ease(run, .34, .43)
           + ease(run, .59, .68) - ease(run, .81, .97))

    def swimmer():
        p.save()
        p.translate(x, y)
        p.rotate(pitch)
        p.scale(size * (1 + .08 * gather), size * (1 - .13 * gather))
        swim(p, stage.whale_seconds, stroke=stroke + 1 - rise,
             curl=_tail_beat(run) - (1 - rise), flick=_tail_beat(run - .036) - (1 - rise),
             paddle=-_tail_beat(run + .045), blink=blink, joy=joy)
        p.restore()

    p.save()
    if run < .24:
        p.setClipRect(QRectF(300, 0, 300, 202), Qt.IntersectClip)
    if run > .37:
        p.save()
        p.setOpacity(ease(run, .37, .46))
        glow(p, x, 283, 130, "#b4192550", 22)
        ripples(p, x, 275, 115, "#ade5fffa")
        p.restore()
        surface = QPainterPath(QPointF(150, 0))
        surface.lineTo(600, 0)
        surface.lineTo(600, 274)
        for i in range(9):
            crest = sin(2 * pi * stage.whale_seconds / 3 + i * 2.3)
            surface.quadTo(575 - 50 * i, 274 + 6 * crest, 550 - 50 * i, 274)
        surface.closeSubpath()
        p.save()
        depth = QPainterPath()
        depth.addRect(QRectF(150, 250, 450, 110))
        p.setClipPath(depth.subtracted(surface), Qt.IntersectClip)
        p.setOpacity(.34)
        swimmer()
        p.restore()
        p.setClipPath(surface, Qt.IntersectClip)
    swimmer()
    p.restore()
    if run > .42:
        p.save()
        p.setOpacity(ease(run, .42, .49))
        glow(p, x - 12, 274, 95, "#a678dcff", 9)
        p.setClipRect(QRectF(150, 272, 450, 32), Qt.IntersectClip)
        ripples(p, x - 8, 273, 98 + 6 * sin(2 * pi * stage.whale_seconds / 3))
        p.restore()
    splash(p, 453, 204, rise)
    splash(p, 453, 204, ease(run, .11, .32), .83)
    splash(p, 309, 275, ease(run, .44, .665), 1.1)
    splash(p, 387, 275, ease(run, .535, .7), .51)
    if stage.used_knock:
        p.save()
        p.setOpacity(rise * (1 - ease(run, .035, .14) + ease(run, .61, .79)))
        for i in range(2):
            wave = 2 * pi * stage.whale_seconds / 3 + i
            bx = x + size * (-56 + 34 * i + 7 * sin(wave))
            by = y - size * (101 + 25 * i + 9 * sin(wave + .8)) - 70 * gather
            bubble(p, bx, by, 14 * size)
            glint(p, bx, by, 9 * size)
        p.restore()


def _constellation(p, t):
    stars = ((253, 85), (265, 58), (291, 43), (324, 47), (362, 73), (381, 69),
             (368, 55), (364, 36), (395, 50), (420, 25), (415, 52), (398, 64),
             (379, 96), (337, 115), (295, 115), (266, 104), (253, 85))
    shape = QPainterPath(QPointF(*stars[0]))
    for i, point in enumerate(stars[1:]):
        if i / 16 >= t:
            break
        shape.lineTo(QPointF(*stars[i]) + (QPointF(*point) - QPointF(*stars[i])) * min(1, t * 16 - i))
    glow(p, 328, 72, 127, "#5771c8fe", 67)
    p.strokePath(shape, outline("#affff1ad", 1.2))
    if t > .96:
        p.fillPath(shape, shade(31, 113, "#2965bbff", "#776dddfd"))
        glint(p, 282, 80, 6)
        p.setPen(outline("#fff8c9", 1.6))
        p.drawArc(QRectF(275, 82, 15, 11), 218 * 16, 114 * 16)
    for i, (x, y) in enumerate(stars[:-1]):
        r = ease(t, i / 17, (i + 2) / 17)
        glow(p, x, y, 13, QColor(255, 196, 83, round(172 * r)))
        glint(p, x, y, (4 + i % 4) * r)


def _sky_lights(p, t):
    for i, (x, y, size) in enumerate(((343, 62, 1), (564, 28, .65), (230, 64, .42),
                                     (394, 136, .38), (287, 120, .59), (622, 76, .38),
                                     (422, 89, .55), (365, 158, .29), (531, 147, .27))):
        lift = ease(t, i * .042, .6 + i * .05)
        p.save()
        p.translate(x + sin(i + t * pi) * 9, y + (201 - y) * (1 - lift))
        p.rotate(9 * sin(i * 1.8 + t))
        p.scale(size, size)
        glow(p, 0, 0, 55, "#afff9d38")
        p.setPen(outline("#ffdaa3", 1))
        p.setBrush(shade(-18, 19, "#ff764d", "#ffef90"))
        p.drawRoundedRect(QRectF(-13, -18, 26, 35), 7, 8)
        p.fillRect(-7, 15, 14, 4, QColor("#ad493e"))
        p.setPen(outline("#ffb357", 1.6))
        for dx in (-8, 8):
            p.drawLine(dx, -15, dx, 13)
        glow(p, 0, 8, 20, "#fffdeb91")
        glint(p, 0, 8, 7)
        p.restore()


def paint_boat(p):
    p.setPen(Qt.NoPen)
    for color, points in (
        ("#ffe9cd", ((-38, -4), (0, -29), (37, -4))),
        ("#ffab94", ((0, -29), (9, 0), (37, -4))),
        ("#ff94aa", ((-46, -15), (0, 0), (43, -16), (28, 10), (-27, 10))),
        ("#ffdae1", ((-46, -15), (0, 0), (-27, 10))),
        ("#cb557d", ((43, -16), (5, 0), (28, 10))),
    ):
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF([QPointF(*xy) for xy in points]))
    glow(p, 0, -14, 32, "#eaffac36")
    glint(p, 0, -16, 11)
    heart(p, 1, 2, .56)


def _school(p, t):
    for i, (x, y, size, angle) in enumerate(((416, 309, .29, 8), (491, 282, .38, -19),
                                              (554, 233, .23, -27), (509, 334, .21, 6),
                                              (593, 291, .32, 13), (456, 235, .18, -11))):
        swim = ease(t, i * .065, .65 + i * .07)
        x += (680 - x) * (1 - swim)
        y -= 43 * sin(pi * swim)
        p.save()
        glow(p, x, y, 160 * size, "#7efda082", 87 * size)
        ripples(p, x, y + 48 * size, 123 * size)
        p.translate(x, y)
        p.rotate(angle + 22 * sin(2 * pi * swim))
        p.scale(size, size)
        p.translate(-100, -56)
        paint_fish(p, True, awake=True)
        p.restore()


def _tail(p, t):
    p.save()
    p.translate(239, 312)
    p.scale(t, 1)
    for side in (-1, 1):
        fin = QPainterPath(QPointF(0, 0))
        tip = (336, -64) if side < 0 else (204, 16)
        fin.cubicTo(57, 32 * side, 151, 1, *tip)
        fin.cubicTo(129, 22 + side * 18, 86, side * 54, 0, 0)
        trail = QLinearGradient(0, 0, tip[0], tip[1])
        trail.setColorAt(0, QColor("#fff8a8"))
        trail.setColorAt(.45, QColor("#cc6bfff4"))
        trail.setColorAt(1, QColor("#1582bfff"))
        p.fillPath(fin, trail)
        for i in range(24):
            point = fin.pointAtPercent(i / 24)
            glint(p, point.x(), point.y(), 1 + i % 4)
    p.restore()


def _guide(p, kind, run):
    travel = ease(run, 0, .68)
    end = ease(run, .54, 1)
    course = QPainterPath(QPointF(371, 276))
    course.cubicTo(335, 332, 250, 288, 210, 312)
    if run < .48:
        p.save()
        p.setOpacity(1 - ease(run, .38, .48))
        p.strokePath(course, outline("#98ffe3a2", 1))
        for i in range(15):
            point = course.pointAtPercent(i / 14)
            x, y = point.x(), point.y()
            glow(p, x, y, 13, "#beffb14f")
            glint(p, x, y, 6 if i % 3 == 0 else 3)
        p.restore()
    if end:
        p.save()
        p.setOpacity(end)
        {"star": _constellation, "hat": _sky_lights, "partial": _tail, "complete": _school}[kind](p, end)
        p.restore()
    point = course.pointAtPercent(travel)
    p.save()
    p.translate(point)
    p.rotate(8 * sin(6 * pi * travel))
    glow(p, 0, 4, 67, "#a6ffc05e", 36)
    ripples(p, 0, 14, 57, "#baffdc94")
    if kind == "hat":
        paint_boat(p)
    elif kind == "star":
        star(p, 0, 0, 23, -11)
    else:
        p.scale(.44, .44)
        p.translate(-100 if kind == "complete" else -76, -56)
        paint_fish(p, kind == "complete", awake=True)
        if kind == "partial":
            glint(p, 145, 56, 18)
    p.restore()


def paint_fog(p, stage):
    t = stage.motion.currentValue()
    light = ease(t, 0, .85) if stage.step == 1 else float(stage.step > 1)
    rise = ease(t, 0, .91) if stage.step == 2 else float(stage.step == 3)
    run = t if stage.step == 3 else 0
    home = ease(run, .09, .86)
    p.drawImage(0, 0, harbor())
    _mist(p, .24 * light + .76 * home)
    _pier(p, stage, light, home)
    _whale(p, stage, rise, run)
    if stage.step >= 2:
        _guide(p, stage.lamp, run)

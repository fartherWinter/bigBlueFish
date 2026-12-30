"""Act two: a lamp on the pier guides the whale through the fog."""

from math import pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QRadialGradient

from .diving import paint_fish
from .lantern import NAMES, paint_lantern
from .painting import ease, outline, shade, sparkle, star
from .postcards import paint_hat, paint_whale

LIGHT = QRectF(124, 46, 112, 147)
TRAIL = QRectF(142, 244, 252, 89)
GUIDE = {
    "star": "一颗纸星",
    "hat": "纸帽翻成的小船",
    "partial": "还没画完尾巴的小鱼",
    "complete": "珊瑚尾小鱼",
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
        return f"{reply}点亮这条航线，让{GUIDE[stage.lamp]}带路。", "点亮航线"
    if stage.motion.currentValue() < 1:
        return "深深：看，雾散了。沿着这些小星星游过来吧！", "再演一次"
    return "小鲸鱼到家了。深深：明天起雾的话，我还把灯留在这里。", "再演一次"


def fog_recap(stage):
    action = "敲了两下水面，小鲸鱼听懂了暗号" if stage.used_knock else "点了点水盆，小鲸鱼探出了头"
    return f"在《雾里那一盏》里，我点亮了{NAMES[stage.lamp]}灯，{action}。{GUIDE[stage.lamp]}带它穿过雾，回到了灯下。"


def _coast(p, light, home):
    p.fillRect(0, 0, 640, 210, shade(0, 210, "#132344", "#647dae"))
    for i in range(54):
        r = 1 + i % 3 * .48
        p.setBrush(QColor("#e1f4ff"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(17 + i * 149 % 610, 20 + i * 79 % 137), r, r)
    for x, y in ((78, 72), (253, 82), (345, 41), (490, 72), (577, 103)):
        sparkle(p, x, y, 5)
    halo = QRadialGradient(408, 86, 80)
    halo.setColorAt(0, QColor("#ffeac4"))
    halo.setColorAt(1, QColor(255, 240, 187, 0))
    p.setBrush(halo)
    p.drawEllipse(QPointF(408, 86), 80, 80)
    p.setBrush(QColor("#fff3c7"))
    p.drawEllipse(QPointF(408, 86), 34, 34)
    for x, y, w in ((-20, 161, 210), (260, 184, 160), (400, 168, 100), (533, 155, 180)):
        p.setBrush(QColor("#334979"))
        p.drawEllipse(QRectF(x, y, w, 106))
    p.fillRect(0, 205, 640, 155, shade(205, 360, "#418ca7", "#102e52"))
    for i in range(72):
        x, y = i * 157 % 626, 209 + i * 83 % 146
        p.setPen(outline("#6ba5be", 1.4))
        p.drawLine(x, y, x + 6 + i % 26, y)
    p.save()
    p.setOpacity(.93 - .33 * light - .6 * home)
    mist = QRadialGradient(0, 0, 1)
    mist.setColorAt(0, QColor(219, 242, 255, 188))
    mist.setColorAt(1, QColor(205, 229, 242, 0))
    for i in range(22):
        x = -33 + i * 37 + (65 * light + 70 * home) * (-1 if i < 6 else 1)
        y = 171 + 29 * sin(i * 1.7)
        p.save()
        p.translate(x, y)
        p.scale(141, 53 + i % 4 * 10)
        p.setPen(Qt.NoPen)
        p.setBrush(mist)
        p.drawEllipse(QPointF(), 1, 1)
        p.restore()
    p.restore()


def _pier(p, stage, light, home):
    wood = outline("#352e51", 3)
    p.setPen(wood)
    p.setBrush(shade(237, 344, "#af755e", "#533f5d"))
    for x in (19, 129):
        p.drawRoundedRect(QRectF(x, 235, 18, 109), 7, 7)
    p.setBrush(QColor("#ac6a56"))
    p.drawRoundedRect(QRectF(82, 26, 14, 220), 4, 4)
    p.drawRoundedRect(QRectF(58, 26, 148, 13), 6, 6)
    p.setBrush(shade(242, 266, "#f3b783", "#a96561"))
    p.drawRoundedRect(QRectF(-20, 240, 181, 24), 6, 6)
    p.setPen(outline("#ffcd8f", 3))
    p.drawLine(180, 40, 180, 69)
    p.save()
    p.translate(180, 65)
    p.rotate(8 * sin(pi * light) + 7 * sin(3 * pi * home))
    p.translate(0, 54)
    p.scale(.88, .88)
    paint_lantern(p, stage.lamp, light > .15)
    p.restore()
    if not stage.pet.isNull():
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(49, 41, 73, 110))
        p.drawEllipse(QPointF(69, 241), 36, 5)
        p.drawPixmap(QRectF(-80, 87, 297, 168), stage.pet, QRectF(stage.pet.rect()))
    if light:
        p.save()
        p.setOpacity(light)
        p.setPen(outline("#ffdb96", 2))
        for i in range(5):
            y = 211 + 6 * i
            p.drawLine(155 + 4 * i, y, 205 - 4 * i, y)
        p.restore()


def _water(p, stage, rise, home):
    p.setPen(outline("#323557", 3))
    p.setBrush(shade(182, 245, "#e0a484", "#a44d6c"))
    p.drawRoundedRect(QRectF(367, 187, 172, 55), 26, 26)
    p.setBrush(QColor("#fff1cc"))
    p.drawEllipse(QPointF(453, 190), 91, 19)
    p.setBrush(QColor("#559db6"))
    p.drawEllipse(QPointF(453, 192), 82, 14)
    p.setBrush(Qt.NoBrush)
    p.setPen(outline("#ffd7a2", 3))
    p.drawArc(QRectF(382, 195, 143, 34), 202 * 16, 136 * 16)
    if not rise:
        p.setPen(outline("#dcfcff", 2))
        p.setBrush(QColor(123, 228, 244, 120))
        for x, y, r in ((426, 173, 8), (440, 149, 5), (466, 146, 15)):
            p.drawEllipse(QPointF(x, y), r, r)
    if stage.step == 1 and stage.knows_knock:
        p.setBrush(Qt.NoBrush)
        p.setPen(outline("#fff9c8", 2))
        for r in (28, 52, 82):
            p.drawEllipse(QPointF(480, 299), r, r * .24)
        if stage.knocked:
            sparkle(p, 480, 281, 14)
    if not rise:
        return
    p.save()
    if stage.step == 2:
        p.setClipRect(QRectF(313, 58, 283, 140), Qt.IntersectClip)
    x = 449 - 205 * home
    y = 246 - 96 * rise + 63 * home - 28 * sin(2 * pi * home)
    p.translate(x, y)
    p.rotate(-10 * sin(3 * pi * home))
    p.scale(.65, .65)
    paint_whale(p, hat=False)
    if stage.used_knock:
        for x, y in ((77, -64), (120, -89)):
            sparkle(p, x, y, 12)
    p.restore()


def _guide(p, kind, progress):
    p.save()
    p.translate(368 - 189 * progress, 278 + 14 * sin(pi * progress))
    p.rotate(8 * sin(6 * pi * progress))
    if kind == "hat":
        p.rotate(180)
        p.scale(.56, .56)
        paint_hat(p)
    elif kind == "star":
        star(p, 0, 0, 23)
    else:
        p.scale(.4, .4)
        p.translate(-100, -56)
        paint_fish(p, kind == "complete", awake=True)
        if kind == "partial":
            sparkle(p, 172, 56, 16)
    p.restore()


def paint_fog(p, stage):
    t = stage.motion.currentValue()
    light = ease(t, 0, .9) if stage.step == 1 else float(stage.step > 1)
    rise = ease(t, 0, .8) if stage.step == 2 else float(stage.step == 3)
    home = ease(t, .12, .95) if stage.step == 3 else 0
    _coast(p, light, home)
    _pier(p, stage, light, home)
    _water(p, stage, rise, home)
    if stage.step >= 2:
        course = QPainterPath(QPointF(176, 276))
        course.quadTo(268, 321, 370, 274)
        pen = outline("#ffe7a1", 3)
        pen.setDashPattern([1, 4])
        p.strokePath(course, pen)
        for i in range(6):
            point = course.pointAtPercent(i / 5)
            sparkle(p, point.x(), point.y(), 4 + 6 * ease(home + i / 5, .86, 1))
        _guide(p, stage.lamp, ease(t, 0, .8) if stage.step == 3 else 0)

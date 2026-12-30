"""The illustrated face of a star card, in 720 × 480 print coordinates."""

from functools import lru_cache
from math import sin, tau
from random import Random

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPixmap

from .harbor import glint, glow, ripples
from .painting import outline, shade, star
from .stars import COLORS, NAMES, paint_figure
from .whale import swim

SKIES = {
    "小鱼座": ("#0c2456", "#196497", "#6de5cd", "潮水翻了个身，", "小鱼游进了星空。"),
    "风帆座": ("#221f59", "#52539f", "#ffac86", "风把信纸折成船，", "寄给明天的你。"),
    "贝壳座": ("#2a194f", "#645097", "#f8adc6", "贴近耳朵听一听，", "星星也有回声。"),
}


def _text(p, x, y, text, size, ink, family="Microsoft YaHei UI", bold=False):
    font = QFont(family)
    font.setPixelSize(size)
    font.setBold(bold)
    p.setFont(font)
    p.setPen(QColor(ink))
    p.drawText(QPointF(x, y), text)


@lru_cache(maxsize=3)
def _shore(name):
    dark, mid, light, first, second = SKIES[name]
    image = QImage(2160, 1440, QImage.Format_RGB32)
    image.setDevicePixelRatio(3)
    image.fill(QColor("#fff5dc"))
    rng = Random(42)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        sky = shade(0, 269, dark, light)
        sky.setColorAt(.68, QColor(mid))
        p.fillRect(0, 0, 720, 270, sky)
        glow(p, 52, 110, 326, "#c00b1844", 223)
        for _ in range(480):
            x, y = rng.uniform(0, 720), rng.uniform(0, 235)
            if 27 < x < 238 and 20 < y < 210:
                continue
            p.setPen(outline(QColor(230, 242, 255, rng.randint(65, 205)), rng.uniform(.45, 2.3)))
            p.drawPoint(QPointF(x, y))
        for x, y, r in ((270, 47, 6), (659, 56, 7), (315, 191, 5), (689, 148, 4),
                        (241, 130, 3), (436, 24, 4), (77, 231, 5)):
            glow(p, x, y, 17, "#9877d6ff")
            glint(p, x, y, r)
        glow(p, 573, 269, 152, "#cbffdc9a", 84)
        p.setPen(Qt.NoPen)
        p.setBrush(shade(234, 276, "#fffeda", "#ffc488"))
        p.drawEllipse(QPointF(573, 270), 34, 34)
        for depth in (0, 1):
            for side in (0, 1):
                p.save()
                if side:
                    p.translate(720, 0)
                    p.scale(-1, 1)
                ridge = QPainterPath(QPointF(0, 270))
                for j in range(56):
                    x = j * (2.15 if side else 4.35)
                    y = 270 - (55 - j) * (.85 - .36 * depth) * (1 + .21 * sin(j * .33 + depth))
                    ridge.lineTo(x, y + rng.uniform(-2, 2))
                p.fillPath(ridge, QColor("#62425287" if not depth else "#c71d345d"))
                p.restore()
        water = shade(269, 395, mid, "#091d49")
        p.fillRect(0, 269, 720, 100, water)
        glow(p, 572, 270, 160, "#9affd796", 105)
        for _ in range(500):
            x, y = rng.uniform(0, 720), rng.uniform(269, 369)
            w = rng.uniform(2, 31)
            ink = "#73f5e5cc" if abs(x - 561) < rng.uniform(6, 80) else "#475bb4d0"
            p.setPen(outline(ink, rng.uniform(.5, 1.8)))
            p.drawLine(QPointF(x, y), QPointF(x + w, y - .8))
        for i in range(4):
            y = 324 + i * 12
            wave = QPainterPath(QPointF(0, 379))
            for x in range(0, 722, 2):
                wave.lineTo(x, y + 6 * sin(x * .027 + i * 4) + 4 * sin(x * .013 + i))
            wave.lineTo(720, 379)
            p.fillPath(wave, QColor(("#934676a1", "#aa225481", "#c71e416d", "#142b58")[i]))
        paper = QPainterPath(QPointF(0, 395))
        for x in range(0, 721, 4):
            paper.lineTo(x, 373 + rng.uniform(-1.6, 1.6))
        paper.lineTo(720, 395)
        p.fillPath(paper, QColor("#fff5dc"))
        glint(p, 52, 51, 9, "#ffdb98")
        _text(p, 69, 56, "潮 汐 星 图", 14, "#ffdb98", bold=True)
        _text(p, 41, 122, name, 54, "#fff7d9", "KaiTi", True)
        _text(p, 48, 162, first, 18, "#effaff")
        _text(p, 48, 190, second, 18, "#effaff")
    return image


def _postmark(p, day):
    p.save()
    p.translate(624, 419)
    p.rotate(-10)
    ink = "#b84f53"
    p.setBrush(QColor("#fff5dc"))
    p.setPen(outline(ink, 2))
    p.drawEllipse(QPointF(), 46, 46)
    p.setPen(outline(ink, .9))
    p.drawEllipse(QPointF(), 42, 42)
    for y in (-10, 10):
        p.drawLine(-41, y, 41, y)
    _text(p, -24, -17, "海底邮局", 12, ink, bold=True)
    _text(p, -33, 4, day.strftime("%Y.%m.%d"), 12, ink, "Consolas", True)
    for x in (-15, 0, 15):
        glint(p, x, 24, 8 if not x else 4, ink)
    p.restore()


def _sky(p, card, phase):
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.drawImage(0, 0, _shore(card.name))
    p.save()
    p.translate(493, 128)
    p.scale(1.21, 1.21)
    p.translate(-320, -130)
    anchors = paint_figure(p, card.name, 1, phase)
    for i, anchor in zip(card.route, anchors):
        wave = sin(phase * 4 * tau + 2 * i)
        x, y = anchor.x(), anchor.y()
        glow(p, x, y, 57, COLORS[i])
        glint(p, x, y, 31 + 3 * wave)
        star(p, x, y, 20, 8 * wave, color=COLORS[i])
    p.restore()


def thumbnail(card):
    image = QPixmap(400, 344)
    image.setDevicePixelRatio(2)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        shape = QPainterPath()
        shape.addRoundedRect(0, 0, 200, 172, 9, 9)
        p.setClipPath(shape)
        p.scale(200 / 480, 200 / 480)
        p.translate(-240, 0)
        _sky(p, card, 0)
        p.resetTransform()
        p.fillRect(0, 117, 200, 55, QColor("#fff5dc"))
        _text(p, 11, 138, card.name, 15, "#243656", bold=True)
        _text(p, 111, 138, card.day.strftime("%Y.%m.%d"), 13, "#92514a", "Consolas")
        for j, i in enumerate(card.route):
            x = 18 + j * 63
            star(p, x, 155, 8, -8, color=COLORS[i])
            _text(p, x + 11, 160, NAMES[i], 12, "#243656")
    return image


def paint_card(p, card, seconds=0.):
    phase = seconds / 12
    _sky(p, card, phase)
    swell = sin(phase * 4 * tau)
    ripples(p, 262, 325, 105 + 7 * swell, "#99bdeaff")
    for i in range(6):
        glint(p, 575 + 34 * sin(i * 7), 275 + 8 * i, 3 + 2 * sin(phase * 6 * tau + i), "#ffefc3")
    p.save()
    p.translate(266, 275)
    p.scale(-.83, .83)
    p.rotate(11)
    swim(p, seconds, hat=card.hat)
    p.restore()
    _text(p, 43, 409, "捞 星 路 线", 13, "#856047", bold=True)
    for j, i in enumerate(card.route):
        x = 59 + j * 155
        star(p, x, 438, 15, -7, color=COLORS[i])
        _text(p, x + 23, 445, NAMES[i], 19, "#243656", bold=True)
        if j < 2:
            _text(p, x + 97, 445, "→", 20, "#9c7957")
    _postmark(p, card.day)

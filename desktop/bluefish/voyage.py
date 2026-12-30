"""Act three: follow the lights of a star card across the night bay."""

from math import cos, hypot, pi, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QRadialGradient
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .diving import paint_fish
from .fog import paint_boat
from .harbor import glint, glow, harbor, ripples, splash
from .painting import ease, outline, shade, star
from .stars import COLORS, NAMES, constellation, paint_figure
from .story_chat import StoryButton
from .theater import PLAYBILL
from .whale import drift_clock, swim

COURSES = ((0, 2, 4), (1, 4, 0), (4, 1, 3))
ENDINGS = {
    "小鱼座": "一群珊瑚尾小鱼跃出海面，跟我们一起赶路",
    "风帆座": "风把一队小纸船送上了夜空",
    "贝壳座": "贝壳张开了，里面藏着一颗小月亮",
}


def _aurora(p, wave, color):
    for i, tint in enumerate(("#614affda", "#537b91ff", "#47" + color[1:])):
        y = 60 + 14 * sin(wave / 4 + i * .6) + 9 * i
        band = QPainterPath(QPointF(-5, -10))
        band.lineTo(-5, y)
        band.cubicTo(98, y + 64, 162, 5 + 21 * sin(wave / 2), 286, y - 32)
        band.quadTo(386, y - 54 + 11 * i, 475, -10)
        p.fillPath(band, shade(-7, y + 15, "#001a467e", tint))
    for i in range(20):
        glint(p, 18 + i * 167 % 590, 14 + i * 57 % 109, 2.7 + 2 * sin(wave + i))


def _sailboat(p, wave, color):
    p.save()
    p.rotate(4 * sin(wave))
    p.setPen(outline("#582e54", 4))
    p.drawLine(-5, -4, -5, -87)
    p.setPen(outline("#ffdaa4", 2))
    p.drawLine(-5, -4, -5, -87)
    wind = sin(wave * 2)
    pennant = QPainterPath(QPointF(-6, -87))
    pennant.quadTo(-18, -90, -34, -80 + 6 * wind)
    pennant.quadTo(-23, -81 + 5 * wind, -6, -75)
    p.fillPath(pennant, QColor(color))
    p.strokePath(pennant, outline("#fff8d4", 1))
    for side, height, width in ((-1, 64, 37), (1, 78, 47)):
        p.save()
        p.translate(-5 + side * 4, 0)
        p.scale(side, 1)
        sail = QPainterPath(QPointF(0, -height))
        sail.quadTo(width * .7 + 5 * wind, -height * .68, width, -18)
        sail.quadTo(width / 2, -24, 0, -19)
        sail.quadTo(7 + 3 * wind, -45, 0, -height)
        p.fillPath(sail, shade(-height, -19, "#fffeea", color if side == 1 else "#ffbb9c"))
        p.strokePath(sail, outline("#fff1c6", 1.6))
        p.restore()
    glint(p, 15, -40, 9)
    paint_boat(p)
    p.restore()


def _escort(p, position, seconds, run, hat, leg):
    x, y = position.toTuple()
    x -= 90 + 39 * sin(pi * run)
    y += 47
    jump = ease(run, .12, .8)
    arc = sin(pi * jump)
    beat = tau * (run * 1.8 + .06 * sin(tau * run))
    drive = ease(run, 0, .15) - ease(run, .75, 1)
    pitch = 27 * sin(tau * jump) - 9 * sin(pi * ease(run, 0, .18))
    lift = (34 + 29 * leg) * arc - 11 * sin(pi * ease(run, .02, .21))
    glow(p, x, y + 25, 85, "#92112a57", 11)
    ripples(p, x, y + 24, 82 - 26 * arc)
    surface = QPainterPath(QPointF(x - 121, y + 25))
    for j in range(11):
        crest = 4 * sin(tau * seconds / 3 + j * 2.3)
        surface.quadTo(x - 110 + 22 * j, y + 25 + crest, x - 99 + 22 * j, y + 25)
    # Tint just the submerged part of the whale, keeping the bay visible through it.
    for edge, opacity in ((0, 1), (360, .27)):
        if edge and lift > 40:
            continue
        mask = QPainterPath(surface)
        mask.lineTo(x + 121, edge)
        mask.lineTo(x - 121, edge)
        p.save()
        p.setClipPath(mask, Qt.IntersectClip)
        p.setOpacity(opacity)
        p.translate(x, y - lift)
        p.scale(-.64, .64)
        p.rotate(pitch)
        swim(p, seconds, hat=hat, stroke=drive, curl=sin(beat), flick=sin(beat - .91),
             paddle=sin(beat + 1.28), blink=1 - ease(abs(run - .71), .024, .074), joy=arc)
        p.restore()
    glow(p, x, y + 25, 68, "#a77fe4ff", 5)
    ripples(p, x, y + 25, 61, "#aceeffff")
    splash(p, x - 12, y + 25, ease(run, .13, .42), .55)
    splash(p, x + 5, y + 25, ease(run, .64, 1), .85)


def _school(p, t, wave):
    for i, (x, y, size) in enumerate(((104, 282, .38), (199, 242, .32), (296, 282, .45),
                                     (164, 317, .25), (267, 335, .19), (58, 225, .21))):
        u = ease(t, i * .065, .63 + i * .07)
        kick = sin(wave * 1.5 + i * 2)
        x -= (x + 80) * (1 - u)
        y += 5 * kick
        p.save()
        p.translate(x, y)
        ripples(p, 0, size * 36, size * 119)
        p.translate(0, -72 * sin(pi * u))
        p.rotate(-23 * sin(tau * u) + 8 * kick)
        p.scale(-size * (1 + .055 * kick), size)
        glow(p, 0, 0, 156, "#8843ffee", 80)
        p.translate(-100, -56)
        paint_fish(p, True, awake=True)
        p.restore()


def _flotilla(p, t, wave):
    for i, (x, y, size) in enumerate(((68, 71, .78), (111, 147, .45), (236, 218, .95),
                                     (382, 176, .62), (568, 54, .52), (133, 256, .52))):
        u = ease(t, i * .083, .61 + i * .078)
        sway = sin(wave + i * 2)
        p.save()
        p.setOpacity(u)
        p.translate(x - 70 * (1 - u) + 6 * sway, 296 - (296 - y) * u + 7 * sway)
        p.rotate(8 * sway - 20 * sin(pi * u))
        p.scale(size, size)
        for j in range(5):
            glint(p, -12 - 9 * j + 6 * cos(wave + j), 16 + 7 * j, 4 - .56 * j)
        paint_boat(p)
        p.restore()


def _shell(p, t, wave):
    p.save()
    p.translate(186, 295 + 3 * sin(wave) + 94 * (1 - ease(t, 0, .51)))
    ripples(p, 0, 28, 121)
    glow(p, 0, -27, 151, "#bbfc91cd", 86)
    opened = ease(t, .23, .9)
    for side in (-1, 1):
        p.save()
        p.scale(1, .41 if side == 1 else -.05 - .95 * opened)
        for i in (3, -3, 2, -2, 1, -1, 0):
            p.save()
            p.rotate(19 * i)
            height = 96 - 8 * abs(i)
            rib = QPainterPath(QPointF(0, 4))
            rib.cubicTo(-8, 29, -41, height, 0, height)
            rib.cubicTo(41, height, 8, 29, 0, 4)
            fill = shade(5, height, "#9b5289", "#ffddc0")
            fill.setColorAt(.68, QColor("#fb90b1"))
            p.fillPath(rib, fill)
            p.strokePath(rib, outline("#ffe8c5", 2))
            glint(p, 0, height - 12, 4 + sin(wave + i))
            p.restore()
        p.restore()
    p.translate(0, -(37 + 6 * sin(wave)) * opened)
    p.scale(opened, opened)
    glow(p, 0, 0, 68, "#ffffd477")
    moon = QRadialGradient(-8, -10, 39)
    moon.setColorAt(0, QColor("#ffffff"))
    moon.setColorAt(.68, QColor("#fff2b9"))
    moon.setColorAt(1, QColor("#ffb474"))
    p.setPen(outline("#fff9de", 2))
    p.setBrush(moon)
    p.drawEllipse(QPointF(), 26, 26)
    glint(p, 18, -17, 12 + 3 * sin(wave))
    p.restore()


class Crossing(QWidget):
    changed = Signal()

    def __init__(self, route, hat):
        super().__init__()
        self.hat = hat
        self.setMinimumSize(384, 216)
        self.setMouseTracking(True)
        self.drift = drift_clock(self)
        self.motion = QVariantAnimation(self)
        self.motion.setStartValue(0.)
        self.motion.setEndValue(1.)
        self.motion.valueChanged.connect(self.update)
        self.motion.finished.connect(self.arrive)
        self.reset(route)

    def reset(self, route):
        self.route = route
        self.name = constellation(route)
        self.stops = [QPointF(199, 238)]
        for x, i in zip((305, 429, 553), route):
            self.stops.append(QPointF(x, 255 - i * 10))
        self.step = 0
        self.changed.emit()
        self.update()

    @property
    def busy(self):
        return self.motion.state() != QVariantAnimation.Stopped

    def advance(self):
        if self.busy:
            return
        if self.step == 3:
            self.reset(self.route)
            return
        self.unsetCursor()
        self.motion.setDuration(3550 if self.step == 2 else 1950)
        self.motion.start()
        self.changed.emit()

    def arrive(self):
        self.step += 1
        self.changed.emit()
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.drift.start()
        if self.busy:
            self.motion.resume()

    def hideEvent(self, event):
        self.drift.stop()
        if self.busy:
            self.motion.pause()
        super().hideEvent(event)

    @property
    def scale(self):
        return min(self.width() / 640, self.height() / 360)

    def hit(self, position):
        if self.busy or self.step == 3:
            return False
        center = QPointF(self.width() / 2, self.height() / 2)
        point = (position - center) / self.scale + QPointF(320, 180)
        delta = point - self.stops[self.step + 1] + QPointF(0, 29)
        return hypot(delta.x(), delta.y()) <= 35

    def mouseMoveEvent(self, event):
        self.setCursor(Qt.PointingHandCursor if self.hit(event.position()) else Qt.ArrowCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.hit(event.position()):
            self.advance()

    def paintEvent(self, event):
        seconds = self.drift.currentTime() / 1000
        wave = tau * seconds / 3
        t = self.motion.currentTime() / 1000 if self.busy else 0
        run = ease(t, .04, 1.87)
        finale = 1 if self.step == 3 else ease(t, 1.63, 3.55)
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            p.translate(self.width() / 2, self.height() / 2)
            p.scale(self.scale, self.scale)
            p.translate(-320, -180)
            p.setClipRect(QRectF(0, 0, 640, 360))
            p.drawImage(0, 0, harbor())
            _aurora(p, wave, COLORS[self.route[1]])
            position = self.stops[self.step]
            if self.busy:
                position = position + (self.stops[self.step + 1] - position) * run
            x, y = position.toTuple()
            glow(p, x, y, 61, "#86ffaf85", 12)
            ripples(p, x, y, 64 + 4 * sin(wave))
            for j in range(6):
                glow(p, x + 9 * sin(j + wave), y + 4 + 5 * j, 26 - 3 * j, "#beffbe89", 2)
            p.save()
            p.translate(x, y - 8 + 3 * sin(wave) - 8 * sin(pi * run))
            _sailboat(p, wave, COLORS[self.route[0]])
            p.restore()
            self.lights(p, wave, t, finale)
            if finale:
                {"小鱼座": _school, "风帆座": _flotilla, "贝壳座": _shell}[self.name](p, finale, wave)
            _escort(p, position, seconds, run, self.hat, self.step)

    def lights(self, p, wave, t, finale):
        p.save()
        offset = QPointF(-64, -32)
        p.translate(offset)
        anchors = paint_figure(p, self.name, ease(finale, 0, .53), wave / (4 * tau))
        p.restore()
        for j, (i, stop, anchor) in enumerate(zip(self.route, self.stops[1:], anchors)):
            color = COLORS[i]
            lift = 1 if j < self.step else ease(t, .68, 1.9) if j == self.step else 0
            active = j == self.step and not self.busy
            sway = sin(wave + j * 2)
            pos = stop - QPointF(0, 29 + 3 * sway)
            if lift < 1:
                p.save()
                p.setOpacity(1 - lift)
                ripples(p, stop.x(), stop.y(), 31 + 3 * sway, color)
                glow(p, stop.x(), stop.y(), 46, color, 7)
                p.restore()
            target = anchor + offset
            flight = QPainterPath(pos)
            flight.quadTo(pos.x() - 18, max(7, target.y() - 69), target.x(), target.y())
            if 0 < lift < 1:
                for k in range(12):
                    dot = flight.pointAtPercent(max(0, lift - k * .013 * (1 - lift)))
                    glint(p, dot.x(), dot.y(), 6 - k * .44)
            p.save()
            p.translate(flight.pointAtPercent(lift))
            if j > self.step:
                p.setOpacity(.64)
            glow(p, 0, 0, 62 if active else 42, color)
            if active:
                radius = 30 + 2 * sway
                p.setPen(outline("#fff5c3", 2))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(), radius, radius)
                glint(p, 22, -20, 8)
            star(p, 0, 0, 23 if active else 16, 9 * sway + 360 * lift, color=color)
            p.restore()


class Voyage(QDialog):
    def __init__(self, card=None, hat=False, parent=None, *, back_title=""):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setObjectName("theater")
        self.setWindowTitle("第三幕 · 星潮夜航")
        self.setStyleSheet(PLAYBILL)
        self.resize(688, 536)
        self.card = card
        self.stage = Crossing(card.route, card.hat) if card else Crossing(COURSES[0], hat)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.stage, 1)
        panel = QVBoxLayout()
        panel.setContentsMargins(20, 6, 20, 19)
        panel.setSpacing(3)
        layout.addLayout(panel)
        heading = QHBoxLayout()
        self.act = QLabel(objectName="act")
        heading.addWidget(self.act)
        heading.addStretch()
        self.switch = QPushButton("换条航线", objectName="quiet")
        self.switch.clicked.connect(self.change_course)
        heading.addWidget(self.switch)
        self.act.setMinimumHeight(self.switch.sizeHint().height())
        panel.addLayout(heading)
        self.line = QLabel(wordWrap=True)
        panel.addWidget(self.line)
        self.line.ensurePolished()
        self.line.setMinimumHeight(2 * self.line.fontMetrics().lineSpacing() + 4)
        panel.addSpacing(8)
        actions = QHBoxLayout()
        actions.setSpacing(9)
        close = QPushButton("合上小剧场", objectName="quiet")
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        self.back = QPushButton(back_title, objectName="quiet")
        self.back.clicked.connect(self.accept)
        actions.addWidget(self.back)
        actions.addStretch()
        self.to_chat = StoryButton(self, "")
        actions.addWidget(self.to_chat)
        self.next_button = QPushButton(objectName="primary")
        self.next_button.clicked.connect(self.stage.advance)
        actions.addWidget(self.next_button)
        panel.addLayout(actions)
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
            button.setAutoDefault(False)
        self.next_button.setDefault(True)
        self.next_button.setFocus()
        self.stage.changed.connect(self.cue)
        self.cue()

    def change_course(self):
        i = COURSES.index(self.stage.route)
        self.stage.reset(COURSES[(i + 1) % len(COURSES)])

    def cue(self):
        stage = self.stage
        self.act.setText(f"第三幕   星潮夜航    ·    {stage.name}   {stage.step} / 3")
        self.switch.setVisible(self.card is None and not stage.busy and stage.step in (0, 3))
        self.back.setVisible(bool(self.back.text()) and stage.step == 3)
        self.to_chat.setVisible(stage.step == 3)
        if stage.step == 3:
            ending = ENDINGS[stage.name]
            line, action = f"深深：看，{ending}！", "再演一次"
            names = "、".join(NAMES[i] for i in stage.route)
            whale = "戴纸帽的小鲸鱼" if stage.hat else "小鲸鱼"
            self.to_chat.set_story(f"在《星潮夜航》里，我和{whale}沿着{names}航行。"
                                   f"{stage.name}亮起时，{ending}。")
        elif stage.busy:
            line = ("小鲸鱼：等我一下，我也会乘风！", "第二颗升起来了。听，海底好像有动静……",
                    "深深：最后一颗了。抬头看！")[stage.step]
            action = "航行中…"
        else:
            name = NAMES[stage.route[stage.step]]
            line = (f"深深：海上有三颗星迷了路。点一下{name}，送它回天上吧。",
                    f"一颗归位！{name}在浪尖上等我们呢。", f"还差一颗{name}，就能点亮{stage.name}了。")[stage.step]
            action = "驶向" + name
        self.line.setText(line)
        stage.setAccessibleName(f"{stage.name} · {action}")
        stage.setAccessibleDescription(line)
        self.next_button.setText(action)
        self.next_button.setEnabled(not stage.busy)
        if stage.busy:
            stage.setFocus()
        elif stage.step:
            self.next_button.setFocus()

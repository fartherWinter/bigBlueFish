"""Pick three lights. Their order draws a different constellation on each route."""

from functools import lru_cache
from itertools import pairwise
from math import atan2, cos, degrees, hypot, pi, sin, tau
from random import Random

from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from .harbor import bubble, glint, glow
from .painting import ease, outline, shade, star
from .whale import drift_clock, swim

POINTS = (QPointF(88, 179), QPointF(198, 82), QPointF(318, 153),
          QPointF(443, 81), QPointF(552, 179))
NAMES = ("珊瑚星", "蜜糖星", "薄荷星", "丁香星", "浪花星")
COLORS = ("#ff897e", "#ffbd48", "#48e6b2", "#c498ff", "#4bbdff")
CHASE_MS = (1800, 1800, 2650)


def _reef(p, rng, side):
    p.save()
    if side:
        p.translate(640, 0)
        p.scale(-1, 1)
    for x, y, height, color in ((8, 311, 135, "#205093"), (79, 330, 48, "#197fa0"),
                                 (139, 352, 61, "#2367a0"), (202, 357, 24, "#2999a7")):
        for i in range(9):
            w, h = rng.uniform(-46, 46), height * rng.uniform(.38, 1)
            leaf = QPainterPath(QPointF(x, y))
            leaf.cubicTo(x + w - 11, y - h * .45, x + w + 17, y - h * .6, x + w, y - h)
            leaf.cubicTo(x + w + 32, y - h * .67, x + w + 6, y - h * .26, x, y)
            p.fillPath(leaf, shade(y - h, y, color, "#091e50"))
    for x, y, w, h in ((2, 330, 75, 53), (96, 354, 61, 34), (166, 368, 77, 28),
                       (47, 361, 78, 47), (233, 372, 51, 24)):
        rock = QPainterPath()
        rock.addEllipse(QPointF(x, y), w, h)
        p.fillPath(rock, shade(y - h, y - h + 47, "#19376a", "#09173a"))
    p.translate(45 if side else 66, 326)
    p.rotate(9 if side else -16)
    for j in range(5):
        p.save()
        p.rotate(34 * (j - 2))
        h = rng.randint(38, 78)
        branch = QPainterPath()
        branch.cubicTo(-4, -18, 14, -h + 23, 1, -h)
        branch.moveTo(4, -h * .45)
        branch.quadTo(-12, -h * .6, -10, -h * .81)
        branch.moveTo(5, -h * .65)
        branch.quadTo(19, -h * .67, 15, -h * .9)
        p.strokePath(branch, outline("#793e83" if side else "#49499a", 8))
        p.strokePath(branch, outline("#e97293" if side else "#8592eb", 4.8))
        for x, y in ((1, -h), (-10, -h * .81), (15, -h * .9)):
            glow(p, x, y, 12, "#88ffbfa6")
            p.setPen(outline("#ffd7be", 5))
            p.drawPoint(QPointF(x, y))
        p.restore()
    p.restore()


@lru_cache(maxsize=1)
def _seabed():
    image = QImage(1280, 720, QImage.Format_RGB32)
    image.setDevicePixelRatio(2)
    rng = Random(51)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        sea = shade(0, 360, "#227eae", "#081735")
        sea.setColorAt(.46, QColor("#123b72"))
        p.fillRect(0, 0, 640, 360, sea)
        glow(p, 278, -20, 370, "#be6df6ed", 182)
        for x, w in ((132, 17), (190, 56), (264, 9), (286, 22), (346, 58), (412, 14)):
            ray = QPainterPath(QPointF(x, 0))
            ray.lineTo(x + w, 0)
            ray.lineTo(1.6 * (x + w) - 246, 284)
            ray.lineTo(1.6 * x - 246, 284)
            p.fillPath(ray, shade(0, 284, "#427affef", "#009dffff"))
        for _ in range(94):
            x, y = rng.uniform(-34, 615), rng.expovariate(.073)
            glow(p, x, y, rng.uniform(10, 98), "#4de1fffc", rng.uniform(.7, 3.6))
        for depth in range(3):
            ridge = QPainterPath(QPointF(-10, 365))
            for i in range(68):
                x = i * 10 - 10
                y = 291 + 24 * depth - ((x - 320) / 320) ** 2 * (148 - depth * 34)
                ridge.lineTo(x, y + 11 * sin(i * .53 + depth * 4) + rng.uniform(-6, 6))
            ridge.lineTo(650, 365)
            p.fillPath(ridge, QColor(("#183d72", "#142f60", "#101e46")[depth]))
        glow(p, 329, 354, 302, "#691dd9df", 64)
        for _ in range(250):
            x, y = rng.uniform(0, 640), rng.uniform(12, 361)
            p.setPen(outline(QColor(162, 244, 255, rng.randint(30, 154)), rng.uniform(.5, 2.6)))
            p.drawPoint(QPointF(x, y))
        for side in (0, 1):
            _reef(p, rng, side)
    return image


def _water(p, phase):
    p.drawImage(0, 0, _seabed())
    p.save()
    for i in range(18):
        t = (i * .317 + phase * (1 + i % 2)) % 1
        p.setOpacity(.36 * sin(pi * t))
        bubble(p, 19 + i * 167 % 605 + 9 * sin(t * tau + i), 351 - t * 359, 2 + i % 5)
    for i in range(10):
        p.setOpacity(.28)
        x = (phase * 830 + 29 * i + 307) % 830 - 30
        y = 215 + 20 * sin(i * 4.3) + 15 * sin(tau * phase)
        p.save()
        p.translate(x, y)
        s = .5 + i % 3 * .17
        p.scale(s, s)
        fish = QPainterPath(QPointF(-9, 0))
        fish.quadTo(3, -9, 12, 0)
        fish.quadTo(3, 9, -9, 0)
        tail = -15 + 2 * sin(17 * tau * phase + i)
        fish.lineTo(tail, 5)
        fish.lineTo(tail, -5)
        p.fillPath(fish, QColor("#76c7eb"))
        p.restore()
    p.restore()


def constellation(route):
    a, b, c = route
    if b > max(a, c):
        return "风帆座"
    if b < min(a, c):
        return "贝壳座"
    return "小鱼座"


def star_recap(route):
    names = "、".join(NAMES[i] for i in route)
    return f"在《小鲸鱼捞星星》里，我和小鲸鱼依次捞起了{names}，拼出了{constellation(route)}。"


# Three large lights sit on the outline. Small knots fill in the rest at curtain call.
FIGURES = {
    "小鱼座": ((0, 2, 4), ((177, 127), (231, 84), (308, 75), (377, 99),
                          (453, 164), (444, 125), (453, 81), (377, 151),
                          (307, 178), (238, 171), (177, 127))),
    "风帆座": ((0, 2, 6), ((202, 142), (295, 142), (295, 62), (390, 128),
                          (311, 128), (311, 142), (438, 142), (393, 187),
                          (249, 187), (202, 142))),
    "贝壳座": ((0, 4, 8), ((320, 199), (221, 151), (207, 110), (233, 87),
                          (263, 91), (282, 66), (320, 72), (358, 66),
                          (377, 91), (407, 87), (433, 110), (419, 151),
                          (320, 199))),
}


def paint_figure(p, name, reveal, phase, *, on_desktop=False):
    anchors, coords = FIGURES[name]
    points = [QPointF(x, y) for x, y in coords]
    p.save()
    p.setOpacity(reveal)
    outline_path = QPainterPath(points[0])
    for point in points[1:]:
        outline_path.lineTo(point)
    p.fillPath(outline_path, shade(60, 195, "#5999f9ff", "#2440bdff"))
    if name == "贝壳座":
        for j in (4, 6, 8):
            outline_path.moveTo(points[0])
            outline_path.lineTo(points[j])
    elif name == "风帆座":
        outline_path.moveTo(280, 127)
        outline_path.lineTo(280, 80)
        outline_path.lineTo(230, 127)
        outline_path.closeSubpath()
    else:
        glow(p, 238, 119, 18, "#fffad286")
        glint(p, 238, 119, 6)
    if on_desktop:
        # The desktop behind the sprite can be white or dark.
        p.strokePath(outline_path, outline("#ba334876", 9))
    p.strokePath(outline_path, outline("#478affff", 6))
    p.strokePath(outline_path, outline("#fff6ce", 1.7))
    for i, point in enumerate(points[:-1]):
        glow(p, point.x(), point.y(), 16, "#d9ffdc8c")
        glint(p, point.x(), point.y(), 6 + 2 * sin(phase * tau * 4 + i))
    p.restore()
    return tuple(points[i] for i in anchors)


def paint_star_hint(p, card, frame):
    """Trace the saved order in the clear space beside the 65-frame hover gesture."""
    fade = 1 - ease(frame, 50, 64)
    if frame < 1 or not fade:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    # She looks left when the third star settles.
    p.translate(110, 152 - 16 * ease(frame, 4, 64))
    p.scale(.53, .53)
    p.translate(-320, -130)
    anchors = paint_figure(p, card.name, fade * ease(frame, 25, 37), frame / 64, on_desktop=True)
    for i, (color, anchor) in enumerate(zip(card.route, anchors)):
        start = 1 + 9 * i
        rise = ease(frame, start, start + 8)
        if not rise:
            break
        p.setOpacity(fade * rise)
        x, y = anchor.x(), anchor.y() + 22 * (1 - rise)
        glow(p, x, y, 48, COLORS[color])
        glint(p, x, y, 30)
        star(p, x, y, 21 + 6 * sin(pi * rise), 35 * (1 - rise), color=COLORS[color])
    p.restore()


def _burst(p, pos, t, color):
    if not 0 < t < 1:
        return
    p.save()
    p.translate(pos)
    p.setOpacity(1 - t)
    r = 20 + 47 * t
    p.setBrush(Qt.NoBrush)
    p.setPen(outline(color, 2))
    p.drawEllipse(QPointF(), r, r)
    for i in range(13):
        a = tau * i / 13
        d = r * (1.4 if i % 2 else 1)
        glint(p, cos(a) * d, sin(a) * d, 3 + i % 5)
    p.restore()


def _rest(index, final):
    # Finish to one side, looking back at the constellation.
    offset = POINTS[index].x() - 320
    if final:
        return QPointF(207 if offset < 0 else 433, 280)
    return QPointF(320 + .49 * offset, 268)


def _chase(p, seconds, hat, start, facing, target, t, final):
    point = POINTS[target]
    dx = point.x() - start.x()
    direction = 1 if dx > 0 else -1
    turn = ease(t, 0, .46) if facing != direction else 1
    rise = ease(t, .34 if facing != direction else .08, 1.04)
    settle = 2.12 if final else 1.8
    dive = ease(t, 1.06, settle)
    push = ease(t, 0, .23) - ease(t, settle - .36, settle)
    # Aim the nose, not the centre of the drawing, at the inner rim of the star.
    pitch = min(1.19, atan2(start.y() - point.y(), abs(dx)))
    touch = point + QPointF(-direction * (78 * cos(pitch) + 3 * sin(pitch)),
                             78 * sin(pitch) - 3 * cos(pitch))
    rest = _rest(target, final)
    back = ease(t, 1.18, 1.73) if direction * (rest.x() - 320) > 0 else 0
    pos = start + (touch - start) * rise + (rest - touch) * dive
    pos += QPointF(-direction * 18 * sin(pi * turn) + direction * 20 * sin(pi * dive),
                   9 * sin(pi * turn) - 12 * sin(pi * rise) + 8 * sin(tau * dive))
    angle = (degrees(pitch) * (ease(t, .21, .83) - ease(t, 1.06, 1.48))
             - 9 * sin(pi * turn) - 20 * sin(pi * dive) + 14 * dive * final)
    front = sin(pi * (turn - back))
    beat = tau * (t * 1.47 + .08 * sin(tau * t))
    p.save()
    p.translate(pos)
    p.scale(direction if turn < .5 or back >= .5 else -direction, 1)
    p.rotate(angle * (1 - front))
    p.scale(.58, .58)
    swim(p, seconds, hat=hat, stroke=push, curl=.88 * sin(beat), flick=sin(beat - .92),
         paddle=.84 * sin(beat + 1.28), turn=front,
         blink=1 - ease(abs(t - 1.06), .04, .14), joy=1 - ease(abs(t - 1.08), .08, .37))
    p.restore()


class StarScene(QWidget):
    def __init__(self, hat):
        super().__init__()
        self.hat = hat
        self.setMinimumSize(384, 216)

    @property
    def complete(self):
        return len(self.caught) == 3

    @property
    def scale(self):
        return min(self.width() / 640, self.height() / 360)

    def draw(self, seconds, t, hint=None):
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            p.translate(self.width() / 2, self.height() / 2)
            p.scale(self.scale, self.scale)
            p.translate(-320, -180)
            p.setClipRect(QRectF(0, 0, 640, 360))
            _water(p, seconds / 12)
            self.paint_stars(p, t, seconds / 12)
            if hint is not None:
                x, y = POINTS[hint].toTuple()
                y -= 48 + 4 * sin(seconds * pi * 2)
                glow(p, x, y, 27, "#ca33fdd3")
                for dy in (0, -10):
                    arrow = QPainterPath(QPointF(x - 10, y + dy - 6))
                    arrow.lineTo(x, y + dy)
                    arrow.lineTo(x + 10, y + dy - 6)
                    p.strokePath(arrow, outline("#134a73", 6))
                    p.strokePath(arrow, outline("#a2ffe7", 3.5))
            pos = _rest(self.caught[-1], self.complete) if self.caught else QPointF(320, 268)
            facing = 1 if pos.x() < 320 else -1
            if self.busy:
                _chase(p, seconds, self.hat, pos, facing, self.selected, t, len(self.caught) == 2)
            else:
                p.translate(pos)
                p.scale(-facing * .58, .58)
                if self.complete:
                    p.rotate(14)
                swim(p, seconds, hat=self.hat)

    def paint_stars(self, p, t, phase):
        route = self.caught + ([self.selected] if t >= 1.04 else [])
        lights = list(POINTS)
        morph = reveal = 0
        if len(route) == 3:
            name = constellation(route)
            morph = 1 if self.complete else ease(t, 1.46, 2.21)
            reveal = 1 if self.complete else ease(t, 2, 2.65)
            anchors = paint_figure(p, name, reveal, phase)
            for i, point in zip(route, anchors):
                lights[i] = POINTS[i] + (point - POINTS[i]) * morph
        for a, b in pairwise(route):
            p.save()
            p.setOpacity(1 - reveal)
            end = lights[b]
            if self.busy and b == self.selected:
                end = lights[a] + (end - lights[a]) * ease(t, 1.04, 1.5)
            thread = QLinearGradient(lights[a], lights[b])
            thread.setColorAt(0, QColor(COLORS[a]))
            thread.setColorAt(1, QColor(COLORS[b]))
            pen = outline("#fffad8", 5)
            pen.setBrush(thread)
            p.setPen(pen)
            p.drawLine(lights[a], end)
            p.setPen(outline("#fffce8", 1.8))
            p.drawLine(lights[a], end)
            p.restore()
        for i, pos in enumerate(lights):
            chosen = i in route
            active = i == self.selected and not chosen
            wave = sin(phase * 4 * tau + i * 2)
            p.save()
            p.translate(pos)
            if not chosen:
                p.setOpacity(1 - morph)
            glow(p, 0, 0, 66 if active or chosen else 48, COLORS[i])
            if active:
                p.setPen(outline("#fff7cd", 1.7))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(), 32 + wave, 32 + wave)
                glint(p, 23, -22, 7)
                glint(p, -25, 20, 4)
            if chosen:
                glint(p, 0, 0, 25 + wave * 3)
                glint(p, 15, -12, 5)
                glint(p, -12, 11, 3)
                radius = 20 * morph
                if i == self.selected and self.busy:
                    radius += 25 * (1 - ease(t, 1.04, 1.29))
            else:
                radius = (25 if active else 20) + wave
            star(p, 0, 0, radius, 9 * wave, color=COLORS[i])
            p.restore()
        _burst(p, POINTS[self.selected], (t - 1.04) / .55, COLORS[self.selected])


class StarPool(StarScene):
    changed = Signal()

    def __init__(self, hat):
        super().__init__(hat)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.drift = drift_clock(self)
        self.motion = QVariantAnimation(self)
        self.motion.setStartValue(0.)
        self.motion.setEndValue(1.)
        self.motion.valueChanged.connect(self.update)
        self.motion.finished.connect(self.land)
        self.reset()

    def reset(self):
        self.motion.stop()
        self.caught = []
        self.guide = ()
        self.selected = 1
        self.busy = False
        self.notify()

    def guide_to(self, route):
        self.guide = route
        if route:
            self.selected = route[len(self.caught)]
        self.setFocus()
        self.notify()

    @property
    def action(self):
        if self.complete:
            return "再捞一次"
        return "追星中…" if self.busy else "捞" + NAMES[self.selected]

    @property
    def line(self):
        if self.complete:
            return {
                "小鱼座": "深深：小鱼座！嘘，别吓跑它，它正要游进我的画里。",
                "风帆座": "深深：风帆座！下次寄信，就搭这艘船吧。",
                "贝壳座": "深深：贝壳座！贴近一点，能听见星星在说悄悄话。",
            }[constellation(self.caught)]
        if self.busy:
            return f"小鲸鱼朝{NAMES[self.selected]}游过去了……"
        if self.guide:
            target = NAMES[self.guide[len(self.caught)]]
            return f"寻找{constellation(self.guide)}：下一颗是{target}。选别的星就自由捞。"
        if self.caught:
            names = "、".join(NAMES[i] for i in self.caught)
            return f"捞到了{names}。再选一颗吧！"
        return "深深：挑三颗星星，拼一张星图吧。点星星，或用左右键选、回车捞。"

    @property
    def recap(self):
        return star_recap(self.caught)

    def notify(self):
        self.setAccessibleName(self.action)
        self.setAccessibleDescription(self.line)
        self.changed.emit()
        self.update()

    def move_selection(self, step):
        self.selected = (self.selected + step) % len(POINTS)
        while self.selected in self.caught:
            self.selected = (self.selected + step) % len(POINTS)
        self.notify()

    def choose(self):
        if self.busy:
            return
        self.setFocus()
        if self.complete:
            self.reset()
            return
        if self.guide and self.selected != self.guide[len(self.caught)]:
            self.guide = ()
        self.busy = True
        self.unsetCursor()
        self.motion.setDuration(CHASE_MS[len(self.caught)])
        self.motion.start()
        self.notify()

    def land(self):
        self.caught.append(self.selected)
        self.busy = False
        if self.complete:
            self.guide = ()
            self.notify()
        elif self.guide:
            self.guide_to(self.guide)
        else:
            self.move_selection(1)

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            if not event.isAutoRepeat():
                self.choose()
        elif key in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down):
            if not self.busy and not self.complete:
                self.move_selection(1 if key in (Qt.Key_Right, Qt.Key_Down) else -1)
        else:
            super().keyPressEvent(event)

    def hit(self, position):
        if self.busy or self.complete:
            return None
        center = QPointF(self.width() / 2, self.height() / 2)
        point = (position - center) / self.scale + QPointF(320, 180)
        for i, pos in enumerate(POINTS):
            if i not in self.caught and hypot(point.x() - pos.x(), point.y() - pos.y()) <= 32:
                return i

    def mouseMoveEvent(self, event):
        target = self.hit(event.position())
        self.setCursor(Qt.PointingHandCursor if target is not None else Qt.ArrowCursor)
        if target is not None and target != self.selected:
            self.selected = target
            self.notify()

    def mousePressEvent(self, event):
        target = self.hit(event.position())
        if event.button() == Qt.LeftButton and target is not None:
            self.selected = target
            self.choose()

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

    def paintEvent(self, event):
        seconds = self.drift.currentTime() / 1000
        t = self.motion.currentTime() / 1000 if self.busy else 0
        hint = self.guide[len(self.caught)] if self.guide and not self.busy else None
        self.draw(seconds, t, hint)

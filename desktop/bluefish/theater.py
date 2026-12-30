"""Two three-beat plays under the desktop, both playable without any keepsakes."""

from math import pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .actions import IDLE
from .diving import paint_fish
from .fog import LIGHT, TRAIL, fog_cue, fog_recap, paint_fog
from .painting import ease, outline, shade, sparkle
from .paths import FISH
from .postcards import paint_hat, paint_moon, paint_shoe, paint_whale
from .story_chat import StoryButton

MOON = QRectF(51, 46, 235, 131)
BASIN = QRectF(353, 111, 211, 139)
SKETCH = QRectF(189, 236, 186, 112)
WATER = QRectF(370, 259, 223, 78)


def _backdrop(p, night):
    sky = "#132852" if night else "#2d4479"
    p.fillRect(0, 0, 640, 225, shade(0, 224, sky, "#465e8e" if night else "#f6bdd0"))
    p.fillRect(0, 223, 640, 137, shade(223, 360, "#6cbdce" if not night else "#47739a", "#164166"))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 246, 201, 175))
    for i in range(53):
        r = 1 + .45 * (i % 3)
        p.drawEllipse(QPointF(17 + i * 107 % 604, 14 + i * 79 % 200), r, r)
    for x, y, r in ((82, 141, 8), (213, 41, 5), (313, 112, 6), (496, 70, 10),
                    (533, 110, 5), (241, 195, 6), (284, 174, 5)):
        sparkle(p, x, y, r)
    p.setPen(outline("#bfe8ee", 2))
    for i in range(48):
        x, y = 140 + i * 67 % 470, 226 + i * 29 % 122
        p.drawLine(x, y, x + 8 + i * 7 % 24, y)
    # Clothesline, two wooden clips and scalloped velvet curtains.
    rope = QPainterPath(QPointF(10, 25))
    rope.quadTo(265, 111, 630, 35)
    p.strokePath(rope, outline("#ffddac", 3))
    for x, y in ((92, 50), (240, 68)):
        p.setPen(outline("#ffdfad", 1.5))
        p.drawLine(x, y, x, 91)
        p.setBrush(QColor("#efad75"))
        p.setPen(outline("#8f5955", 2))
        p.drawRoundedRect(QRectF(x - 4, y - 9, 8, 21), 3, 3)
    p.setPen(outline("#ffc28c", 3))
    for side in (0, 1):
        p.save()
        if side:
            p.translate(640, 0)
            p.scale(-1, 1)
        p.setBrush(shade(0, 360, "#bd527b", "#633669"))
        curtain = QPainterPath(QPointF(-4, -4))
        curtain.lineTo(112, -4)
        curtain.cubicTo(70, 27, 85, 121, 21, 190)
        curtain.quadTo(57, 287, 51, 364)
        curtain.lineTo(-4, 364)
        p.drawPath(curtain)
        p.setPen(outline("#833a65", 6))
        p.drawArc(QRectF(-60, -83, 111, 286), -71 * 16, 90 * 16)
        p.setPen(outline("#ffd691", 7))
        p.drawLine(2, 192, 30, 185)
        p.restore()


def _curtain(p, progress):
    edge = 360 - 365 * ease(progress, 0, 1)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#9c426b"))
    if edge > 0:
        p.drawRect(QRectF(0, 0, 640, edge))
        p.setPen(outline("#89375a", 7))
        for x in range(40, 640, 80):
            p.drawLine(QPointF(x, 0), QPointF(x, edge))
    p.setPen(outline("#ffc28c", 3))
    for x in range(0, 641, 80):
        p.drawEllipse(QPointF(x, edge), 44, 24)


def _basin(p, rise, has_hat, knocked):
    p.setPen(outline("#45456a", 3))
    p.setBrush(shade(186, 242, "#efb184", "#ac5461"))
    p.drawRoundedRect(QRectF(362, 189, 182, 56), 28, 28)
    p.setBrush(QColor("#fff1c5"))
    p.drawEllipse(QPointF(453, 192), 93, 21)
    p.setBrush(QColor("#79c9d7"))
    p.drawEllipse(QPointF(453, 193), 85, 15)
    if rise:
        p.save()
        p.setClipRect(QRectF(320, 40, 268, 161), Qt.IntersectClip)
        p.translate(454, 260 - 100 * rise)
        p.scale(.76, .76)
        paint_whale(p, hat=has_hat)
        p.restore()
    else:
        for x, y, r in ((423, 179, 11), (444, 160, 6), (467, 142, 14)):
            _bubble(p, x, y, r)
    p.setPen(outline("#ffdea6", 4))
    p.drawArc(QRectF(374, 204, 159, 27), 201 * 16, 138 * 16)
    if knocked:
        _bubble(p, 476, 279, 17)
        _bubble(p, 510, 261, 10)


def _bubble(p, x, y, r):
    p.setPen(outline("#e6feff", 2))
    p.setBrush(QColor(97, 210, 244, 118))
    p.drawEllipse(QPointF(x, y), r, r)
    p.setPen(outline("#ffffff", 3))
    p.drawArc(QRectF(x - .72 * r, y - .72 * r, 1.44 * r, 1.44 * r), 102 * 16, 48 * 16)


def _paper(p, complete, awake):
    p.save()
    p.translate(282, 291)
    p.rotate(-5)
    p.setPen(outline("#d9ad87", 2))
    p.setBrush(QColor("#fff7de"))
    p.drawRoundedRect(QRectF(-81, -44, 162, 88), 5, 5)
    p.setPen(outline("#c8e0df", 1))
    for y in range(-26, 36, 16):
        p.drawLine(-77, y, 77, y)
    p.setPen(outline("#ffa08e", 1))
    p.drawLine(-62, -42, -62, 42)
    p.translate(-62, -37)
    p.scale(.68, .68)
    paint_fish(p, complete, awake=awake)
    p.restore()


def _lost_item(p, shoe):
    if shoe:
        p.save()
        p.scale(.65, .65)
        paint_shoe(p, 1)
        p.restore()
    else:
        sparkle(p, 0, 0, 21)


class Stage(QWidget):
    changed = Signal()

    def __init__(self, received, knows_knock, drawing, lamp):
        super().__init__()
        self.shoes = "moon" in received
        self.hat = "sea" in received
        self.knows_knock = knows_knock
        self.drawing = drawing
        self.lamp = lamp or "star"
        self.second = False
        self.used_knock = False
        self.step = 0
        self.knocked = False
        self.setMinimumSize(336, 189)
        frame = next(FISH.glob(f"*/{IDLE}/f_0001.webp"), None)
        self.pet = QPixmap(str(frame)) if frame else QPixmap()
        self.motion = QVariantAnimation(self)
        self.motion.setStartValue(0.)
        self.motion.setEndValue(1.)
        self.motion.valueChanged.connect(self.update)

    def advance(self):
        self.go_to((self.step + 1) % 4)

    def go_to(self, step):
        self.motion.stop()
        self.knocked = False
        self.step = step
        if step == 0:
            self.used_knock = False
        self.motion.setDuration((2500 if self.second else 1700) if step == 3 else 500)
        if self.isVisible():
            self.motion.start()
        self.changed.emit()
        self.update()

    def knock(self):
        if self.step != 1 or not self.knows_knock:
            return
        if self.knocked:
            self.used_knock = True
            self.advance()
        else:
            self.knocked = True
            self.changed.emit()
            self.update()

    @property
    def scale(self):
        return min(self.width() / 640, self.height() / 360)

    @property
    def targets(self):
        return (LIGHT, BASIN, TRAIL) if self.second else (MOON, BASIN, SKETCH)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton or self.step == 3:
            return
        center = QPointF(self.width() / 2, self.height() / 2)
        point = (event.position() - center) / self.scale + QPointF(320, 180)
        if self.step == 1 and WATER.contains(point):
            self.knock()
        elif self.targets[self.step].contains(point):
            self.advance()

    def mouseDoubleClickEvent(self, event):
        # Qt turns the second press of a quick double knock into this event.
        self.mousePressEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if not self.step:
            self.motion.start()

    def hideEvent(self, event):
        self.motion.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            p.translate(self.width() / 2, self.height() / 2)
            p.scale(self.scale, self.scale)
            p.translate(-320, -180)
            mask = QPainterPath()
            mask.addRoundedRect(QRectF(0, 0, 640, 360), 12, 12)
            p.setClipPath(mask)
            if self.second:
                paint_fog(p, self)
            else:
                _backdrop(p, self.step == 3 and self.motion.currentValue() >= .9)
                self.paint_cast(p)
            if self.step < 3:
                p.setBrush(Qt.NoBrush)
                target = outline("#fffbd9", 2)
                target.setDashPattern([2, 4])
                p.setPen(target)
                p.drawRoundedRect(self.targets[self.step], 28, 28)
            _curtain(p, 1 if self.step else self.motion.currentValue())

    def paint_cast(self, p):
        t = self.motion.currentValue()
        end = self.step == 3
        returned = self.step == 0 or (end and t >= .9)
        p.save()
        p.translate(166, 120)
        p.scale(.74, .74)
        if end:
            p.rotate(8 * ease(t, .9, 1))
        paint_moon(p, shoes=self.shoes, dropped=not returned)
        if not self.shoes and returned:
            sparkle(p, 100, -59, 28)
        p.restore()
        rise = ease(t, 0, .8) if self.step == 2 else float(end)
        _basin(p, rise, self.hat and returned, self.knocked)
        if self.step == 1 and self.knows_knock:
            p.setPen(outline("#fffcd5", 2))
            for r in (30, 50, 72):
                p.drawEllipse(QPointF(480, 302), r, r * .2)
        if not self.pet.isNull():
            p.drawPixmap(QRectF(-58, 144, 353, 198), self.pet, QRectF(self.pet.rect()))
        else:
            # Old caches can still stage the scene with a tiny footlight.
            sparkle(p, 122, 279, 35)
        if not end:
            _paper(p, self.drawing == "complete", False)

        drop = ease(t, 0, 1) if self.step == 1 else 1
        home = ease(t, .25, .9) if end else 0
        x = 240 + 66 * drop * (1 - home)
        y = 76 + 101 * drop * (1 - home)
        if end:
            # Swim up beside the moon, then across the tips above its eyes.
            x += 35 * sin(pi * home)
            fx = 282 - 125 * ease(t, .36, .80) + 108 * ease(t, .81, .95)
            fy = 291 - 207 * ease(t, .03, .53) + 176 * ease(t, .9, 1)
            if not returned:
                p.setPen(outline("#fff9bc", 2))
                p.drawLine(QPointF(fx + 40, fy), QPointF(x, y + 13))
            p.save()
            p.translate(fx, fy)
            p.rotate(9 * sin(8 * pi * t))
            p.scale(.58, .58)
            p.translate(-100, -56)
            paint_fish(p, True, awake=True)
            p.restore()
        if not returned:
            p.save()
            p.translate(x, y)
            if self.step >= 2:
                p.save()
                p.translate(100 * (1 - rise), 18 * (1 - rise))
                p.scale(rise, rise)
                if self.hat:
                    p.translate(0, 16)
                    p.rotate(180 * rise)
                    p.scale(.73, .73)
                    paint_hat(p, marked=not self.shoes)
                else:
                    _bubble(p, 0, 0, 35)
                p.restore()
            _lost_item(p, self.shoes)
            p.restore()


class Theater(QDialog):
    def __init__(self, received: frozenset, knows_knock: bool, drawing: str, parent=None,
                 *, lamp="", second=False):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.resize(668, 478)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 12)
        layout.setSpacing(10)
        self.stage = Stage(received, knows_knock, drawing, lamp)
        layout.addWidget(self.stage, 1)
        self.line = QLabel(wordWrap=True, alignment=Qt.AlignCenter)
        layout.addWidget(self.line)
        # Leave room for the longer closing lines even at the smallest stage size.
        self.line.ensurePolished()
        self.line.setMinimumHeight(2 * self.line.fontMetrics().height())
        actions = QHBoxLayout()
        self.switch = QPushButton(objectName="quiet")
        self.switch.clicked.connect(lambda: self.change_act(not self.stage.second))
        actions.addWidget(self.switch)
        self.knock = QPushButton("敲敲水面")
        self.knock.clicked.connect(self.stage.knock)
        actions.addWidget(self.knock)
        self.to_chat = StoryButton(self, self.recap, result=QDialog.Accepted)
        actions.addWidget(self.to_chat)
        actions.addStretch()
        close = QPushButton("合上小剧场")
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        self.next_button = QPushButton(objectName="primary")
        self.next_button.setDefault(True)
        self.next_button.clicked.connect(self.stage.advance)
        actions.addWidget(self.next_button)
        layout.addLayout(actions)
        self.stage.changed.connect(self.cue)
        self.stage.motion.finished.connect(self.cue)
        self.change_act(second)

    def change_act(self, second):
        self.stage.second = second
        self.setWindowTitle("第二幕 · 雾里那一盏" if second else "退潮以后 · 谁把月亮晾起来了")
        self.switch.setText("回第一幕" if second else "去第二幕")
        self.switch.setToolTip("谁把月亮晾起来了" if second else "雾里那一盏")
        self.stage.setAccessibleName("小鱼灯、水盆和航线" if second else "月亮、鲸鱼的水盆和小鱼画稿")
        self.stage.go_to(0)
        self.next_button.setFocus()

    @property
    def recap(self) -> str:
        stage = self.stage
        if stage.second:
            return fog_recap(stage)
        item = "月亮的拖鞋" if stage.shoes else "掉下来的星星"
        boat = "纸帽" if stage.hat else "泡泡"
        fish = {"partial": "补好尾巴", "complete": "点上眼睛"}.get(stage.drawing, "刚画好")
        return f"刚才在海底剧场，小鲸鱼用{boat}接住了{item}，{fish}的小鱼把它送回了月亮身边。"

    def first_cue(self):
        stage = self.stage
        item = "拖鞋" if stage.shoes else "星星"
        catch = "纸帽翻过来就是船" if stage.hat else "泡泡也能当船"
        invitation = "点水盆叫鲸鱼" + ("，或者敲两下水面" if stage.knows_knock else "")
        finish = {"complete": "点上眼睛", "partial": "补上尾巴"}.get(stage.drawing, "画完这条小鱼")
        lines = (
            ("深深：晾衣绳上怎么挂了个月亮？轻轻碰一下。", "碰一碰月亮"),
            ("咚……水下有回声！再敲一下。" if stage.knocked else f"哎呀，{item}掉了！{invitation}。", "叫小鲸鱼"),
            (f"接住啦！{catch}。帮深深{finish}，送{item}回去。", finish),
            (f"小鱼把{item}送回去了。嘘，月亮好像又伸出了一只脚……", "再演一次"),
        )
        return lines[stage.step]

    def cue(self):
        stage = self.stage
        line, action = fog_cue(stage) if stage.second else self.first_cue()
        self.line.setText(line)
        if stage.step == 2 and self.knock.hasFocus():
            self.next_button.setFocus()
        self.knock.setVisible(stage.step == 1 and stage.knows_knock)
        self.knock.setText("再敲一下" if stage.knocked else "敲敲水面")
        finished = stage.step == 3 and stage.motion.currentValue() == 1.
        if finished:
            self.to_chat.set_story(self.recap)
        self.to_chat.setVisible(finished)
        self.next_button.setText(action)

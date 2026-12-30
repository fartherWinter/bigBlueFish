"""A brief call and response. Only explicit play arms the two visits."""

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QPainter
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from .actions import IDLE, LOOK
from .painting import ease, outline, shade
from .story_chat import StoryButton
from .story_store import store_setting
from .whale import drift_clock, swim

TAP = "原地敲击桌面互动"
KNOWN = "stories/knock/met"
HELLO = "嘘，小声一点。下面是它的天花板。"


def _remember(settings):
    return settings.value(KNOWN, False, bool) or store_setting(settings, KNOWN, True)


def _reply(p, visits, hat, seconds):
    """Draw the same two little bubbles, answer and visitor on both surfaces."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(outline("#538fb9", 3))
    p.setBrush(QColor(177, 235, 255, 200))
    p.drawEllipse(QPointF(0, 4), 87, 11)
    if visits == 2:
        t = seconds % 12
        nod = ease(t, 0, .23) - ease(t, .23, .56)
        hello = ease(t, .23, .56) - ease(t, .68, 1.07)
        p.translate(-12, -39 + 6 * nod)
        p.scale(.64, .64)
        p.rotate(-6 * nod)
        swim(p, seconds, hat=hat, stroke=nod + hello, curl=.8 * nod - .55 * hello,
             flick=nod, paddle=hello, blink=nod, joy=hello)
    else:
        bubbles = ((-25, -36, 16), (15, -70, 11)) if not visits else ((0, -59, 40),)
        for x, y, r in bubbles:
            p.setBrush(shade(y - r, y + r, "#fffaff", "#71cee7"))
            p.setPen(outline("#4680bd", 2))
            p.drawEllipse(QPointF(x, y), r, r)
            p.setPen(outline("#ffffff", 4))
            p.drawArc(QRectF(x - r * .7, y - r * .7, 1.4 * r, 1.4 * r), 95 * 16, 55 * 16)
    p.restore()


class Knock:
    def __init__(self, sprite):
        self.sprite = sprite
        self.timer = QTimer(sprite, singleShot=True)
        self.timer.timeout.connect(self.expire)
        self.active = self.waiting = False

    def start(self, hat):
        self.visits = 0
        self.hat = hat
        self.active = True
        self._tap()

    def _tap(self):
        self.waiting = False
        self.timer.stop()
        self.sprite.play(TAP, gesture=True, end=49, knocking=True)

    def next_action(self):
        if self.visits == 2:
            self.sprite.play(IDLE, knocking=True)
            return
        if not self.waiting:
            self.waiting = True
            self.outside = not self.sprite.geometry().contains(QCursor.pos())
            self.timer.start(12000)
        self.sprite.play(IDLE, knocking=True)

    def sense(self, point):
        if not self.waiting:
            return
        if not self.sprite.geometry().adjusted(-24, -24, 24, 24).contains(point):
            self.outside = True
        elif self.outside and self.sprite.geometry().contains(point):
            self.outside = False
            if not self.sprite.allow_attention() or self.sprite.calm:
                self.expire()
                return
            self.visits += 1
            if self.visits == 1:
                self._tap()
            else:
                self.waiting = False
                saved = _remember(self.sprite.settings)
                self.sprite.play(LOOK, gesture=True, end=65, knocking=True)
                self.sprite.say(HELLO if saved else "暗号没能保存，请从「敲敲海面」重试。")
                self.timer.start(5500)

    def cancel(self):
        if self.active:
            self.timer.stop()
            self.waiting = self.active = False
            self.sprite.update()

    def expire(self):
        if self.active and self.visits == 2:
            self.sprite.bubble.hide()
        self.cancel()
        self.sprite.play(IDLE)

    def paint(self, painter):
        painter.save()
        painter.translate(495, 311)
        elapsed = self.timer.interval() - self.timer.remainingTime()
        _reply(painter, self.visits, self.hat, elapsed / 1000)
        painter.restore()


class Water(QPushButton):
    def __init__(self, hat):
        super().__init__()
        self.hat = hat
        self.visits = 0
        self.drift = drift_clock(self)
        self.setMinimumSize(292, 172)
        self.setAccessibleName("轻敲水面")
        self.setDefault(True)

    def showEvent(self, event):
        super().showEvent(event)
        if self.visits == 2:
            self.drift.start()

    def hideEvent(self, event):
        self.drift.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        with QPainter(self) as p:
            p.translate(self.width() / 2, self.height() - 33 + (3 if self.isDown() else 0))
            p.scale(1.16, 1.16)
            _reply(p, self.visits, self.hat, self.drift.currentTime() / 1000)


class KnockCard(QDialog):
    """The accessible alternative also works when the pet ignores pointer input."""

    def __init__(self, settings, hat, parent=None):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("潮汐邮局 · 这次我来敲")
        self.settings = settings
        box = QVBoxLayout(self)
        self.water = Water(hat)
        self.water.clicked.connect(self.tap)
        box.addWidget(self.water)
        self.label = QLabel("轻点水面，或按空格敲一下。", alignment=Qt.AlignCenter)
        box.addWidget(self.label)
        row = QHBoxLayout()
        visitor = "戴着纸帽的小鲸鱼" if hat else "小鲸鱼"
        self.to_chat = StoryButton(self, f"我轻轻敲了两下水面，{visitor}就探出头来回应我了。")
        self.to_chat.hide()
        row.addWidget(self.to_chat)
        row.addStretch()
        close = QPushButton("合上")
        close.setAutoDefault(False)
        close.clicked.connect(self.accept)
        row.addWidget(close)
        box.addLayout(row)
        self.water.setFocus()

    def tap(self):
        self.water.visits = self.water.visits % 2 + 1
        self.to_chat.setVisible(self.water.visits == 2)
        if self.water.visits == 2:
            if self.water.isVisible():
                self.water.drift.start()
            self.label.setText(HELLO if _remember(self.settings) else "暗号没能保存，请再敲两下重试。")
        else:
            self.water.drift.stop()
            self.label.setText("咚！它回了一声。再敲一下？")
        self.water.update()

"""Quiet dives. Only a drawing explicitly kept by the user survives a restart."""

from functools import partial
from math import ceil
from time import monotonic

from PySide6.QtCore import QObject, QPointF, QRectF, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .painting import outline
from .story_chat import StoryButton


class Dive(QObject):
    changed = Signal()
    DRAWING = "stories/diving/drawing"

    def __init__(self, settings: QSettings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.share_story = None
        self.timer = QTimer(self, singleShot=True)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self._timeout)
        self.active = False
        self._paused = False
        self._seconds = None  # Untimed until the user chooses a duration.
        self._since = None

    @property
    def saved(self) -> str:
        value = self.settings.value(self.DRAWING, "")
        return value if value in ("partial", "complete") else ""

    def _remaining(self):
        if self._since is None:
            return self._seconds
        return max(0, self._seconds - (monotonic() - self._since))

    @property
    def ready(self) -> bool:
        return self.active and self._remaining() == 0

    def _run(self):
        if self.active and self._seconds and not self._paused:
            self._since = monotonic()
            self.timer.start(ceil(self._seconds * 1000))

    def start(self, minutes: int | None = None):
        if self.active or minutes not in (15, 25, None):
            return
        self.active = True
        self._seconds = minutes * 60 if minutes else None
        self._run()
        self.changed.emit()

    def _timeout(self):
        if self._since is None:
            return
        self._seconds = self._remaining()
        self._since = None
        if self.ready:
            self.changed.emit()
        else:
            self._run()

    def paused(self, enabled: bool):
        if self._paused == enabled:
            return
        self._paused = enabled
        if enabled:
            self.timer.stop()
            self._timeout()  # Fold elapsed time into the remaining budget before suspension.
        else:
            self._run()

    def close(self):
        self.timer.stop()
        self.active = False
        self._seconds = self._since = None

    def finish(self) -> str:
        if not self.active:
            return ""
        drawing = "complete" if self._seconds is None or self.ready else "partial"
        self.close()
        self.changed.emit()
        return drawing

    def add_menu(self, menu, parent):
        dive = menu.addMenu("陪我潜一会儿")
        if self.active:
            early = self._seconds is not None and not self.ready
            dive.addAction("小鱼画好啦" if self.ready else "深深正在画小鱼").setEnabled(False)
            label = "提前上浮，看看小画" if early else "上浮，看看小画"
            dive.addAction(label, partial(self._surface, parent))
        else:
            for minutes in (15, 25):
                dive.addAction(f"{minutes} 分钟", partial(self.start, minutes))
            dive.addAction("我叫你再上来", partial(self.start, None))
        if self.saved:
            dive.addSeparator()
            dive.addAction("看看收好的画", partial(self.review, parent))

    def review(self, parent):
        if self.saved:
            self._show(parent, self.saved)

    def _surface(self, parent):
        drawing = self.finish()
        if drawing:
            self._show(parent, drawing, new=True)

    def _show(self, parent, drawing, *, new=False):
        old = self.saved
        dialog = Drawing(drawing == "complete", new, bool(old), parent)
        dialog.to_chat.share = self.share_story
        accepted = dialog.exec() == QDialog.Accepted
        dialog.deleteLater()
        if not new or not accepted:
            return
        self.settings.setValue(self.DRAWING, drawing)
        self.settings.sync()
        if self.settings.status() != QSettings.NoError:
            if old:
                self.settings.setValue(self.DRAWING, old)
            else:
                self.settings.remove(self.DRAWING)
            QMessageBox.warning(parent, "深深的小画", "没能收好这张画，请检查本机设置文件是否可写。")
            return
        self.changed.emit()

    def paint(self, painter: QPainter):
        if self.active:
            painter.save()
            painter.translate(470, 310)
            _lantern(painter, self.ready)
            painter.restore()


def paint_fish(painter: QPainter, complete: bool, *, awake: bool = False):
    """A little left-facing fish on a transparent 200 × 112 canvas."""
    p = painter
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    ink = outline("#295371", 4)
    p.setPen(ink)
    p.setBrush(Qt.NoBrush)
    if complete:
        tail = QPainterPath(QPointF(139, 49))
        tail.cubicTo(167, 30, 205, 9, 187, 42)
        tail.quadTo(179, 55, 190, 74)
        tail.cubicTo(209, 111, 152, 74, 138, 67)
        tail.closeSubpath()
        p.fillPath(tail, QColor("#ff9987"))
        p.drawPath(tail)
        p.setPen(outline("#c25f5a", 2.5))
        p.drawLine(157, 53, 172, 42)
        p.drawLine(158, 61, 175, 71)

    fin = QPainterPath(QPointF(62, 26))
    fin.cubicTo(64, 16, 102, -13, 103, 17)
    fin.lineTo(110, 28)
    p.fillPath(fin, QColor("#75c7c1"))
    p.strokePath(fin, ink)
    body = QPainterPath(QPointF(145, 49))
    body.cubicTo(103, 6, 39, 10, 12, 46)
    body.cubicTo(-18, 91, 75, 120, 144, 67)
    if complete:
        body.quadTo(151, 59, 145, 49)
    water = QLinearGradient(0, 21, 0, 98)
    water.setColorAt(0, QColor("#65c5cf"))
    water.setColorAt(.7, QColor("#b3eddc"))
    water.setColorAt(1, QColor("#fff4c8"))
    p.fillPath(body, water)
    p.strokePath(body, ink)
    p.setBrush(QColor("#fffbe1"))
    p.setPen(Qt.NoPen)
    for x, y, r in ((61, 34, 4), (77, 37, 3), (91, 32, 2)):
        p.drawEllipse(QPointF(x, y), r, r)
    p.setBrush(QColor("#f69581"))
    p.drawEllipse(QPointF(43, 66), 10, 5)
    p.setPen(ink)
    if awake:
        p.setBrush(ink.brush())
        p.drawEllipse(QPointF(38, 52), 5, 6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(36, 50), 2, 2)
    else:
        p.drawArc(30, 41, 17, 15, 200 * 16, 137 * 16)
    p.setPen(ink)
    p.drawArc(7, 55, 16, 14, 235 * 16, 106 * 16)
    fin = QPainterPath(QPointF(76, 67))
    fin.cubicTo(83, 87, 126, 83, 104, 65)
    fin.quadTo(92, 55, 86, 58)
    p.fillPath(fin, QColor("#ffb47b"))
    p.strokePath(fin, ink)
    p.restore()


def _lantern(p, ready):
    p.setRenderHint(QPainter.Antialiasing)
    glow = QRadialGradient(0, 0, 47)
    glow.setColorAt(0, QColor("#ffdc87"))
    glow.setColorAt(1, QColor(255, 220, 135, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(glow)
    p.drawEllipse(QPointF(), 47, 47)
    rim = outline("#365168", 3)
    p.setPen(rim)
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(0, -23), 12, 14)
    p.setBrush(QColor("#fff2b2" if ready else "#ffcc68"))
    p.drawRoundedRect(QRectF(-21, -21, 42, 42), 14, 14)
    p.setBrush(QColor("#549da3"))
    p.drawRoundedRect(QRectF(-17, -26, 34, 8), 4, 4)
    p.drawRoundedRect(QRectF(-19, 18, 38, 9), 4, 4)
    if ready:
        p.translate(-18, -10)
        p.scale(.18, .18)
        paint_fish(p, True, awake=True)
    else:
        p.setPen(outline("#c9713c", 2))
        p.setBrush(QColor("#fffcdb"))
        p.drawEllipse(QPointF(), 5, 6)


class _Sketch(QWidget):
    def __init__(self, complete):
        super().__init__()
        self.complete = complete
        self.setAccessibleName("一条小鱼，尾巴是珊瑚色的" if complete else "还没画上尾巴的小鱼")
        self.setMinimumSize(254, 128)

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            w, h = self.width(), self.height()
            p.setPen(outline("#ebdfc7", 1))
            p.setBrush(QColor("#fff9e9"))
            p.drawRoundedRect(QRectF(.5, .5, w - 1, h - 1), 12, 12)
            p.setPen(outline("#cce4e6", 1))
            for y in range(22, h - 8, 19):
                p.drawLine(7, y, w - 7, y)
            p.setPen(outline("#ffbbad", 1))
            p.drawLine(21, 6, 21, h - 6)
            p.translate(w / 2, h / 2)
            scale = min(w / 300, h / 156)
            p.scale(scale, scale)
            p.rotate(-6)
            p.setPen(outline("#4e9bb1", 2.5))
            p.setBrush(QColor("#e6fbfa"))
            for x, y, r in ((-103, -18, 5), (-117, -41, 9), (-94, -61, 3)):
                p.drawEllipse(QPointF(x, y), r, r)
            p.translate(-88, -56)
            paint_fish(p, self.complete)


class Drawing(QDialog):
    def __init__(self, complete, new, replacing, parent=None):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("深深的小画")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        caption = "我也写完了。它本来是个句号。" if complete else "尾巴下次补。"
        layout.addWidget(_Sketch(complete), 1)
        layout.addWidget(QLabel(caption, alignment=Qt.AlignCenter))
        if new and replacing:
            layout.addWidget(QLabel("只留一张，收好这张会替换上次的小画。", objectName="subtle"))
        buttons = QHBoxLayout()
        story = "下潜时，深深画了一条尾巴是珊瑚色的小鱼。" if complete else "下潜时，深深画了一条还没补上尾巴的小鱼。"
        self.to_chat = StoryButton(self, story)
        buttons.addWidget(self.to_chat)
        buttons.addStretch()
        if new:
            dismiss = QPushButton("不保存", objectName="quiet")
            dismiss.clicked.connect(self.reject)
            buttons.addWidget(dismiss)
        keep = QPushButton("收好" if new else "合上", objectName="primary")
        keep.clicked.connect(self.accept)
        keep.setDefault(True)
        buttons.addWidget(keep)
        layout.addLayout(buttons)
        keep.setFocus()
        self.resize(348, 298 if new and replacing else 268)

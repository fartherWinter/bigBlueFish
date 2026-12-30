"""The journal is a view of the original keepsakes, not a second inventory."""

from functools import partial

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .diving import paint_fish
from .lantern import NAMES, paint_lantern
from .painting import outline, shade, sparkle
from .postcards import paint_hat, paint_moon, paint_whale

NOTES = {
    "star": "让今晚的流星有个落脚的地方。",
    "hat": "小鲸鱼的帽子，借来装一点光。",
    "partial": "尾巴空着，正好让光游出去。",
    "complete": "风一吹，珊瑚色的尾巴就醒了。",
}


class LampPreview(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(152)

    def preview(self, kind, hung):
        self.kind = kind
        self.title = NAMES[kind] + "灯"
        self.state = "已挂起" if kind == hung else "试灯"
        self.setAccessibleName(f"{self.state} · {self.title}。{NOTES[kind]}")
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            w = self.width()
            sky = QPainterPath()
            sky.addRoundedRect(QRectF(self.rect()), 14, 14)
            p.setClipPath(sky)
            p.fillPath(sky, shade(0, 119, "#142649", "#446788"))
            p.fillRect(0, 119, w, 33, shade(119, 152, "#41889d", "#205572"))
            for i in range(20):
                x = (i * 97 + 17) % w
                y = 125 + (i * 17) % 26
                p.setPen(outline("#70b1bf", 1.5))
                p.drawLine(x, y, x + 8 + i % 9, y)
            p.setPen(outline("#ffda86", 2))
            p.drawLine(w - 86, 0, w - 86, 23)
            for i in range(28):
                x, y = (i * 179 + 49) % w, (i * 43 + 12) % 115
                if x > 230 or y < 16 or y > 101:
                    sparkle(p, x, y, 2 + i % 3, "#ffeca6")
            p.save()
            p.translate(w - 86, 69)
            p.scale(.83, .83)
            paint_lantern(p, self.kind)
            p.restore()
            p.setPen(outline("#ffe2a3", 2))
            for y, stretch in ((124, 26), (130, 14), (137, 19), (143, 6)):
                p.drawLine(w - 86 - stretch, y, w - 86 + stretch, y)
            font = self.font()
            for label, size, y, color in ((self.state, 12, 37, "#ffda96"),
                                          (self.title, 24, 69, "#fffbe7"),
                                          (NOTES[self.kind], 13, 94, "#dceef6")):
                font.setPixelSize(size)
                font.setBold(size == 24)
                p.setFont(font)
                p.setPen(QColor(color))
                p.drawText(22, y, label)


def _souvenir(kind):
    image = QPixmap(96, 72)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(48, 36)
        if kind == "moon":
            p.scale(.34, .34)
            paint_moon(p)
        elif kind == "sea":
            p.translate(0, 9)
            p.scale(.62, .62)
            paint_hat(p)
        elif kind == "whale":
            p.translate(-6, 0)
            p.scale(.32, .32)
            paint_whale(p, hat=False)
        else:
            p.scale(.42, .42)
            p.translate(-100 if kind == "complete" else -74, -56)
            paint_fish(p, kind == "complete")
    image.setDevicePixelRatio(2)
    return QIcon(image)


class Journal(QDialog):
    def __init__(self, parent, has_hat, drawing, hung, save):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("深深 · 潮汐手账")
        self.choice = None
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(18, 16, 18, 16)
        self.body.setSpacing(12)
        self.body.addWidget(QLabel("潮汐手账", objectName="heading"))
        self.hung = hung
        self.save = save
        self.preview = LampPreview()
        self.body.addWidget(self.preview)
        controls = QHBoxLayout()
        controls.setSpacing(4)
        self.shades = QButtonGroup(self)
        for kind in ("star", "hat" if has_hat else "", drawing):
            if not kind:
                continue
            option = QPushButton(NAMES[kind], objectName="mode", checkable=True)
            option.setAutoDefault(False)
            option.setChecked(kind == (hung or "star"))
            option.clicked.connect(partial(self.select, kind))
            self.shades.addButton(option)
            controls.addWidget(option)
        controls.addStretch()
        self.remove = QPushButton("收起", objectName="quiet")
        self.remove.setAutoDefault(False)
        self.remove.clicked.connect(lambda: self.apply_lamp(""))
        controls.addWidget(self.remove)
        self.hang = QPushButton(objectName="primary")
        self.hang.setAutoDefault(False)
        self.hang.clicked.connect(lambda: self.apply_lamp(self.preview.kind))
        controls.addWidget(self.hang)
        self.body.addLayout(controls)
        self.feedback = QLabel(objectName="subtle", wordWrap=True)
        self.body.addWidget(self.feedback)
        self.select(hung or "star")
        self.note = QLabel("把第一架纸飞机寄出去，或是先去看看海底。", objectName="subtle", wordWrap=True)
        self.body.addWidget(self.note)
        self.entries = QGridLayout()
        self.entries.setSpacing(8)
        self.body.addLayout(self.entries)
        self.actions = QHBoxLayout()
        self.actions.addStretch()
        close = QPushButton("合上手账")
        close.clicked.connect(self.reject)
        self.actions.addWidget(close)
        self.body.addLayout(self.actions)
        self.setMinimumWidth(440)

    def select(self, kind):
        self.preview.preview(kind, self.hung)
        self.remove.setVisible(bool(self.hung))
        self.hang.setText("换这盏" if self.hung else "挂起来")
        self.hang.setVisible(self.hung != kind)
        if not self.hung:
            self.feedback.setText("挂起一盏灯，在「接住流星」和第二幕里再见。")
        elif self.hung != kind:
            self.feedback.setText(f"现在挂着{NAMES[self.hung]}灯。试好后点「换这盏」。")
        else:
            self.feedback.setText("手动点播「接住流星」时，留意深深身边的灯。")

    def apply_lamp(self, kind):
        if not self.save(kind):
            self.feedback.setText("灯没能保存，请检查设置文件是否可写，再试一次。")
            return
        self.hung = kind
        self.select(self.preview.kind)

    def _choose(self, callback):
        self.choice = callback
        self.accept()

    def add_entry(self, kind, title, callback):
        self.note.setText("点一件收好的小东西，回到那天的海边。")
        button = QPushButton(_souvenir(kind), title)
        button.setIconSize(QSize(48, 36))
        button.clicked.connect(partial(self._choose, callback))
        self.entries.addWidget(button, *divmod(self.entries.count(), 2))

    def add_action(self, title, callback):
        button = QPushButton(title)
        button.clicked.connect(partial(self._choose, callback))
        self.actions.insertWidget(0, button)

    def addresses(self, routes):
        button = QPushButton("寄一封信")
        menu = QMenu(button)
        for title, callback in routes:
            menu.addAction(title, partial(self._choose, callback))
        button.setMenu(menu)
        self.actions.insertWidget(0, button)

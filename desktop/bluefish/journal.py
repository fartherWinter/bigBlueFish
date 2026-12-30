"""The journal is a view of the original keepsakes, not a second inventory."""

from functools import partial

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .diving import paint_fish
from .harbor import glint, glow, harbor
from .lantern import NAMES, paint_lantern
from .painting import outline, star
from .postcards import paint_hat, paint_moon, paint_whale
from .stars import COLORS

NOTES = {
    "star": "让今晚的流星有个落脚的地方。",
    "hat": "小鲸鱼的帽子，借来装一点光。",
    "partial": "尾巴空着，正好让光游出去。",
    "complete": "风一吹，珊瑚色的尾巴就醒了。",
}


class LampPreview(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(164)

    def preview(self, kind, hung):
        self.kind = kind
        self.title = NAMES[kind] + "灯"
        self.state = "已挂起" if kind == hung else "试灯"
        self.setAccessibleName(f"{self.state} · {self.title}。{NOTES[kind]}")
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            w = self.width()
            p.fillRect(self.rect(), QColor("#0c1b41"))
            p.save()
            p.translate(w, -16)
            p.scale(-.66, .66)
            p.drawImage(0, 0, harbor())
            p.restore()
            veil = QLinearGradient(w - 425, 0, w - 85, 0)
            veil.setColorAt(0, QColor("#0c1b41"))
            veil.setColorAt(.45, QColor("#eb10244a"))
            veil.setColorAt(1, QColor("#09142930"))
            p.fillRect(self.rect(), veil)
            p.setPen(outline("#ffda86", 2))
            p.drawLine(w - 86, 0, w - 86, 23)
            glint(p, 165, 37, 5)
            glint(p, 173, 28, 2.6)
            p.save()
            p.translate(w - 86, 74)
            p.scale(.95, .95)
            paint_lantern(p, self.kind)
            p.restore()
            for y, stretch in ((139, 26), (145, 14), (152, 19), (158, 6)):
                glow(p, w - 86, y, stretch, "#eeffdc86", 2)
            font = self.font()
            for label, size, y, color in (("潮汐手账", 28, 52, "#fff9e6"),
                                          (f"{self.title}  ·  {self.state}", 15, 97, "#ffda96"),
                                          (NOTES[self.kind], 13, 124, "#dceef6")):
                font.setPixelSize(size)
                font.setBold(size >= 15)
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
        elif kind == "stars":
            star(p, -23, 6, 16, -12, color=COLORS[0])
            star(p, 23, 6, 16, 12, color=COLORS[2])
            star(p, 0, -6, 20, color=COLORS[1])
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
        self.setStyleSheet("""
            QPushButton#mode {padding:5px 12px;}
            QPushButton#play {padding:7px 9px;}
            QPushButton#keepsake {text-align:left; padding:6px 12px; border-radius:10px;}
            QLabel#heading {font-size:16px;}
            QLabel#subtle {font-size:13px;}
        """)
        self.choice = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(self.scroll)
        sheet = QFrame(objectName="settingsBody")
        self.scroll.setWidget(sheet)
        page = QVBoxLayout(sheet)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(0)
        self.preview = LampPreview()
        page.addWidget(self.preview)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(22, 16, 22, 18)
        self.body.setSpacing(9)
        page.addLayout(self.body)
        self.suggestion = QHBoxLayout()
        self.body.addLayout(self.suggestion)
        rule = QFrame(objectName="rule")
        rule.setFixedHeight(1)
        self.body.addWidget(rule)
        self.hung = hung
        self.save = save
        controls = QHBoxLayout()
        controls.setSpacing(8)
        controls.addWidget(QLabel("灯罩", objectName="heading"))
        shades = QFrame(objectName="modes")
        options = QHBoxLayout(shades)
        options.setContentsMargins(3, 3, 3, 3)
        options.setSpacing(1)
        self.shades = QButtonGroup(self)
        for kind in ("star", "hat" if has_hat else "", drawing):
            if not kind:
                continue
            option = QPushButton(NAMES[kind], objectName="mode", checkable=True)
            option.setAutoDefault(False)
            option.setChecked(kind == (hung or "star"))
            option.clicked.connect(partial(self.select, kind))
            self.shades.addButton(option)
            options.addWidget(option)
        controls.addWidget(shades)
        controls.addStretch()
        self.remove = QPushButton("收起", objectName="quiet")
        self.remove.setAutoDefault(False)
        self.remove.clicked.connect(lambda: self.apply_lamp(""))
        controls.addWidget(self.remove)
        self.hang = QPushButton(objectName="play")
        self.hang.setAutoDefault(False)
        self.hang.clicked.connect(lambda: self.apply_lamp(self.preview.kind))
        controls.addWidget(self.hang)
        self.body.addLayout(controls)
        self.feedback = QLabel(objectName="subtle", wordWrap=True)
        self.body.addWidget(self.feedback)
        self.select(hung or "star")
        self.body.addSpacing(6)
        self.post = QHBoxLayout()
        self.post.addWidget(QLabel("潮汐邮局", objectName="heading"))
        self.post.addStretch()
        self.body.addLayout(self.post)
        self.note = QLabel("寄出一架纸飞机，明天来这里拆回信。", objectName="subtle", wordWrap=True)
        self.body.addWidget(self.note)
        self.collection = QLabel("海边收藏", objectName="heading")
        self.collection.hide()
        self.body.addWidget(self.collection)
        self.entries = QGridLayout()
        self.entries.setSpacing(8)
        self.entries.setColumnStretch(0, 1)
        self.entries.setColumnStretch(1, 1)
        self.body.addLayout(self.entries)
        self.body.addStretch()
        rule = QFrame(objectName="rule")
        rule.setFixedHeight(1)
        self.body.addWidget(rule)
        self.body.addSpacing(3)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(6)
        close = QPushButton("合上手账", objectName="quiet")
        close.clicked.connect(self.reject)
        self.actions.addWidget(close)
        self.actions.addStretch()
        self.body.addLayout(self.actions)
        self.setMinimumWidth(468)

    def sizeHint(self):
        page = self.scroll.widget().sizeHint()
        screen = self.screen().availableGeometry()
        return QSize(max(514, page.width()), min(page.height(), screen.height() - 72))

    def showEvent(self, event):
        super().showEvent(event)
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)

    def select(self, kind):
        self.preview.preview(kind, self.hung)
        self.remove.setVisible(self.hung == kind)
        self.hang.setText("换这盏" if self.hung else "挂起来")
        self.hang.setVisible(self.hung != kind)
        if not self.hung:
            self.feedback.setText("挂起后，「接住流星」和第二幕都会亮起这盏灯。")
        elif self.hung != kind:
            self.feedback.setText(f"第二幕仍会用{NAMES[self.hung]}灯。点「换这盏」换成{NAMES[kind]}灯。")
        else:
            self.feedback.setText("这盏灯会在第二幕和手动点播的「接住流星」里亮起。")

    def apply_lamp(self, kind):
        if not self.save(kind):
            self.feedback.setText("灯没能保存，请检查设置文件是否可写，再试一次。")
            return
        self.hung = kind
        self.select(self.preview.kind)

    def _choose(self, callback):
        self.choice = callback
        self.accept()

    def suggest(self, text, title, callback):
        self.suggestion.addWidget(QLabel(text, objectName="section", wordWrap=True), 1)
        self.next_button = QPushButton(title, objectName="primary")
        self.next_button.setAccessibleDescription(text)
        self.next_button.clicked.connect(partial(self._choose, callback))
        self.next_button.setDefault(True)
        self.next_button.setFocus()
        self.suggestion.addWidget(self.next_button)

    def add_entry(self, kind, title, callback):
        self.collection.show()
        button = QPushButton(_souvenir(kind), title, objectName="keepsake")
        button.setIconSize(QSize(48, 36))
        button.clicked.connect(partial(self._choose, callback))
        self.entries.addWidget(button, *divmod(self.entries.count(), 2))

    def add_action(self, title, callback):
        button = QPushButton(title, objectName="play")
        button.clicked.connect(partial(self._choose, callback))
        self.actions.addWidget(button)

    def mail_status(self, text):
        self.note.setText(text)

    def addresses(self, routes):
        button = QPushButton("寄一封信")
        menu = QMenu(button)
        for title, callback in routes:
            menu.addAction(title, partial(self._choose, callback))
        button.setMenu(menu)
        self.post.addWidget(button)

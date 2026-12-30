"""A local album of the star routes the player chose to keep."""

import json
from dataclasses import dataclass
from datetime import date
from itertools import permutations
from pathlib import Path

from PySide6.QtCore import QIODevice, QSaveFile, QStandardPaths, Qt
from PySide6.QtGui import QImage, QPainter, QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .starindex import StarIndex
from .starprint import paint_card
from .starreplay import StarReplay
from .stars import FIGURES, NAMES, constellation, star_recap
from .story_chat import StoryButton
from .whale import drift_clock

STARBOOK = "stories/starbook/v1"


@dataclass(frozen=True)
class StarCard:
    route: tuple[int, int, int]
    day: date
    hat: bool

    @property
    def name(self):
        return constellation(self.route)

    @property
    def route_id(self):
        return "".join(str(i + 1) for i in self.route)

    def export(self, path):
        image = QImage(2160, 1440, QImage.Format_RGB32)
        with QPainter(image) as p:
            p.scale(3, 3)
            paint_card(p, self)
        target = QSaveFile(str(path))
        return (target.open(QIODevice.WriteOnly) and image.save(target, "PNG")
                and target.commit())


def read_cards(raw):
    if raw is None:
        return ()
    if not isinstance(raw, str):
        raise TypeError("Invalid star album")
    rows = json.loads(raw)
    if not isinstance(rows, list):
        raise TypeError("Invalid star album")
    cards = []
    seen = set()
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("Invalid star card")
        route, day, hat = row
        if (not isinstance(route, list) or len(route) != 3
                or not all(type(i) is int and 0 <= i < len(NAMES) for i in route)
                or len(set(route)) != 3 or tuple(route) in seen
                or not isinstance(day, str) or not isinstance(hat, bool)):
            raise ValueError("Invalid star card")
        seen.add(tuple(route))
        cards.append(StarCard(tuple(route), date.fromisoformat(day), hat))
    return tuple(cards)


class StarAlbum:
    def __init__(self, raw, store):
        self.store = store
        try:
            self.cards = read_cards(raw)
        except (TypeError, ValueError):
            self.cards = None  # Leave unfamiliar records untouched, as with the post office.

    def find(self, route):
        return next((card for card in self.cards if card.route == route), None)

    def missing(self):
        saved = {card.route for card in self.cards}
        routes = {name: [] for name in FIGURES}
        for route in permutations(range(len(NAMES)), 3):
            if route not in saved:
                routes[constellation(route)].append(route)
        return routes

    def save(self, cards):
        if self.cards is None:
            return False
        rows = [(card.route, card.day.isoformat(), card.hat) for card in cards]
        if not self.store(cards, json.dumps(rows) if rows else None):
            return False
        self.cards = cards
        return True


class CardView(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(450, 300)
        self.drift = drift_clock(self)

    def showEvent(self, event):
        super().showEvent(event)
        self.drift.start()

    def hideEvent(self, event):
        self.drift.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        with QPainter(self) as p:
            scale = min(self.width() / 720, self.height() / 480)
            p.translate(self.width() / 2, self.height() / 2)
            p.scale(scale, scale)
            p.translate(-360, -240)
            p.setClipRect(0, 0, 720, 480)
            paint_card(p, self.card, self.drift.currentTime() / 1000)


class StarBook(QDialog):
    def __init__(self, album, card=None, parent=None):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("深深 · 潮汐星图册")
        self.resize(756, 614)
        self.album = album
        self.sail_card = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 12, 18, 14)
        layout.setSpacing(10)
        heading = QHBoxLayout()
        heading.addWidget(QLabel("潮汐星图册", objectName="heading"))
        self.browse = QPushButton("星图目录")
        self.browse.clicked.connect(self.open_index)
        heading.addWidget(self.browse)
        self.replay = QPushButton("重温星路", objectName="quiet")
        self.replay.clicked.connect(self.open_replay)
        heading.addWidget(self.replay)
        heading.addStretch()
        self.previous = QPushButton("上一张", objectName="quiet")
        self.previous.clicked.connect(lambda: self.turn(-1))
        self.page = QLabel(alignment=Qt.AlignCenter, objectName="section")
        self.following = QPushButton("下一张", objectName="quiet")
        self.following.clicked.connect(lambda: self.turn(1))
        heading.addWidget(self.previous)
        heading.addWidget(self.page)
        heading.addWidget(self.following)
        layout.addLayout(heading)
        self.view = CardView()
        layout.addWidget(self.view, 1)
        self.note = QLabel(objectName="subtle", wordWrap=True, textFormat=Qt.PlainText)
        layout.addWidget(self.note)
        actions = QHBoxLayout()
        close = QPushButton("合上图册", objectName="quiet")
        close.clicked.connect(self.reject)
        remove = QPushButton("移出图册", objectName="danger")
        remove.clicked.connect(self.remove)
        self.sail = QPushButton("按图出航")
        self.sail.setToolTip("在第三幕《星潮夜航》里沿这张星图出发")
        self.sail.clicked.connect(self.set_sail)
        self.to_chat = StoryButton(self, "")
        self.export = QPushButton("保存图片…", objectName="primary")
        self.export.clicked.connect(self.save_image)
        actions.addWidget(close)
        actions.addWidget(remove)
        actions.addStretch()
        actions.addWidget(self.sail)
        actions.addWidget(self.to_chat)
        actions.addWidget(self.export)
        layout.addLayout(actions)
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
            button.setAutoDefault(False)
        QShortcut(Qt.Key_Left, self, activated=lambda: self.turn(-1))
        QShortcut(Qt.Key_Right, self, activated=lambda: self.turn(1))
        self.index = album.cards.index(card) if card else 0
        self.turn(0)

    def set_sail(self):
        self.sail_card = self.view.card
        self.accept()

    def open_index(self):
        panel = StarIndex(self.album.cards, self.index, self)
        self.view.drift.setPaused(True)
        if panel.exec():
            self.index = panel.grid.currentRow()
            self.turn(0)
        panel.deleteLater()
        self.view.drift.setPaused(False)

    def open_replay(self):
        replay = StarReplay(self.view.card, self)
        self.view.drift.setPaused(True)
        replay.exec()
        replay.deleteLater()
        self.view.drift.setPaused(False)

    def turn(self, step):
        count = len(self.album.cards)
        self.index = (self.index + step) % count
        self.previous.setEnabled(count > 1)
        self.following.setEnabled(count > 1)
        self.page.setText(f"{self.index + 1} / {count}")
        card = self.album.cards[self.index]
        self.view.card = card
        story = star_recap(card.route)
        self.view.setAccessibleName(f"{card.day.isoformat()} · {story}")
        self.view.update()
        self.to_chat.set_story(story)
        self.note.setToolTip("")
        self.note.setText("左右键翻页   ·   可保存 2160 × 1440 PNG 图片" if count > 1
                          else "可保存 2160 × 1440 PNG 图片")

    def remove(self):
        card = self.view.card
        answer = QMessageBox.question(self, "移出图册", f"移出这张{card.name}？已导出的图片会保留。",
                                      QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        self.note.setToolTip("")
        if not self.album.save(tuple(c for c in self.album.cards if c != card)):
            self.note.setText("未能移出，请检查设置文件是否可写。")
        elif not self.album.cards:
            self.reject()
        else:
            self.turn(0)

    def save_image(self):
        card = self.view.card
        name = f"{card.name}-{card.day.isoformat()}-{card.route_id}.png"
        path = Path(QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)) / name
        dialog = QFileDialog(self, "保存星图", str(path), "PNG 图片 (*.png)")
        dialog.setAcceptMode(QFileDialog.AcceptSave)
        dialog.setDefaultSuffix("png")
        if dialog.exec():
            target = Path(dialog.selectedFiles()[0])
            self.note.setToolTip("")
            if target.suffix.lower() != ".png":
                self.note.setText("请使用 .png 扩展名保存星图。")
            elif card.export(target):
                text = self.note.fontMetrics().elidedText(f"已保存到 {target}", Qt.ElideMiddle, self.view.minimumWidth())
                self.note.setText(text)
                self.note.setToolTip(str(target))
            else:
                self.note.setText("图片没能保存，请换一个可写的位置再试。")
        dialog.deleteLater()

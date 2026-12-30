"""Jump to a saved constellation without changing the order of the album."""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from .starprint import thumbnail
from .stars import FIGURES, NAMES


class StarIndex(QDialog):
    def __init__(self, cards, current, parent):
        super().__init__(parent)
        self.setWindowTitle("潮汐星图册 · 星图目录")
        self.resize(694, 490)
        self.setMinimumSize(480, 354)
        self.cards = cards
        self.current = current
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        filters = QFrame(objectName="modes")
        tabs = QHBoxLayout(filters)
        tabs.setContentsMargins(4, 4, 4, 4)
        self.group = QButtonGroup(self)
        for i, name in enumerate(("全部", *FIGURES)):
            count = len(cards) if not i else sum(c.name == name for c in cards)
            tab = QPushButton(f"{name}  {count}", objectName="mode", checkable=True)
            tab.setChecked(not i)
            tab.setEnabled(bool(count))
            tab.setAutoDefault(False)
            tab.setCursor(Qt.PointingHandCursor)
            self.group.addButton(tab, i)
            tabs.addWidget(tab)
        layout.addWidget(filters)
        self.grid = QListWidget(viewMode=QListWidget.IconMode, movement=QListWidget.Static,
                                resizeMode=QListWidget.Adjust, uniformItemSizes=True)
        self.grid.setAccessibleName("收藏的星图")
        self.grid.setIconSize(QSize(200, 172))
        self.grid.setSpacing(3)
        self.grid.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.grid.viewport().setCursor(Qt.PointingHandCursor)
        for card in cards:
            image = thumbnail(card)
            icon = QIcon(image)
            icon.addPixmap(image, QIcon.Selected)
            item = QListWidgetItem(icon, "", self.grid)
            item.setSizeHint(QSize(212, 184))
            route = "、".join(NAMES[i] for i in card.route)
            label = f"{card.name} · {card.day.isoformat()} · {route}"
            item.setData(Qt.AccessibleTextRole, label)
            item.setToolTip(label)
        layout.addWidget(self.grid, 1)
        footer = QHBoxLayout()
        footer.addWidget(QLabel("按方向键选择，回车打开。", objectName="subtle"))
        footer.addStretch()
        back = QPushButton("返回原卡", objectName="quiet", autoDefault=False)
        back.clicked.connect(self.reject)
        footer.addWidget(back)
        open_card = QPushButton("打开星图", objectName="primary", default=True)
        open_card.clicked.connect(self.accept)
        for button in (back, open_card):
            button.setCursor(Qt.PointingHandCursor)
        footer.addWidget(open_card)
        layout.addLayout(footer)
        self.grid.itemClicked.connect(self.accept)
        self.grid.itemActivated.connect(self.accept)
        self.group.idClicked.connect(self.select)
        self.select(0)

    def select(self, group):
        name = ("", *FIGURES)[group]
        for i, card in enumerate(self.cards):
            self.grid.item(i).setHidden(bool(name) and card.name != name)
        row = self.current
        if self.grid.item(row).isHidden():
            row = next(i for i, c in enumerate(self.cards) if c.name == name)
        self.grid.setCurrentRow(row)
        self.grid.scrollToItem(self.grid.currentItem())
        self.grid.setFocus()

"""Scrub a saved route using the live fishing scene and its stroke timing."""

from PySide6.QtCore import QAbstractAnimation, QSignalBlocker, Qt, QVariantAnimation
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from .stars import CHASE_MS, NAMES, StarScene

GAP = 480
LENGTH = sum(CHASE_MS) + len(CHASE_MS) * GAP + 1500


class ReplayScene(StarScene):
    def __init__(self, card):
        super().__init__(card.hat)
        self.route = card.route
        self.seek(0)

    def seek(self, ms):
        self.seconds = ms / 1000
        for i, duration in enumerate(CHASE_MS):
            ms -= GAP
            if ms < duration:
                break
            ms -= duration
        else:
            i = len(self.route)
        self.caught = list(self.route[:i])
        self.selected = self.route[-1] if self.complete else self.route[i]
        self.busy = not self.complete and ms >= 0
        self.elapsed = ms / 1000 if self.busy else 0
        self.update()

    def paintEvent(self, event):
        self.draw(self.seconds, self.elapsed)


class StarReplay(QDialog):
    def __init__(self, card, parent):
        super().__init__(parent)
        self.setWindowTitle(f"重温星路 · {card.name}")
        self.resize(688, 518)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.scene = ReplayScene(card)
        self.scene.setAccessibleName(f"{card.name} · " + "、".join(NAMES[i] for i in card.route))
        layout.addWidget(self.scene, 1)
        details = QVBoxLayout()
        details.setContentsMargins(18, 4, 18, 14)
        layout.addLayout(details)
        caption = QHBoxLayout()
        caption.addWidget(QLabel(card.name, objectName="heading"))
        caption.addStretch()
        for index, i in enumerate(card.route):
            if index:
                caption.addWidget(QLabel("→", objectName="subtle"))
            caption.addWidget(QLabel(NAMES[i]))
        details.addLayout(caption)
        self.timeline = QSlider(Qt.Horizontal, maximum=LENGTH, singleStep=200, pageStep=1000)
        self.timeline.setAccessibleName("回放进度，单位毫秒")
        details.addWidget(self.timeline)
        controls = QHBoxLayout()
        back = QPushButton("回到图册", objectName="quiet")
        back.clicked.connect(self.reject)
        controls.addWidget(back)
        controls.addStretch()
        self.counter = QLabel(objectName="subtle")
        controls.addWidget(self.counter)
        self.play = QPushButton(objectName="primary")
        self.play.clicked.connect(self.toggle)
        controls.addWidget(self.play)
        details.addLayout(controls)
        for button in (self.play, back):
            button.setCursor(Qt.PointingHandCursor)
            button.setAutoDefault(False)
        self.play.setFocus()
        QShortcut(Qt.Key_Space, self.timeline, context=Qt.WidgetShortcut, activated=self.toggle, autoRepeat=False)
        self.clock = QVariantAnimation(self, duration=LENGTH)
        self.clock.setStartValue(0)
        self.clock.setEndValue(LENGTH)
        self.clock.valueChanged.connect(self.display)
        self.clock.stateChanged.connect(self.refresh)
        self.timeline.valueChanged.connect(self.clock.setCurrentTime)
        self.timeline.sliderPressed.connect(self.hold)
        self.timeline.sliderReleased.connect(self.release)
        self.resume = True
        self.display(0)

    def display(self, ms):
        self.scene.seek(ms)
        with QSignalBlocker(self.timeline):
            self.timeline.setValue(ms)
        self.counter.setText(f"{ms / 1000:.1f} / {LENGTH / 1000:.1f} 秒")
        if self.clock.state() == QAbstractAnimation.Stopped:
            self.refresh()

    def refresh(self):
        if self.clock.currentTime() == LENGTH:
            self.play.setText("再看一次")
        else:
            self.play.setText("暂停" if self.clock.state() == QAbstractAnimation.Running else "继续")

    def toggle(self):
        if self.clock.state() == QAbstractAnimation.Running:
            self.clock.pause()
        elif self.clock.state() == QAbstractAnimation.Paused:
            self.clock.resume()
        else:
            position = self.clock.currentTime()
            self.clock.start()
            if position < LENGTH:
                self.clock.setCurrentTime(position)

    def hold(self):
        self.resume = self.clock.state() == QAbstractAnimation.Running
        if self.resume:
            self.clock.pause()

    def release(self):
        if self.resume and self.clock.currentTime() < LENGTH:
            self.toggle()

    def showEvent(self, event):
        super().showEvent(event)
        self.release()

    def hideEvent(self, event):
        self.hold()
        super().hideEvent(event)

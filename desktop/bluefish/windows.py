from datetime import datetime
from math import ceil

from pet.chat.memory import MAX_ENTRY_CHARS, parse_remember_command
from pet.chat.memory_recall import LAYER_LABELS, is_archived, layer_of
from pet.context_menus.icons import vector_widget_icon
from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .actions import IDLE
from .dialogue import MemoryMode, local_time, scheduled_event
from .harbor import glow, harbor, ripples
from .painting import outline, star
from .paths import FISH
from .postcards import paint_whale
from .stars import COLORS

IDLE_IMAGE = FISH / "idle" / IDLE / "f_0001.webp"


def tool(name, label, size=32):
    button = QToolButton()
    button.setFixedSize(size, size)
    button.setCursor(Qt.PointingHandCursor)
    button.setFocusPolicy(Qt.TabFocus)
    button.setIconSize(QSize(18, 18))
    button.setToolTip(label)
    button.setAccessibleName(label)
    button.ensurePolished()
    button.setIcon(vector_widget_icon(button, name))
    return button


def heading(title, caption, *tools):
    header = QFrame(objectName="header")
    row = QHBoxLayout(header)
    row.setContentsMargins(16, 14, 12, 14)
    row.setSpacing(2)
    picture = QLabel()
    image = QPixmap(str(IDLE_IMAGE)).copy(224, 56, 192, 192)
    avatar = QPixmap(100, 100)
    avatar.fill(Qt.transparent)
    painter = QPainter(avatar)
    painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    circle = QPainterPath()
    circle.addEllipse(QRectF(0, 0, 100, 100))
    painter.fillPath(circle, QColor("#cdeeea"))
    painter.setClipPath(circle)
    painter.drawPixmap(avatar.rect(), image)
    painter.end()
    avatar.setDevicePixelRatio(2)
    picture.setPixmap(avatar)
    row.addWidget(picture)
    row.addSpacing(6)
    labels = QVBoxLayout()
    labels.setSpacing(3)
    caption.setWordWrap(True)
    labels.addWidget(QLabel(title, objectName="heading"))
    labels.addWidget(caption)
    row.addLayout(labels, 1)
    for button in tools:
        row.addWidget(button)
    return header


def theme(dark):
    bg, fg, surface, border, muted, accent, mine, hover, track, danger = (
        ("#171f25", "#eff5f6", "#232e36", "#38454f", "#aec2cc", "#75dbcf",
         "#166e77", "#30454c", "#64757f", "#ffaaa3")
        if dark else
        ("#f0f6f9", "#193446", "#ffffff", "#dae6ea", "#58707f", "#096f74",
         "#116f79", "#e0f2f1", "#adbec7", "#b94646")
    )
    return f"""
        QDialog, QFrame#header, QFrame#footer, QFrame#settingsBody, QMenu {{background:{surface}; color:{fg};}}
        QWidget#speechBubble {{color:{fg};}}
        QFrame#header {{border-bottom:1px solid {border};}}
        QFrame#footer {{border-top:1px solid {border};}}
        QWidget#chat, QWidget#timeline, QScrollArea, QFrame#modes {{background:{bg}; color:{fg};}}
        QLabel, QPushButton, QToolButton, QCheckBox, QListWidget, QPlainTextEdit, QTextEdit, QLineEdit, QMenu {{
            font: 14px "Microsoft YaHei UI"; color:{fg};
            selection-background-color:#3974af; selection-color:white;
        }}
        QLabel#heading {{font-size:19px; font-weight:600;}}
        QLabel#subtle {{color:{muted}; font-size:12px;}}
        QLabel#section, QLabel#value {{color:{accent}; font-size:13px; font-weight:600;}}
        QFrame#rule {{background:{border};}}
        QTextEdit#mine, QTextEdit#reply {{
            border:1px solid {border}; padding:10px 13px; border-radius:14px; background:{surface};
            border-top-left-radius:4px; font-size:15px;
        }}
        QTextEdit#mine {{
            background:{mine}; color:white; border-color:{mine};
            border-top-left-radius:14px; border-top-right-radius:4px;
        }}
        QScrollArea {{border:none;}}
        QScrollBar:vertical {{background:transparent; width:8px; margin:0;}}
        QScrollBar::handle:vertical {{background:{track}; border-radius:3px; min-height:28px; margin:1px;}}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{height:0;}}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{background:transparent;}}
        QPushButton, QToolButton, QLineEdit, QFrame#composer, QFrame#suggestion {{
            background:{surface}; border:1px solid {border}; border-radius:8px; padding:7px 12px;
        }}
        QFrame#composer, QFrame#suggestion {{padding:0;}}
        QFrame#composer[active="true"] {{border-color:{accent};}}
        QPlainTextEdit {{background:transparent; border:0; padding:0; font-size:15px;}}
        QPlainTextEdit, QLineEdit {{placeholder-text-color:{muted};}}
        QToolButton, QPushButton#quiet, QPushButton#danger {{
            color:{muted}; background:transparent; border-color:transparent; padding:5px 8px;
        }}
        QToolButton {{padding:0;}}
        QPushButton#danger {{color:{danger};}}
        QToolButton:hover, QPushButton:hover, QPushButton#quiet:hover, QPushButton#danger:hover {{
            background:{hover};
        }}
        QPushButton:pressed, QToolButton:pressed, QPushButton#quiet:pressed {{background:{border};}}
        QPushButton#primary {{color:white; background:{mine}; border-color:{mine}; padding:7px 16px;}}
        QPushButton#primary:hover {{background:#0a606d; border-color:#0a606d;}}
        QPushButton#primary:pressed {{background:#094f59;}}
        QFrame#modes {{border-radius:8px;}}
        QPushButton#mode {{background:transparent; color:{muted}; border:1px solid transparent;
                           border-radius:6px; padding:5px 4px; font-size:13px;}}
        QPushButton#mode:hover {{background:{hover};}}
        QPushButton#mode:checked {{background:{surface}; color:{accent}; border-color:{border}; font-weight:600;}}
        QPushButton:disabled, QPushButton#danger:disabled, QPushButton#quiet:disabled,
        QToolButton:disabled, QCheckBox:disabled {{color:{track};}}
        QPushButton#primary:disabled {{color:{muted}; background:{hover}; border-color:{border};}}
        QLineEdit:focus, QToolButton:focus, QPushButton:focus, QPushButton#mode:focus, QPushButton#quiet:focus {{
            border:1px solid {accent};
        }}
        QCheckBox {{background:{surface}; selection-background-color:{mine}; alternate-background-color:{track};}}
        QSlider::groove:horizontal {{height:4px; background:{border}; border-radius:2px;}}
        QSlider::sub-page:horizontal {{background:{accent}; border-radius:2px;}}
        QSlider::handle:horizontal {{width:12px; margin:-6px 0; background:{surface};
                                   border:2px solid {accent}; border-radius:8px;}}
        QSlider::handle:horizontal:focus {{background:{accent};}}
        QListWidget {{border:0; background:{surface}; outline:0;}}
        QListWidget::item {{color:transparent; border:1px solid transparent; border-radius:8px;}}
        QListWidget::item:hover {{background:{bg};}}
        QListWidget::item:selected {{background:{hover}; color:transparent; border-color:{border};}}
        QListWidget::item:selected:focus {{border-color:{accent};}}
        QMenu {{padding:5px; border:1px solid {border};}}
        QMenu::item {{padding:7px 28px 7px 32px; border-radius:5px;}}
        QMenu::item:selected {{background:{hover}; color:{fg};}}
        QMenu::item:disabled {{color:{track};}}
        QMenu::separator {{height:1px; margin:5px 8px; background:{border};}}
        QMenu::icon {{left:7px;}}
        QToolTip {{background:{surface}; color:{fg}; border:1px solid {border}; padding:4px;}}
    """


def welcome_picture():
    """The first three stars over the same bay as the theater."""
    picture = QPixmap(896, 392)
    picture.setDevicePixelRatio(2)
    with QPainter(picture) as p:
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.scale(.7, .7)
        p.drawImage(0, 0, harbor())
        glow(p, 148, 243, 103, "#a9abfff5", 13)
        pet = QPixmap(str(IDLE_IMAGE))
        if not pet.isNull():
            p.drawPixmap(QRectF(-108, -18, 512, 288), pet, QRectF(pet.rect()))
        p.setPen(outline("#a8fff3bf", 2))
        p.drawLine(248, 130, 311, 64)
        p.drawLine(311, 64, 385, 108)
        for x, y, radius, i in ((248, 130, 20, 0), (311, 64, 27, 1), (385, 108, 23, 2)):
            glow(p, x, y, radius * 2, COLORS[i])
            star(p, x, y, radius, (i - 1) * 13, color=COLORS[i])
        ripples(p, 420, 246, 90)
        p.translate(411, 199)
        p.scale(.64, .64)
        paint_whale(p, hat=False, joy=1)
    return picture


class Welcome(QDialog):
    STARS = QDialog.Accepted
    CHAT = 2

    def __init__(self):
        super().__init__(None, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("深深 · 桌沿有海")
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(0)
        scene = QLabel()
        scene.setPixmap(welcome_picture())
        scene.setAccessibleName("深深和小鲸鱼在海湾里找到了三颗星")
        page.addWidget(scene)
        body = QVBoxLayout()
        body.setContentsMargins(22, 18, 22, 18)
        body.setSpacing(8)
        body.addWidget(QLabel("嗨，我是深深。", objectName="heading"))
        body.addWidget(QLabel("和小鲸鱼捞三颗星，拼一张星图吧。离线也能玩。", wordWrap=True))
        body.addSpacing(6)
        actions = QHBoxLayout()
        for title, style, action in (("一起捞星星", "primary", self.accept),
                                     ("在桌面陪我", "", self.reject),
                                     ("设置聊天", "quiet", lambda: self.done(self.CHAT))):
            button = QPushButton(title, objectName=style)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(action)
            actions.addWidget(button)
        body.addLayout(actions)
        body.addSpacing(4)
        body.addWidget(QLabel("右键我或托盘图标，打开「潮汐手账」，随时回来玩。", objectName="subtle", wordWrap=True))
        page.addLayout(body)
        self.setFixedSize(self.sizeHint())


class Shore(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(38)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        w = self.width()
        for y, alpha in ((20, 22), (28, 36)):
            wave = QPainterPath()
            wave.moveTo(0, y)
            wave.cubicTo(w * .32, 2 * y - 8, w * .65, 8, w, y)
            wave.lineTo(w, self.height())
            wave.lineTo(0, self.height())
            wave.closeSubpath()
            painter.fillPath(wave, QColor(43, 167, 177, alpha))
        painter.translate(w - 70, 19)
        painter.rotate(-7)
        for color, points in (
            ("#f29880", [(0, -15), (0, 0), (-12, 0)]),
            ("#f7bd88", [(2, -11), (11, 0), (2, 0)]),
            ("#43949f", [(-16, 2), (16, 2), (9, 8), (-9, 8)]),
        ):
            part = QPainterPath()
            part.moveTo(*points[0])
            for point in points[1:]:
                part.lineTo(*point)
            painter.fillPath(part, QColor(color))


class Draft(QPlainTextEdit):
    submitted = Signal()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.set_active(True)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.set_active(False)

    def set_active(self, active):
        frame = self.parentWidget()
        frame.setProperty("active", active)
        frame.style().polish(frame)
        frame.update()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not event.modifiers():
            self.submitted.emit()
        else:
            super().keyPressEvent(event)


class Message(QTextEdit):
    def __init__(self, text, mine):
        super().__init__(objectName="mine" if mine else "reply", readOnly=True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumWidth(28)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.setTabChangesFocus(True)
        self.document().setDocumentMargin(0)
        self.document().documentLayout().documentSizeChanged.connect(self.fit_height)
        self.setPlainText(text)

    def fit_height(self, size):
        self.setFixedHeight(ceil(size.height()) + 22)
        self.updateGeometry()

    def sizeHint(self):
        width = min(360, max(54, self.fontMetrics().horizontalAdvance(self.toPlainText()[:50]) + 32))
        return QSize(width, self.minimumHeight())


class MessageRow(QWidget):
    def __init__(self, label, mine, buttons):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(3)
        if mine:
            row.addStretch()
        row.addWidget(label)
        self.label = label
        self.buttons = buttons
        label.installEventFilter(self)
        for button in buttons:
            policy = button.sizePolicy()
            policy.setRetainSizeWhenHidden(True)
            button.setSizePolicy(policy)
            button.installEventFilter(self)
            button.hide()
            row.insertWidget(1 if mine else row.count(), button, 0, Qt.AlignVCenter)
        if not mine:
            row.addStretch()

    def update_tools(self):
        visible = self.underMouse() or self.label.hasFocus() or any(b.hasFocus() for b in self.buttons)
        for button in self.buttons:
            button.setVisible(visible)

    def enterEvent(self, event):
        for button in self.buttons:
            button.show()

    def leaveEvent(self, event):
        self.update_tools()

    def eventFilter(self, source, event):
        if event.type() in (QEvent.FocusIn, QEvent.FocusOut):
            QTimer.singleShot(0, self.update_tools)
        return False


class Chat(QWidget):
    dismissed = Signal()
    pin = Signal(str)
    read = Signal(str)

    def __init__(self):
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("深深 · 蓝色大肥鱼")
        self.setObjectName("chat")
        self.resize(456, 590)
        self.setMinimumSize(340, 410)
        main = QVBoxLayout(self)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        self.caption = QLabel("蓝色大肥鱼  ·  DeepSeek", objectName="subtle")
        self.memories = tool("pin", "管理记忆")
        self.preferences = tool("settings", "设置")
        self.erase = tool("clear", "清空对话")
        main.addWidget(heading("深深", self.caption, self.memories, self.erase, self.preferences))
        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        timeline = QWidget(objectName="timeline")
        self.messages = QVBoxLayout(timeline)
        self.messages.setContentsMargins(18, 20, 18, 10)
        self.messages.setSpacing(16)
        self.messages.setAlignment(Qt.AlignTop)
        self.scroll.setWidget(timeline)
        main.addWidget(self.scroll, 1)
        main.addWidget(Shore())
        footer = QFrame(objectName="footer")
        main.addWidget(footer)
        panel = QVBoxLayout(footer)
        panel.setContentsMargins(14, 12, 14, 14)
        panel.setSpacing(8)
        self.suggestion = QFrame(objectName="suggestion")
        row = QHBoxLayout(self.suggestion)
        row.setContentsMargins(10, 6, 6, 6)
        self.suggestion_text = QLabel(wordWrap=True)
        self.suggestion_text.setTextFormat(Qt.PlainText)
        row.addWidget(self.suggestion_text, 1)
        self.confirm = QPushButton("记住")
        self.dismiss = QPushButton("忽略", objectName="quiet")
        self.dismiss.clicked.connect(lambda: self.offer_memory())
        row.addWidget(self.confirm)
        row.addWidget(self.dismiss)
        panel.addWidget(self.suggestion)
        self.offer_memory()
        self.status = QLabel(objectName="subtle", wordWrap=True)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setMinimumHeight(18)
        panel.addWidget(self.status)
        self.status.hide()
        composer = QFrame(objectName="composer")
        panel.addWidget(composer)
        compose = QVBoxLayout(composer)
        compose.setContentsMargins(10, 8, 10, 9)
        compose.setSpacing(4)
        self.draft = Draft(placeholderText="和深深说点什么…")
        self.draft.setAccessibleName("消息")
        self.draft.setFixedHeight(54)
        compose.addWidget(self.draft)
        controls = QHBoxLayout()
        self.mic = QPushButton("按住说话", objectName="quiet")
        self.mic.setToolTip("松开后转为文字")
        icon = QIcon.fromTheme(QIcon.ThemeIcon.AudioInputMicrophone)
        if not icon.isNull():
            self.mic.ensurePolished()
            glyph = icon.pixmap(QSize(16, 16), self.devicePixelRatioF())
            painter = QPainter(glyph)
            painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
            painter.fillRect(glyph.rect(), self.mic.palette().buttonText())
            painter.end()
            self.mic.setIcon(QIcon(glyph))
        self.stop = tool("stop", "停止录音、听写、生成或朗读")
        self.send = QPushButton(objectName="primary")
        self.send.ensurePolished()
        self.update_send(False)
        controls.addWidget(self.mic)
        controls.addWidget(self.stop)
        controls.addStretch()
        controls.addWidget(self.send)
        compose.addLayout(controls)
        self.draft.setFocus()

    def update_send(self, has_key):
        if parse_remember_command(self.draft.toPlainText()) is not None:
            label, icon = "记住", "pin"
        elif has_key:
            label, icon = "发送", "send"
        else:
            label, icon = "设置聊天", "settings"
        if label != self.send.text():
            self.send.setText(label)
            self.send.setIcon(vector_widget_icon(self.send, icon))

    def notice(self, message):
        self.status.setText(message)
        self.status.setVisible(bool(message))

    def offer_memory(self, text="", entry_id="", *, automatic=False):
        self.candidate = text
        self.undo_id = entry_id
        saved = "已自动记住：" if automatic else "已记住："
        self.suggestion_text.setText((saved if entry_id else "深深想记住：") + text)
        self.confirm.setText("撤销" if entry_id else "记住")
        self.dismiss.setText("完成" if entry_id else "忽略")
        self.suggestion.setVisible(bool(text))

    def message(self, role, text):
        mine = role == "user"
        label = Message(text, mine)
        pin = tool("pin", "记住这句话", 28)
        pin.clicked.connect(lambda: self.pin.emit(label.toPlainText()))
        buttons = [pin]
        if not mine:
            play = tool("sound", "朗读这句话", 28)
            play.clicked.connect(lambda: self.read.emit(label.toPlainText()))
            buttons.insert(0, play)
        self.messages.addWidget(MessageRow(label, mine, buttons))
        self.bottom()
        return label

    def bottom(self):
        bar = self.scroll.verticalScrollBar()
        QTimer.singleShot(0, bar, lambda: bar.setValue(bar.maximum()))

    def populate(self, history):
        while self.messages.count():
            self.messages.takeAt(0).widget().deleteLater()
        if not history:
            self.message("assistant", "嗨，我是深深。今天想跟我聊点什么？")
        for message in history[-60:]:
            self.message(message.role, message.content)

    def hideEvent(self, event):
        self.dismissed.emit()


class Switch(QCheckBox):
    def __init__(self, text):
        super().__init__(text)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(34)

    def hitButton(self, point):
        return self.rect().contains(point)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        palette = self.palette()
        if not self.isEnabled():
            painter.setOpacity(.55)
        painter.setPen(palette.color(QPalette.WindowText))
        painter.drawText(self.rect(), Qt.AlignLeft | Qt.AlignVCenter, self.text())
        track = QRectF(self.width() - 39, 7, 36, 20)
        painter.setPen(Qt.NoPen)
        painter.setBrush(palette.highlight() if self.isChecked() else palette.alternateBase())
        painter.drawRoundedRect(track, 10, 10)
        painter.setBrush(Qt.white)
        painter.drawEllipse(QRectF(track.left() + (19 if self.isChecked() else 3), 10, 14, 14))
        if self.hasFocus() or self.underMouse():
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(palette.color(QPalette.WindowText), 1))
            painter.drawRoundedRect(track.adjusted(-2, -2, 2, 2), 12, 12)


def footer(*items):
    frame = QFrame(objectName="footer")
    actions = QHBoxLayout(frame)
    actions.setContentsMargins(18, 12, 18, 12)
    actions.setSpacing(8)
    for item in items:
        if item is None:
            actions.addStretch()
        else:
            actions.addWidget(item)
    return frame


class Preferences(QDialog):
    def __init__(self, settings, has_key, parent=None):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("蓝色大肥鱼 · 设置")
        self.resize(442, 642)
        self.setMinimumSize(370, 390)
        main = QVBoxLayout(self)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        main.addWidget(heading("偏好设置", QLabel("深深  ·  蓝色大肥鱼", objectName="subtle")))
        scroll = QScrollArea(widgetResizable=True, objectName="preferences")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        main.addWidget(scroll, 1)
        body = QFrame(objectName="settingsBody")
        scroll.setWidget(body)
        form = QVBoxLayout(body)
        form.setContentsMargins(22, 16, 22, 14)
        form.setSpacing(4)
        form.addWidget(QLabel("聊天与记忆", objectName="section"))
        key_row = QHBoxLayout()
        key_row.addWidget(QLabel("DeepSeek API Key"))
        self.key = QLineEdit(echoMode=QLineEdit.Password)
        self.key.setAccessibleName("DeepSeek API Key")
        self.key.setPlaceholderText("已保存，留空保持不变" if has_key else "选填，留空使用离线模式")
        key_row.addWidget(self.key, 1)
        form.addSpacing(4)
        form.addLayout(key_row)
        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("记忆方式"))
        segment = QFrame(objectName="modes")
        modes = QHBoxLayout(segment)
        modes.setContentsMargins(3, 3, 3, 3)
        modes.setSpacing(2)
        mode_row.addStretch()
        mode_row.addWidget(segment)
        self.memory_modes = {}
        current = MemoryMode.read(settings)
        for mode, label in ((MemoryMode.MANUAL, "仅手动"), (MemoryMode.CONFIRM, "逐条确认"),
                            (MemoryMode.AUTO, "自动保存")):
            button = QPushButton(label, objectName="mode")
            button.setCheckable(True)
            button.setAutoExclusive(True)
            button.setAutoDefault(False)
            button.setCursor(Qt.PointingHandCursor)
            button.setChecked(mode is current)
            modes.addWidget(button, 1)
            self.memory_modes[mode] = button
        form.addSpacing(3)
        form.addLayout(mode_row)
        self.options = {}
        for title, options in (
            ("桌面陪伴", (
                ("careEnabled", "主动关心  ·  每天最多 4 次", True),
                ("roam", "允许在桌面散步", True),
                ("autostart", "登录 Windows 时启动", False),
            )),
            ("声音", (
                ("voice", "自动朗读聊天回复", True),
                ("careVoice", "朗读主动关心", False),
            )),
        ):
            form.addSpacing(6)
            rule = QFrame(objectName="rule")
            rule.setFixedHeight(1)
            form.addWidget(rule)
            form.addSpacing(5)
            form.addWidget(QLabel(title, objectName="section"))
            for name, label, default in options:
                box = Switch(label)
                box.setChecked(settings.value(name, default, bool))
                form.addWidget(box)
                self.options[name] = box
        self.options["careVoice"].setEnabled(self.options["careEnabled"].isChecked())
        self.options["careEnabled"].toggled.connect(self.options["careVoice"].setEnabled)
        volume = QHBoxLayout()
        volume.addWidget(QLabel("音量"))
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(settings.value("volume", 70, int))
        self.volume.setAccessibleName("音量")
        volume.addSpacing(8)
        volume.addWidget(self.volume, 1)
        value = QLabel(f"{self.volume.value()}%", objectName="value", alignment=Qt.AlignRight | Qt.AlignVCenter)
        value.setFixedWidth(48)
        self.volume.valueChanged.connect(lambda level: value.setText(f"{level}%"))
        volume.addWidget(value)
        form.addLayout(volume)
        form.addStretch()
        form.addSpacing(10)
        info = QLabel("语音在本机识别，朗读文字会发送给微软。聊天和主动关心使用 DeepSeek 额度，"
                      "AI 记忆会略增对话用量。", objectName="subtle", wordWrap=True)
        form.addWidget(info)
        self.forget = QPushButton("移除 Key", objectName="danger")
        self.forget.setVisible(has_key)
        later = QPushButton("取消")
        later.clicked.connect(self.reject)
        self.save = QPushButton("保存" if has_key else "保存并离线玩", objectName="primary")
        if not has_key:
            self.key.textChanged.connect(
                lambda text: self.save.setText("开始聊天" if text.strip() else "保存并离线玩"))
        self.save.setDefault(True)
        main.addWidget(footer(self.forget, None, later, self.save))


class Memories(QDialog):
    def __init__(self, conversation, parent):
        super().__init__(parent)
        self.setWindowTitle("深深的记忆")
        self.resize(418, 404)
        self.setMinimumSize(336, 290)
        self.chat = conversation
        main = QVBoxLayout(self)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        self.count = QLabel(objectName="subtle")
        main.addWidget(heading("深深的记忆", self.count))
        self.empty = QLabel("还没有长期记忆", objectName="subtle", alignment=Qt.AlignCenter)
        main.addWidget(self.empty, 1)
        self.list = QListWidget(wordWrap=True)
        self.list.setAccessibleName("长期记忆")
        self.list.setSpacing(3)
        self.list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.viewport().installEventFilter(self)
        main.addWidget(self.list, 1)
        self.edit = QPushButton("修改", objectName="quiet")
        self.remove = QPushButton("删除", objectName="danger")
        self.edit.clicked.connect(self.change)
        self.remove.clicked.connect(self.delete)
        self.list.itemDoubleClicked.connect(self.change)
        self.list.currentRowChanged.connect(self.select)
        add = QPushButton("新增记忆", objectName="primary")
        add.clicked.connect(lambda: self.change(new=True))
        main.addWidget(footer(self.edit, self.remove, None, add))
        for button, name in ((self.edit, "edit"), (self.remove, "clear"), (add, "add")):
            button.ensurePolished()
            button.setIcon(vector_widget_icon(button, name))
        self.reload()

    def select(self, index):
        self.edit.setEnabled(index >= 0)
        self.remove.setEnabled(index >= 0)
        self.details = self.metadata[index] if index >= 0 else self.empty

    @staticmethod
    def describe(entry):
        source = {"confirmed": "AI 建议，已确认", "auto": "AI 自动保存"}.get(entry.get("source"), "手动")
        parts = [source, LAYER_LABELS[layer_of(entry)]]
        created = local_time(entry.get("created_at"))
        parts.append(created.strftime("%Y-%m-%d %H:%M") if created else "时间未知")
        event = scheduled_event(entry)
        if event and event[0] < datetime.now().date().isoformat():
            parts.append("已过期")
        elif is_archived(entry):
            parts.append("已归档")
        return "  ·  ".join(parts)

    def eventFilter(self, source, event):
        if event.type() == QEvent.Resize:
            self.fit_rows()
        return False

    def fit_rows(self):
        width = self.list.viewport().width() - 2 * self.list.spacing()
        for index in range(self.list.count()):
            item = self.list.item(index)
            height = self.list.itemWidget(item).layout().heightForWidth(width)
            item.setSizeHint(QSize(width, height + 2))

    def reload(self):
        self.entries = self.chat.memory.load()
        self.list.clear()
        self.metadata = []
        self.count.setText(f"长期记忆  ·  {len(self.entries)} 条")
        self.empty.setVisible(not self.entries)
        self.list.setVisible(bool(self.entries))
        for entry in self.entries:
            item = QListWidgetItem(entry["text"], self.list)
            row = QWidget()
            row.setAttribute(Qt.WA_TransparentForMouseEvents)
            stack = QVBoxLayout(row)
            stack.setContentsMargins(14, 10, 14, 10)
            stack.setSpacing(6)
            content = QLabel(entry["text"], wordWrap=True, textFormat=Qt.PlainText)
            detail = QLabel(self.describe(entry), objectName="subtle", wordWrap=True)
            self.metadata.append(detail)
            stack.addWidget(content)
            stack.addWidget(detail)
            self.list.setItemWidget(item, row)
        self.fit_rows()
        self.list.setCurrentRow(0 if self.entries else -1)
        self.select(self.list.currentRow())

    def change(self, *_, new=False):
        old = "" if new else self.list.currentItem().text()
        text, ok = QInputDialog.getMultiLineText(self, "记忆", "记住这件事", old)
        text = text.strip()
        if not ok or not text or text == old:
            return
        if len(text) > MAX_ENTRY_CHARS:
            QMessageBox.warning(self, "记忆", f"每条记忆最多 {MAX_ENTRY_CHARS} 字。")
            return
        if not (self.chat.remember(text) if new else self.chat.replace(old, text)):
            QMessageBox.warning(self, "记忆", "保存失败，请检查数据目录。")
        self.reload()

    def delete(self):
        entry = self.entries[self.list.currentRow()]
        if QMessageBox.question(self, "删除记忆", "确定要忘掉这条记忆吗？") == QMessageBox.Yes:
            if not self.chat.memory.remove(entry["id"]):
                QMessageBox.warning(self, "记忆", "删除失败，请重试。")
            self.reload()

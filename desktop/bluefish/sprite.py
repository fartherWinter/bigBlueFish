import random
from datetime import datetime
from math import ceil
from time import monotonic

from pet.frameseq_clip import FrameSeqClip
from PySide6.QtCore import QPoint, QRectF, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextOption,
)
from PySide6.QtWidgets import QApplication, QWidget

from .actions import (
    CAUGHT,
    DRAG,
    GESTURE_START,
    HOP,
    IDLE,
    LAND,
    LOOK,
    MOVES,
    PLANE,
    POUT,
    SHY,
    SLEEP,
    SNACK,
    STAGE_SHOWS,
    STAR,
    STILL,
    THINK,
    WAVE,
    Choreography,
    idle_choices,
)
from .diving import Dive
from .emotion import Emotion
from .knock import Knock
from .lantern import paint_star_lamp
from .paths import FISH
from .postcards import paint_envelope, paint_keepsake
from .stars import paint_star_hint

FLOATING = Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
LAND_CUT, LAND_REBOUND, LAND_END = 65, 185, 204
SCALES = (75, 100, 125, 150)
CLIP_LIMIT = 8


def bubble_excerpt(text):
    if len(text) <= 90 and "```" not in text:
        return text
    lead = text.partition("```")[0].strip()
    if not lead:
        return "代码放在聊天窗口里啦。"
    if len(lead) <= 90:
        return lead
    for marks in ("。！？!?\n", "，,；;：: "):
        end = max(lead.rfind(mark, 0, 89) for mark in marks)
        if end > 0:
            return lead[:end + 1].rstrip("，,；;：: \n") + "…"
    return lead[:89] + "…"


def work_area(point):
    screen = QGuiApplication.screenAt(point) or QGuiApplication.primaryScreen()
    return screen.availableGeometry()


def fit(point, size, area):
    return QPoint(max(area.left(), min(point.x(), area.right() + 1 - size.width())),
                  max(area.top(), min(point.y(), area.bottom() + 1 - size.height())))


class SpeechBubble(QWidget):
    dismissed = Signal()
    MARGIN = 10
    TAIL = 11
    PAD_X, PAD_Y = 21, 12

    def __init__(self):
        super().__init__(None, FLOATING | Qt.WindowTransparentForInput)
        self.setObjectName("speechBubble")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.below = False
        self.emotion = Emotion.NORMAL
        self.phase = 0
        self.dots = QTimer(self, interval=320)
        self.dots.timeout.connect(self.advance_dots)
        self.pop = QVariantAnimation(self, duration=175)
        self.pop.setStartValue(0.94)
        self.pop.setKeyValueAt(0.7, 1.02)
        self.pop.setEndValue(1.0)
        self.fade = QVariantAnimation(self, duration=180)
        self.fade.setStartValue(1.0)
        self.fade.setEndValue(0.0)
        self.pop.valueChanged.connect(lambda _: self.update())
        self.fade.valueChanged.connect(lambda _: self.update())
        font = QFont("Microsoft YaHei UI")
        font.setPixelSize(15)
        font.setWeight(QFont.Medium)
        self.setFont(font)
        self.document = QTextDocument(self)
        self.document.setDocumentMargin(0)
        self.document.setDefaultFont(font)
        option = QTextOption(Qt.AlignHCenter)
        option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        self.document.setDefaultTextOption(option)

    def layout_text(self, text):
        limit = 210
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        text = ("\n" if len(lines) <= 3 else " ").join(lines)
        measure = self.fontMetrics().horizontalAdvance
        # Prefer a pause near the middle over a dangling last word in short greetings.
        if "\n" not in text and limit < measure(text) <= 2 * limit:
            breaks = [i for i, ch in enumerate(text, 1) if ch in "，。！？～~、,!?；："
                      and max(measure(text[:i]), measure(text[i:])) <= limit]
            if breaks:
                i = min(breaks, key=lambda pos: abs(measure(text[:pos]) - measure(text[pos:])))
                text = text[:i] + "\n" + text[i:].lstrip()
            else:
                limit = min(limit, ceil(measure(text) / 2) + 10)
        self.document.setPlainText(text)
        cursor = QTextCursor(self.document)
        cursor.select(QTextCursor.Document)
        block = QTextBlockFormat()
        block.setLineHeight(125, QTextBlockFormat.ProportionalHeight.value)
        cursor.mergeBlockFormat(block)
        ink = QTextCharFormat()
        self.ensurePolished()
        ink.setForeground(self.palette().windowText())
        cursor.mergeCharFormat(ink)
        self.document.setTextWidth(limit)
        width = max(40, ceil(self.document.idealWidth()) + 2)
        self.document.setTextWidth(width)
        self.resize(width + 2 * (self.MARGIN + self.PAD_X),
                    ceil(self.document.size().height()) + 2 * (self.MARGIN + self.PAD_Y) + self.TAIL)

    def advance_dots(self):
        self.phase = (self.phase + 1) % 3
        self.update()

    def hideEvent(self, event):
        self.dots.stop()
        self.pop.stop()
        self.fade.stop()
        self.dismissed.emit()

    def present(self, text, sprite, area, emotion=Emotion.NORMAL, *, tall=False):
        self.emotion = emotion
        self.fade.stop()
        self.fade.setCurrentTime(0)
        self.dots.stop()
        if emotion is Emotion.THINKING:
            self.phase = 0
            self.dots.start()
        self.layout_text(text)
        self.place(sprite, area, tall)
        if not self.isVisible():
            self.pop.start()
            self.show()
        self.update()

    def place(self, sprite, area, tall):
        # Hearts and question marks reach the upper edge of these frames.
        inset = 8 if tall or self.emotion in (Emotion.HAPPY, Emotion.THINKING, Emotion.RELAXED) else 30
        inset = round(inset * sprite.height() / 203)
        y = sprite.top() + inset - self.height()
        self.below = y < area.top()
        if self.below:
            y = sprite.bottom() - 14
        pos = QPoint(sprite.center().x() - self.rect().center().x(), y)
        self.move(fit(pos, self.size(), area))

    def draw_badge(self, painter, body):
        painter.save()
        painter.translate(body.right() - 9, body.top() + 5)
        painter.setPen(QPen(QColor("white"), 1.5))
        painter.setBrush(QColor(self.emotion.accent))
        if self.emotion is Emotion.SHY:
            heart = QPainterPath()
            heart.moveTo(0, 7)
            heart.cubicTo(-16, -3, -5, -12, 0, -5)
            heart.cubicTo(5, -12, 16, -3, 0, 7)
            painter.rotate(12)
            painter.drawPath(heart)
        elif self.emotion is Emotion.THINKING:
            cloud = QPainterPath()
            cloud.moveTo(-7, 5)
            cloud.cubicTo(-14, 5, -14, -5, -7, -5)
            cloud.cubicTo(-5, -13, 6, -12, 6, -4)
            cloud.cubicTo(13, -4, 13, 5, 6, 5)
            cloud.closeSubpath()
            painter.drawPath(cloud)
        elif self.emotion is Emotion.SLEEPY:
            moon = QPainterPath()
            moon.addEllipse(QRectF(-8, -8, 16, 16))
            cutout = QPainterPath()
            cutout.addEllipse(QRectF(-3, -11, 14, 14))
            painter.drawPath(moon.subtracted(cutout))
        elif self.emotion is Emotion.RELAXED:
            note = QPainterPath()
            note.moveTo(-2, 5)
            note.lineTo(-2, -8)
            note.lineTo(7, -6)
            note.lineTo(7, -2)
            note.lineTo(1, -4)
            note.lineTo(1, 5)
            head = QPainterPath()
            head.addEllipse(QRectF(-8, 1, 9, 7))
            painter.drawPath(note.united(head))
        elif self.emotion is Emotion.POUT:
            painter.setPen(QPen(QColor(self.emotion.accent), 2.5, Qt.SolidLine, Qt.RoundCap))
            for _ in range(4):
                corner = QPainterPath()
                corner.moveTo(2, -7)
                corner.quadTo(2, -2, 7, -2)
                painter.strokePath(corner, painter.pen())
                painter.rotate(90)
        else:
            small = "#ffb62e" if self.emotion is Emotion.HAPPY else "#83cfed"
            for cx, cy, radius, color in ((0, 0, 10, self.emotion.accent), (-13, -5, 5, small)):
                glint = QPainterPath()
                glint.moveTo(cx, cy - radius)
                for sx, sy in ((0.85, 0), (0, 1), (-0.85, 0), (0, -1)):
                    glint.quadTo(cx, cy, cx + sx * radius, cy + sy * radius)
                painter.setBrush(QColor(color))
                painter.drawPath(glint)
        painter.restore()

    def paintEvent(self, event):
        body = QRectF(self.rect()).adjusted(self.MARGIN, self.MARGIN, -self.MARGIN, -self.MARGIN)
        body.adjust(0, self.TAIL if self.below else 0, 0, 0 if self.below else -self.TAIL)
        shape = QPainterPath()
        shape.addRoundedRect(body, 20, 20)
        x = body.center().x()
        y, sign = (body.top(), -1) if self.below else (body.bottom(), 1)
        tail = QPainterPath()
        tail.moveTo(x - 13, y - sign)
        tail.cubicTo(x - 6, y, x - 4, y + self.TAIL * sign, x, y + self.TAIL * sign)
        tail.cubicTo(x + 4, y + self.TAIL * sign, x + 6, y, x + 13, y - sign)
        tail.closeSubpath()
        shape = shape.united(tail)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        scale = self.pop.currentValue()
        painter.translate(x, y + sign * self.TAIL)
        painter.scale(scale, scale)
        painter.translate(-x, -y - sign * self.TAIL)
        painter.setOpacity(self.fade.currentValue())
        shadow = shape.translated(0, 3)
        for width in range(14, 0, -1):
            alpha = 1 + (14 - width) ** 2 // 28
            painter.strokePath(shadow, QPen(QColor(27, 71, 92, alpha), width))
        fill = QLinearGradient(body.topLeft(), body.bottomLeft())
        dark = self.palette().windowText().color().lightness() > 128
        surface = QColor("#232e36" if dark else "#ffffff")
        fill.setColorAt(0, surface)
        fill.setColorAt(.55, surface)
        fill.setColorAt(1, QColor(self.emotion.rim).darker(325) if dark else QColor(self.emotion.tint))
        painter.setBrush(fill)
        rim = QColor(self.emotion.rim)
        painter.setPen(QPen(rim.darker(155) if dark else rim.lighter(116), 1))
        painter.drawPath(shape)
        self.draw_badge(painter, body)
        if self.emotion is Emotion.THINKING:
            painter.setPen(Qt.NoPen)
            painter.translate(body.center())
            for i in range(3):
                active = self.phase == i
                painter.setBrush(QColor(self.emotion.accent if active else "#b4c8ec"))
                painter.drawEllipse(QRectF((i - 1) * 12 - 3, -5 if active else -2, 6, 6))
        else:
            painter.translate(body.left() + self.PAD_X, body.top() + self.PAD_Y + 1.5)
            self.document.drawContents(painter)
        painter.end()


class Sprite(QWidget):
    chat = Signal()
    menu = Signal(QPoint)
    sleep_changed = Signal(bool)
    looked_around = Signal()

    def __init__(self, settings, allow_attention=lambda: True):
        super().__init__(None, FLOATING)
        self.settings = settings
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle("蓝色大肥鱼")
        self.setCursor(Qt.OpenHandCursor)
        self.scale_percent = settings.value("scale", 100, int)
        if self.scale_percent not in SCALES:
            self.scale_percent = 100
        self.setFixedSize(round(3.6 * self.scale_percent), round(2.03 * self.scale_percent))
        self.sleeping = False
        self.suspended = False
        self.thinking = False
        self.dragging = False
        self.allow_attention = allow_attention
        self.last_contact = monotonic()
        self.drag_count = 0
        self.last_drag = 0
        self.hover_since = None
        self.looked = False
        self.voice_action = None
        self.stage = "初识"
        self.tired_until = 0
        self.focused = settings.value("focus", False, bool)
        self.dive = Dive(settings, self)
        self.knock = Knock(self)
        self.envelope = False
        self.star_hint = None
        self.keepsake = ""
        self.manual_show = False
        self.mailing = False
        self.quiet = settings.value("quiet", False, bool)
        self.passthrough = settings.value("passthrough", False, bool)
        self.anchor = None
        self.head_pat = False
        self.direction = 0
        self.idle_preference = IDLE
        self.action = ""
        self.image = QPixmap()
        self.clips = {}
        self.paths = {p.parent.name: p.parent for p in FISH.glob("*/*/meta.json")}
        self.choreography = Choreography(self.paths)
        self.sleep_action = SLEEP if SLEEP in self.paths else Emotion.SLEEPY.action
        self.reaction = None
        self.bubble = SpeechBubble()
        self.milestone = 0
        self.bubble.fade.finished.connect(self.expire_bubble)
        self.bubble.dismissed.connect(self.after_bubble)
        self.bubble_timer = QTimer(self, singleShot=True)
        self.bubble_timer.timeout.connect(self.bubble.fade.start)
        self.click = QTimer(self, singleShot=True, interval=QApplication.doubleClickInterval())
        self.click.setTimerType(Qt.PreciseTimer)
        self.click.timeout.connect(self.pat)
        self.restore_position()
        QApplication.instance().screenRemoved.connect(self.restore_position)
        self.play(IDLE)

    def set_scale(self, percent):
        old = self.geometry()
        self.scale_percent = percent
        self.setFixedSize(round(3.6 * percent), round(2.03 * percent))
        area = work_area(old.center())
        point = QPoint(old.center().x() - self.rect().center().x(), old.bottom() + 1 - self.height())
        self.move(fit(point, self.size(), area))
        self.settings.setValue("scale", percent)
        self.settings.setValue("position", self.pos())
        if self.bubble.isVisible():
            self.bubble.place(self.geometry(), area, self.action != self.bubble.emotion.action)

    def set_passthrough(self, enabled):
        if enabled:
            self.knock.cancel()
            self.envelope = False
            self.star_hint = None
            self.update()
        self.passthrough = enabled
        self.settings.setValue("passthrough", enabled)
        self.click.stop()
        self.hover_since = None
        self.looked = False
        if self.windowHandle():
            # Keep the HWND registered for session notifications.
            self.windowHandle().setFlag(Qt.WindowTransparentForInput, enabled)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, enabled)

    def restore_position(self, *_):
        area = QGuiApplication.primaryScreen().availableGeometry()
        default = area.bottomRight() - QPoint(self.width() + 6, self.height() + 8)
        point = self.settings.value("position", default, QPoint)
        screen = QGuiApplication.screenAt(point + self.rect().center())
        if screen is None:
            point = default
        self.move(fit(point, self.size(), work_area(point + self.rect().center())))

    def play(self, name, direction=0, *, reaction=None, gesture=False, follow=(), end=None,
             knocking=False):
        if self.sleeping and name != self.sleep_action:
            return
        if not knocking:
            self.knock.cancel()
        self.envelope = False
        self.star_hint = None
        self.keepsake = ""
        self.manual_show = False
        self.mailing = False
        if self.action:
            previous = self.clips[self.action]
            previous.stop()
            if self.action != name:
                previous.clear_display_frame()
        clip = self.clips.pop(name, None)
        if clip is None:
            if len(self.clips) >= CLIP_LIMIT:
                self.clips.pop(next(iter(self.clips))).close()
            clip = FrameSeqClip(self.paths[name])
            clip.frameChanged.connect(self.frame)
            clip.finished.connect(self.next_action)
        self.clips[name] = clip
        self.action, self.direction = name, direction
        self.reaction = reaction
        self.gesture = gesture
        self.follow = follow
        self.end_frame = end
        self.hover_since = None
        if reaction is not None or name not in (IDLE, SLEEP, DRAG):
            self.choreography.recent.append(name)
        self.update_playback()
        clip.start()
        if gesture and name in GESTURE_START:
            clip.jumpToFrame(GESTURE_START[name])

    def frame(self, index):
        clip = self.clips[self.action]
        # Cut the five-second hold between compression and the rebound.
        if self.gesture and self.action == LAND and index == LAND_CUT:
            clip.jumpToFrame(LAND_REBOUND)
            return
        if self.end_frame is not None and index >= self.end_frame:
            self.next_action()
            return
        image = clip.currentPixmap()
        if not image or image.isNull():
            return
        self.image = image
        self.update()
        if self.sleeping and index >= (120 if self.action == SLEEP else 54):
            clip.stop()
        if self.direction and 24 < index < 210 and self.isVisible() and not self.bubble.isVisible():
            point = self.pos() + QPoint(self.direction, 0)
            self.move(fit(point, self.size(), work_area(self.geometry().center())))
        if self.knock.active:
            if index % 3 == 0 and self.knock.waiting:
                self.knock.sense(QCursor.pos())
        elif (index % 5 == 0 and (self.action == IDLE or self.looked) and not self.passthrough
                and self.isVisible() and not self.suspended and not self.calm):
            self.sense_cursor(QCursor.pos())

    @property
    def calm(self):
        return self.quiet or self.focused or self.dive.active or monotonic() < self.tired_until

    def sense_cursor(self, point):
        if not self.geometry().adjusted(-24, -24, 24, 24).contains(point):
            self.hover_since = None
            self.looked = False
            return
        if (self.looked or self.action != IDLE or self.calm or not self.can_perform()
                or self.bubble.isVisible() or self.anchor is not None or self.click.isActive()):
            self.hover_since = None
            return
        now = monotonic()
        if self.hover_since is None:
            self.hover_since = now
        elif now - self.hover_since >= 1:
            self.looked = True
            if LOOK in self.paths and self.allow_attention():
                self.play(LOOK, gesture=True, end=65)
                self.looked_around.emit()

    def seek_attention(self):
        now = monotonic()
        delay = {"初识": 3600, "熟悉": 1800, "默契": 1200}[self.stage]
        if (now - self.last_contact < delay or self.passthrough or self.idle_preference == Emotion.SLEEPY.action
                or random.random() >= 0.15 or not self.allow_attention()):
            return False
        if self.stage != "初识" and random.random() < 0.5:
            choices = (SHY, PLANE, "凭空生花", WAVE) if self.stage == "默契" else (WAVE,)
            name = self.choreography.choose_idle(choices)
            if name != IDLE:
                self.last_contact = now
                self.play(name, gesture=True)
                return True
        if not self.settings.value("roam", True, bool):
            return False
        point = QCursor.pos()
        area = work_area(self.geometry().center())
        dx = point.x() - self.geometry().center().x()
        if not area.contains(point) or abs(dx) < self.width() // 2 + 100:
            return False
        move = self.choreography.choose_idle(MOVES)
        if move == IDLE:
            return False
        self.last_contact = now
        self.play(move, 1 if dx > 0 else -1, follow=((WAVE, 0, None),), end=105)
        return True

    def welcome(self, seconds):
        if (seconds < 60 or self.calm or not self.can_perform() or self.bubble.isVisible()
                or not self.allow_attention()):
            return
        self.last_contact = monotonic()
        name = "超大伸懒腰" if seconds < 1800 else HOP
        self.play(name if name in self.paths else IDLE, gesture=True)

    def voice(self, name, *, nod=False):
        previous = self.voice_action
        self.voice_action = None
        if previous and self.action == previous and not self.dragging:
            self.play(IDLE)
        if self.quiet or not self.can_perform() or self.bubble.isVisible():
            return
        if name:
            self.cancel_interaction()
            self.voice_action = name if name in self.paths else IDLE
            self.play(self.voice_action)
        elif nod:
            self.play(IDLE, gesture=True, end=16)

    def at_edge(self):
        if not self.direction:
            return False
        area = work_area(self.geometry().center())
        return ((self.direction < 0 and self.x() - area.left() < 28)
                or (self.direction > 0 and area.right() - self.geometry().right() < 28))

    def next_action(self):
        if self.sleeping:
            return
        if self.dragging:
            self.play(DRAG, gesture=True)
        elif self.voice_action:
            self.play(self.voice_action)
        elif self.bubble.dots.isActive():
            self.play(self.choreography.reply("", Emotion.THINKING, ""), reaction=Emotion.THINKING)
        elif self.knock.active:
            self.knock.next_action()
        elif self.follow and not self.calm and self.can_perform() and not self.bubble.isVisible():
            (name, direction, end), *rest = self.follow
            if direction and not self.settings.value("roam", True, bool):
                self.play(IDLE)
                return
            if name == POUT:
                self.choreography.reset_touch(Emotion.POUT)
            self.play(name if name in self.paths else IDLE, direction, gesture=True, follow=rest, end=end)
        elif (self.at_edge() and not self.calm and self.settings.value("roam", True, bool)
              and not self.bubble.isVisible() and self.can_perform() and LOOK in self.paths):
            turn = ((self.action, -self.direction, 105),)
            if SLEEP in self.paths:
                turn = ((SLEEP, 0, 116), *turn)
            self.play(LOOK, gesture=True, follow=turn, end=60)
        elif self.action != IDLE or self.bubble.isVisible():
            self.play(IDLE, reaction=self.reaction if self.bubble.isVisible() else None)
        elif self.gesture or self.thinking or self.click.isActive() or self.anchor is not None:
            self.play(IDLE)
        elif self.calm:
            choices = ("轻快记录", "写代码", *STILL) if self.dive.active else (
                ("写代码", *STILL) if self.focused else STILL)
            self.play(self.choreography.choose_idle(choices))
        elif self.seek_attention():
            return
        elif (self.settings.value("roam", True, bool) and random.random() < 0.17
              and (move := self.choreography.choose_idle(MOVES)) != IDLE):
            area = work_area(self.geometry().center())
            direction = -1 if self.x() - area.left() > 190 else 1
            if self.geometry().right() + 190 < area.right() and direction < 0:
                direction = random.choice([-1, 1])
            self.play(move, direction)
        else:
            choices = idle_choices(datetime.now(), self.idle_preference)
            self.play(self.choreography.choose_idle(choices, self.idle_preference))

    def paintEvent(self, event):
        if not self.image.isNull():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            if self.direction == 1:
                painter.translate(self.width(), 0)
                painter.scale(-1, 1)
            if self.gesture and self.action == IDLE and self.end_frame == 16:
                frame = self.clips[IDLE].currentFrameNumber()
                dip = max(0, 8 - abs(8 - frame)) * 0.012
                painter.translate(0, self.height() * dip)
                painter.scale(1, 1 - dip)
            painter.drawPixmap(self.rect(), self.image)
            if self.keepsake or self.envelope or self.star_hint or self.knock.active or self.dive.active:
                painter.scale(self.width() / 640, self.height() / 360)
                if self.keepsake:
                    paint = paint_star_lamp if self.action == STAR else paint_keepsake
                    paint(painter, self.keepsake, self.clips[self.action].currentFrameNumber())
                if self.envelope:
                    paint_envelope(painter)
                elif self.star_hint and self.action == LOOK and not self.calm:
                    paint_star_hint(painter, self.star_hint, self.clips[LOOK].currentFrameNumber())
                if self.knock.active:
                    self.knock.paint(painter)
                if self.dive.active and not (self.sleeping or self.dragging or self.quiet
                                             or self.manual_show or self.bubble.isVisible()):
                    self.dive.paint(painter)
            painter.end()

    def pat(self):
        if self.sleeping:
            self.sleep(False)
        elif self.can_perform() and not self.bubble.isVisible():
            self.last_contact = monotonic()
            self.drag_count = 0
            if self.action == SNACK and CAUGHT in self.paths:
                self.choreography.reset_touch(Emotion.SHY)
                self.play(CAUGHT, gesture=True)
                return
            self.play(self.choreography.touch(self.head_pat, self.idle_preference), gesture=True)

    def clear_star_hint(self):
        if self.star_hint:
            self.star_hint = None
            self.update()

    def cancel_interaction(self):
        self.knock.cancel()
        self.envelope = False
        self.clear_star_hint()
        self.keepsake = ""
        self.click.stop()
        self.drag_count = 0
        self.follow = ()
        self.hover_since = None
        self.choreography.reset_touch()
        self.anchor = None
        if self.dragging:
            self.dragging = False
            self.setCursor(Qt.OpenHandCursor)
        if self.gesture or self.mailing:
            self.play(IDLE)

    def can_perform(self):
        return (self.isVisible() and not self.sleeping and not self.dragging
                and not self.suspended and not self.thinking and not self.voice_action
                and not self.bubble.dots.isActive())

    def perform(self, name, *, keepsake=""):
        if self.can_perform():
            self.click.stop()
            self.bubble.hide()
            self.choreography.reset_touch()
            self.last_contact = monotonic()
            bow = ((SHY, 0, 66),) if name in STAGE_SHOWS and SHY in self.paths else ()
            self.play(name, follow=bow)
            self.manual_show = name != IDLE
            self.keepsake = keepsake

    def sleep(self, enabled):
        self.cancel_interaction()
        self.sleeping = enabled
        self.bubble.hide()
        wake = "超大伸懒腰" if "超大伸懒腰" in self.paths else "点击回应-元气挥手"
        self.play(self.sleep_action if enabled else wake)
        self.sleep_changed.emit(enabled)

    def react(self, text, emotion, *, prompt="", milestone=0):
        if self.sleeping or self.suspended or self.dragging or not self.isVisible():
            return
        self.last_contact = monotonic()
        self.drag_count = 0
        self.choreography.reset_touch()
        self.play(self.choreography.reply(text, emotion, prompt), reaction=emotion)
        self.say(text, emotion)
        self.milestone = milestone

    def expire_bubble(self):
        days = self.milestone
        self.bubble.hide()
        if days and not self.calm and self.can_perform():
            name = PLANE if days == 7 else STAR
            self.play(name if name in self.paths else IDLE, reaction=Emotion.HAPPY)
            self.say(f"相处第 {days} 天啦，送你一架纸飞机！" if days == 7
                     else "一起度过 30 天啦，来许个愿吧！", Emotion.HAPPY)

    def after_bubble(self):
        self.milestone = 0
        self.bubble_timer.stop()
        if self.reaction not in (None, Emotion.THINKING) and not self.quiet and self.can_perform():
            self.choreography.reset_touch(self.reaction)

    def finish_thinking(self):
        if self.thinking or self.bubble.emotion is Emotion.THINKING:
            self.bubble.hide()
        if (self.action == THINK or self.reaction is Emotion.THINKING) and not self.dragging:
            self.play(IDLE)

    def stop_reaction(self):
        self.click.stop()
        if self.reaction is not None:
            self.bubble.hide()
            self.play(IDLE)
        self.choreography.reset_touch()

    def say(self, text, emotion=Emotion.NORMAL):
        if self.sleeping or self.suspended or self.dragging or not self.isVisible():
            return
        self.click.stop()
        self.milestone = 0
        self.bubble_timer.stop()
        area = work_area(self.geometry().center())
        visible = "…" + text[-89:] if self.thinking and len(text) > 90 else bubble_excerpt(text)
        self.bubble.present(visible, self.geometry(), area, emotion, tall=self.action != emotion.action)
        if not self.thinking and emotion is not Emotion.THINKING:
            self.bubble_timer.start(min(15000, 4000 + len(visible) * 150))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.knock.active and self.knock.visits == 2:
                self.bubble.hide()
            self.knock.cancel()
            self.anchor = event.position().toPoint()
        elif event.button() == Qt.RightButton:
            self.menu.emit(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if self.anchor is None or not event.buttons() & Qt.LeftButton:
            return
        point = event.globalPosition().toPoint()
        if not self.dragging:
            if (point - self.pos() - self.anchor).manhattanLength() < QApplication.startDragDistance():
                return
            self.click.stop()
            self.choreography.reset_touch()
            now = monotonic()
            self.drag_count = self.drag_count + 1 if now - self.last_drag <= 12 else 1
            self.last_drag = self.last_contact = now
            self.dragging = True
            self.bubble.hide()
            self.setCursor(Qt.ClosedHandCursor)
            self.play(DRAG, gesture=True)
        self.move(fit(point - self.anchor, self.size(), work_area(point)))

    def land(self):
        path = self.paths.get(LAND)
        frames = (*range(GESTURE_START[LAND], LAND_CUT + 1), *range(LAND_REBOUND, LAND_END + 1))
        if path and all((path / f"f_{i + 1:04}.webp").is_file() for i in frames):
            protest = ((POUT, 0, None),) if self.drag_count == 3 and POUT in self.paths else ()
            self.play(LAND, gesture=True, follow=protest, end=LAND_END)
        else:
            self.play(IDLE)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or self.anchor is None:
            return
        head = self.anchor.y() < self.height() * 0.55
        self.anchor = None
        if self.dragging:
            self.dragging = False
            self.setCursor(Qt.OpenHandCursor)
            self.settings.setValue("position", self.pos())
            if self.can_perform():
                self.land()
            else:
                self.play(IDLE)
        elif self.sleeping or (self.can_perform() and not self.bubble.isVisible()):
            self.head_pat = head
            self.click.start()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.cancel_interaction()
            self.chat.emit()

    def hideEvent(self, event):
        self.voice(None)
        self.cancel_interaction()
        self.finish_thinking()
        self.bubble.hide()
        self.clips[self.action].pause()

    def showEvent(self, event):
        if self.passthrough:
            self.set_passthrough(True)
        self.update_playback()

    def update_playback(self):
        if self.suspended or not self.isVisible():
            self.clips[self.action].pause()
        else:
            self.clips[self.action].resume()

    def shutdown(self):
        self.dive.close()
        self.cancel_interaction()
        self.settings.setValue("position", self.pos())
        self.bubble.close()
        for clip in self.clips.values():
            clip.close()

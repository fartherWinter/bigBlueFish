"""Two three-beat plays and a star fishing interlude, open to first-time visitors."""

from datetime import date
from functools import partial
from math import pi, sin
from random import choice

from PySide6.QtCore import QPointF, QRectF, Qt, QTimeLine, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from .actions import IDLE, WAVE
from .diving import paint_fish
from .fog import LIGHT, TRAIL, fog_cue, fog_recap, paint_boat, paint_fog
from .harbor import basin, bubble, glint, glow, harbor, ripples, splash
from .painting import ease, outline, shade, sparkle
from .paths import FISH
from .postcards import paint_moon, paint_shoe
from .starbook import StarCard
from .stars import StarPool
from .story_chat import StoryButton
from .whale import drift_clock, swim

MOON = QRectF(51, 46, 235, 131)
BASIN = QRectF(353, 111, 211, 139)
SKETCH = QRectF(189, 236, 186, 112)
WATER = QRectF(370, 259, 223, 78)

PLAYBILL = """
    QDialog#theater {background:#091a40;}
    QLabel {color:#f3f7ff; font-size:16px;}
    QLabel#act {color:#ffdc9d; font-size:15px; font-weight:600;}
    QPushButton {background:#193459; border:1px solid #3a5377; color:#dcecff;
                 padding:8px 16px; border-radius:8px;}
    QPushButton#quiet {background:transparent; color:#b8cce6; border:1px solid transparent;
                       font-size:13px; padding:5px 7px;}
    QPushButton:hover, QPushButton#quiet:hover {background:#244469; color:white;}
    QPushButton:pressed, QPushButton#quiet:pressed {background:#132b50;}
    QPushButton#primary {background:#ffda96; border:1px solid #ffda96; color:#1c2943;
                         font-weight:600; padding:8px 20px;}
    QPushButton#primary:hover {background:#ffebbc; border-color:#ffebbc;}
    QPushButton#primary:pressed {background:#f8bb74;}
    QPushButton#primary:disabled {background:#193459; border-color:#3a5377; color:#c4d7ec;}
    QPushButton:focus, QPushButton#quiet:focus {border:1px solid #a2dfff;}
    QPushButton#primary:focus {border:1px solid #fff8da;}
"""


def _backdrop(p, night):
    p.drawImage(0, 0, harbor(dusk=True))
    if night:
        p.fillRect(0, 0, 640, 360, QColor(24, 29, 84, round(90 * night)))
    rope = QPainterPath(QPointF(-2, 11))
    rope.quadTo(265, 110, 642, 8)
    p.strokePath(rope, outline("#674351", 3))
    p.strokePath(rope, outline("#ffddac", 1.4))
    for i in range(1, 16):
        point = rope.pointAtPercent(i / 16)
        x, y = point.x(), point.y() + 5
        glow(p, x, y, 16, "#eaffb054")
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#fff7cd"))
        p.drawEllipse(QPointF(x, y), 3, 4)
    for x, y in ((92, 40), (240, 59)):
        p.setPen(outline("#ffdfad", 2))
        p.drawLine(x, y, x, 79)
        p.setBrush(QColor("#efad75"))
        p.setPen(outline("#8f5955", 2))
        p.drawRoundedRect(QRectF(x - 4, y - 9, 8, 21), 3, 3)
    for i, y in enumerate((241, 264, 289, 316, 345)):
        edge = 353 + 14 * i
        p.setPen(outline("#472c42", 2))
        p.setBrush(shade(y, y + 29, "#b87659", "#644050"))
        p.drawRoundedRect(QRectF(-4, y, edge + 4, 31), 3, 3)
        p.setPen(outline("#fab575", 1.3))
        p.drawLine(0, y + 2, edge - 2, y + 2)
        p.drawPoint(edge - 9, y + 8)
        p.setPen(outline("#6638223a", 1.4))
        for dx in (13, 73, 164, 286):
            p.drawLine(dx + 6 * i, y + 11, dx + 6 * i + 42, y + 10)


def _curtain(p, progress):
    edge = 322 * (1 - ease(progress, 0, 1))
    for side in (0, 1):
        p.save()
        if side:
            p.translate(640, 0)
            p.scale(-1, 1)
        p.translate(edge, 0)
        cloth = QPainterPath(QPointF(-324, 0))
        cloth.lineTo(0, 0)
        cloth.quadTo(-87 * progress, 173, 0, 360)
        cloth.lineTo(-324, 360)
        p.fillPath(cloth, shade(0, 360, "#3b4676", "#121d3d"))
        p.strokePath(cloth, outline("#efbc7b", 2))
        p.restore()


def _basin(p, rise, has_hat, seconds):
    basin(p, rise)
    if rise:
        p.save()
        p.setClipRect(QRectF(320, 40, 268, 162), Qt.IntersectClip)
        p.translate(450, 253 - 79 * rise - 17 * sin(pi * rise))
        p.scale(.62, .62)
        swim(p, seconds, hat=has_hat, stroke=1 - rise, curl=-1, flick=-.7, paddle=.8,
             blink=1 - ease(rise, .42, .73), joy=sin(pi * rise))
        p.restore()
        splash(p, 453, 202, rise)


def _paper(p, complete, awake):
    p.save()
    glow(p, 279, 313, 105, "#b106123d", 32)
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
        self.setMinimumSize(384, 216)
        self.setMouseTracking(True)
        self.hovered = None
        self.poses = {}
        for name in (IDLE, WAVE):
            folder = next(FISH.glob(f"*/{name}"), None)
            if folder:
                self.poses[name] = folder
        self.pet = QPixmap()
        self.frame = None
        self.motion = QVariantAnimation(self)
        self.motion.setStartValue(0.)
        self.motion.setEndValue(1.)
        self.motion.valueChanged.connect(self.update)
        self.drift = drift_clock(self)
        self.whale_offset = 0
        self.motion.finished.connect(self.start_drift)

    @property
    def whale_seconds(self):
        return self.whale_offset + (self.motion.currentTime() + self.drift.currentTime()) / 1000

    def start_drift(self):
        if self.step >= 2 and self.isVisible():
            self.drift.start()

    def advance(self):
        self.go_to((self.step + 1) % 4)

    def stop(self):
        self.drift.stop()
        self.motion.stop()

    def go_to(self, step):
        self.whale_offset = self.whale_seconds if step == 3 else 0
        self.stop()
        self.drift.setCurrentTime(0)
        self.knocked = False
        self.step = step
        if step == 0:
            self.used_knock = False
        self.motion.setDuration((620, 760, 840, 3400 if self.second else 2200)[step])
        self.hovered = None
        self.unsetCursor()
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

    def hit(self, position):
        if self.step == 3:
            return None
        center = QPointF(self.width() / 2, self.height() / 2)
        point = (position - center) / self.scale + QPointF(320, 180)
        if self.step == 1 and self.knows_knock and WATER.contains(point):
            return WATER
        target = self.targets[self.step]
        return target if target.contains(point) else None

    def mouseMoveEvent(self, event):
        target = self.hit(event.position())
        if target != self.hovered:
            self.hovered = target
            self.setCursor(Qt.PointingHandCursor if target else Qt.ArrowCursor)
            self.update()

    def leaveEvent(self, event):
        self.hovered = None
        self.unsetCursor()
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        target = self.hit(event.position())
        if target == WATER:
            self.knock()
        elif target:
            self.advance()

    def mouseDoubleClickEvent(self, event):
        # Qt turns the second press of a quick double knock into this event.
        self.mousePressEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if self.motion.state() == QVariantAnimation.Paused:
            self.motion.resume()
        elif self.drift.state() == QTimeLine.Paused:
            self.drift.setPaused(False)
        elif not self.step and self.motion.currentValue() != 1.:
            self.motion.start()

    def hideEvent(self, event):
        if self.motion.state() == QVariantAnimation.Running:
            self.motion.pause()
        if self.drift.state() == QTimeLine.Running:
            self.drift.setPaused(True)
        super().hideEvent(event)

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            p.translate(self.width() / 2, self.height() / 2)
            p.scale(self.scale, self.scale)
            p.translate(-320, -180)
            p.setClipRect(QRectF(0, 0, 640, 360))
            if self.second:
                paint_fog(p, self)
            else:
                _backdrop(p, ease(self.motion.currentValue(), .53, 1) if self.step == 3 else 0)
                self.paint_cast(p)
            if self.step < 3:
                self.paint_hint(p)
            if self.step == 0 and self.motion.currentValue() < 1:
                _curtain(p, self.motion.currentValue())

    def paint_hint(self, p):
        if self.step == 1 and self.knows_knock:
            ripples(p, 480, 300, 91, "#fff4c3")
            if self.knocked:
                bubble(p, 480, 282, 12)
                glint(p, 480, 282, 7)
        target = self.targets[self.step]
        x, y = {0: (235, 79) if self.second else (177, 89), 1: (505, 174),
                2: (316, 286) if self.second else (347, 253)}[self.step]
        if self.hovered:
            center = self.hovered.center()
            glow(p, center.x(), center.y(), self.hovered.width() * .68, "#62fff3ad",
                 self.hovered.height() * .72)
        r = 11 if self.hovered == target else 8
        glow(p, x, y, 26, "#ecffab3f")
        glint(p, x, y, r)
        glint(p, x + 10, y - 8, r * .46)

    def paint_pet(self, p, x, y, size):
        if not self.poses:
            glow(p, x, y - 23, 53, "#99ffb053")
            sparkle(p, x, y - 23, 22)
            return
        t = self.motion.currentValue()
        if self.step == 3 and WAVE in self.poses:
            name, frame = WAVE, 1 + round(83 * ease(t, .31, .92))
        else:
            name = IDLE if IDLE in self.poses else WAVE
            start, stop = ((127, 151), (151, 169), (169, 193), (193, 217))[self.step]
            frame = round(start + (stop - start) * t)
        if self.frame != (name, frame):
            self.frame = name, frame
            self.pet = QPixmap(str(self.poses[name] / f"f_{frame:04}.webp"))
            if self.pet.isNull():
                self.pet = QPixmap(str(self.poses[name] / "f_0001.webp"))
        p.drawPixmap(QRectF(x - 320 * size, y - 330 * size, 640 * size, 360 * size),
                     self.pet, QRectF(self.pet.rect()))

    def paint_cast(self, p):
        t = self.motion.currentValue()
        end = self.step == 3
        returned = self.step == 0 or (end and t >= .9)
        p.save()
        glow(p, 166, 133, 106, "#aeffba5e")
        p.translate(166, 120)
        p.scale(.74, .74)
        if end:
            p.rotate(8 * ease(t, .9, 1))
        paint_moon(p, shoes=self.shoes, dropped=not returned)
        if not self.shoes and returned:
            sparkle(p, 100, -59, 28)
        p.restore()
        rise = ease(t, 0, .8) if self.step == 2 else float(end)
        _basin(p, rise, self.hat and returned, self.whale_seconds)
        glow(p, 110, 312, 79, "#c21b162d", 12)
        self.paint_pet(p, 110, 314, .55)
        if not end or t < .23:
            p.save()
            if end:
                p.setOpacity(1 - ease(t, .01, .23))
            _paper(p, self.drawing == "complete", False)
            p.restore()

        drop = ease(t, 0, 1) if self.step == 1 else 1
        home = ease(t, .25, .9) if end else 0
        x = 240 + 66 * drop * (1 - home)
        y = 76 + 101 * drop * (1 - home)
        if end:
            # Swim up beside the moon, then across the tips above its eyes.
            x += 35 * sin(pi * home)
            fx = 282 - 125 * ease(t, .36, .80) + 108 * ease(t, .81, .95)
            fy = 291 - 207 * ease(t, .03, .53) + 116 * ease(t, .86, 1)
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
                    p.translate(0, 18)
                    p.rotate(180 * (1 - rise))
                    paint_boat(p)
                else:
                    bubble(p, 0, 0, 35)
                p.restore()
            _lost_item(p, self.shoes)
            p.restore()


class Theater(QDialog):
    def __init__(self, received: frozenset, knows_knock: bool, drawing: str, parent=None,
                 *, lamp="", second=False, stars=False, album=None, hover_hint=False):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.album = album
        self.hover_hint = hover_hint
        self.open_card = None
        self.open_voyage = False
        self.setObjectName("theater")
        self.setStyleSheet(PLAYBILL)
        self.resize(688, 528)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.stage = Stage(received, knows_knock, drawing, lamp)
        self.pool = StarPool(self.stage.hat)
        self.scenes = QStackedLayout()
        self.scenes.addWidget(self.stage)
        self.scenes.addWidget(self.pool)
        layout.addLayout(self.scenes, 1)
        panel = QVBoxLayout()
        panel.setContentsMargins(24, 6, 24, 19)
        panel.setSpacing(3)
        layout.addLayout(panel)
        title = QHBoxLayout()
        title.setSpacing(2)
        self.act = QLabel(objectName="act")
        title.addWidget(self.act)
        title.addStretch()
        self.switch = QPushButton(objectName="quiet")
        self.switch.clicked.connect(lambda: self.change_act(not self.stage.second))
        title.addWidget(self.switch)
        self.sail = QPushButton("去第三幕", objectName="quiet")
        self.sail.setToolTip("星潮夜航")
        self.sail.clicked.connect(self.depart)
        title.addWidget(self.sail)
        self.hunt = QPushButton(objectName="quiet")
        self.trails = QMenu(self.hunt)
        self.trails.aboutToShow.connect(self.fill_trails)
        self.hunt.clicked.connect(lambda: self.pool.guide_to(()))
        title.addWidget(self.hunt)
        self.keep = QPushButton(objectName="quiet")
        self.keep.clicked.connect(self.keep_card)
        title.addWidget(self.keep)
        self.bonus = QPushButton("捞星星", objectName="quiet")
        self.bonus.clicked.connect(self.toggle_bonus)
        title.addWidget(self.bonus)
        for button in (self.switch, self.sail, self.bonus):
            button.setStyleSheet("padding:5px 3px;")
        panel.addLayout(title)
        self.line = QLabel(wordWrap=True, alignment=Qt.AlignLeft | Qt.AlignVCenter)
        panel.addWidget(self.line)
        self.line.ensurePolished()
        # A wrapped line and the optional knock/chat button must not move the stage.
        self.line.setMinimumHeight(2 * self.line.fontMetrics().height())
        panel.addSpacing(8)
        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.knock = QPushButton("敲敲水面")
        self.knock.clicked.connect(self.stage.knock)
        self.to_chat = StoryButton(self, self.recap, result=QDialog.Accepted)
        close = QPushButton("合上小剧场", objectName="quiet")
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        actions.addStretch()
        actions.addWidget(self.knock)
        actions.addWidget(self.to_chat)
        self.next_button = QPushButton(objectName="primary")
        self.next_button.setDefault(True)
        self.next_button.clicked.connect(self.advance)
        actions.addWidget(self.next_button)
        panel.addLayout(actions)
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
        self.setTabOrder(self.switch, self.sail)
        self.setTabOrder(self.sail, self.hunt)
        self.setTabOrder(self.hunt, self.keep)
        self.setTabOrder(self.keep, self.bonus)
        self.setTabOrder(self.bonus, close)
        self.setTabOrder(close, self.knock)
        self.setTabOrder(self.knock, self.to_chat)
        self.setTabOrder(self.to_chat, self.next_button)
        self.stage.changed.connect(self.cue)
        self.stage.motion.finished.connect(self.cue)
        self.pool.changed.connect(self.star_cue)
        self.finished.connect(self.stage.stop)
        self.finished.connect(self.pool.motion.stop)
        self.change_act(second)
        if stars:
            self.toggle_bonus()

    def advance(self):
        if self.scenes.currentWidget() == self.pool:
            self.pool.choose()
        else:
            self.stage.advance()

    def depart(self):
        self.open_voyage = True
        self.accept()

    def toggle_bonus(self):
        if self.scenes.currentWidget() == self.pool:
            self.pool.reset()
            self.change_act(self.stage.second)
            return
        self.stage.stop()
        self.scenes.setCurrentWidget(self.pool)
        self.setWindowTitle("番外 · 小鲸鱼捞星星")
        self.bonus.setText("回第二幕" if self.stage.second else "回第一幕")
        self.switch.hide()
        self.sail.hide()
        self.knock.hide()
        self.pool.reset()
        self.pool.setFocus()

    def fill_trails(self):
        self.trails.clear()
        for name, routes in self.album.missing().items():
            if routes:
                label = f"{name} · 还有 {len(routes)} 张"
                self.trails.addAction(label, partial(self.pool.guide_to, choice(routes)))
            else:
                self.trails.addAction(f"{name} · 已集齐").setEnabled(False)

    def star_cue(self):
        pool = self.pool
        self.act.setText(f"小鲸鱼捞星星   {len(pool.caught)} / 3")
        self.line.setText(pool.line)
        self.next_button.setText(pool.action)
        self.next_button.setEnabled(not pool.busy)
        self.to_chat.setVisible(pool.complete)
        can_guide = self.album is not None and self.album.cards is not None
        self.hunt.setVisible(can_guide and not pool.busy and (not pool.caught or bool(pool.guide)))
        if self.hunt.isVisibleTo(self):
            self.hunt.setMenu(None if pool.guide else self.trails)
            self.hunt.setText("自由捞星" if pool.guide else "寻星引路")
        self.keep.setVisible(pool.complete and self.album is not None)
        if pool.complete:
            self.to_chat.set_story(pool.recap)
            if self.album is not None:
                if self.album.cards is None:
                    self.keep.hide()
                    self.line.setText("暂时读不懂星图册，原记录已保留。仍可带到聊天或重玩。")
                else:
                    found = self.album.find(tuple(pool.caught))
                    self.keep.setText("翻开图册" if found else "收进图册")
        elif not pool.busy and self.next_button.hasFocus():
            pool.setFocus()

    def keep_card(self):
        route = tuple(self.pool.caught)
        self.open_card = self.album.find(route)
        if self.open_card:
            self.accept()
            return
        card = StarCard(route, date.today(), self.pool.hat)
        if self.album.save((card, *self.album.cards)):
            self.keep.setText("翻开图册")
            tip = "回到桌面，等深深闲下来，把鼠标停在她身边试试。" if self.hover_hint else "在「潮汐手账」里也能翻到它。"
            self.line.setText(f"{card.name}收好啦！{tip}")
        else:
            self.line.setText("没能收进图册。请检查设置文件是否可写，再试一次。")

    def change_act(self, second):
        self.scenes.setCurrentWidget(self.stage)
        self.hunt.hide()
        self.keep.hide()
        self.next_button.setEnabled(True)
        self.switch.show()
        self.bonus.setText("捞星星")
        self.stage.second = second
        self.setWindowTitle("第二幕 · 雾里那一盏" if second else "退潮以后 · 谁把月亮晾起来了")
        self.act.setText("第二幕   ·   雾里那一盏" if second else "第一幕   ·   谁把月亮晾起来了")
        self.switch.setText("回第一幕" if second else "去第二幕")
        self.switch.setToolTip("谁把月亮晾起来了" if second else "雾里那一盏")
        self.stage.setAccessibleName("引航灯、水盆和航线" if second else "月亮、鲸鱼的水盆和小鱼画稿")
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
        self.stage.setAccessibleDescription(line)
        if stage.step == 2 and self.knock.hasFocus():
            self.next_button.setFocus()
        self.knock.setVisible(stage.step == 1 and stage.knows_knock)
        self.knock.setText("再敲一下" if stage.knocked else "敲敲水面")
        finished = stage.step == 3 and stage.motion.currentValue() == 1.
        self.sail.setVisible(finished and stage.second)
        if finished:
            self.to_chat.set_story(self.recap)
        self.to_chat.setVisible(finished)
        self.next_button.setText(action)

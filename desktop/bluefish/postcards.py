"""Tide Post: hand-drawn postcards and the paper props that return with them."""

from math import sin

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QTransform
from PySide6.QtWidgets import QDialog, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .painting import cradle_transform, ease, heart, outline, shade, sparkle
from .story_chat import StoryButton

PAPER_EDGE = "#994e72"
INK = "#30395f"
CAPTIONS = {
    "moon": ("月亮来信", "原来月亮的两个尖尖，是脚呀。", "月牙穿着纸拖鞋，右脚鞋面上有一颗红心。"),
    "sea": ("海底来信", "我说这是船。它说，帽子。", "小鲸鱼戴着倒扣的纸船，船舷上有一颗红心。"),
    "back": ("退潮以后", "它俩认识？！", "鲸鱼给月亮让了个位子，两个家伙一起泡脚。"),
}
STORIES = {
    "moon": "我拆开了月亮的回信，月牙穿着一双纸拖鞋，右脚那只还印着红心。",
    "sea": "海底的回信里，小鲸鱼把那只印着红心的纸船倒扣在头上，当成了纸帽。",
    "back": "我把回信翻过来，发现月亮和小鲸鱼正挤在一起泡脚。",
}


def _fold(p, color, *points):
    piece = QPainterPath(QPointF(*points[0]))
    for point in points[1:]:
        piece.lineTo(*point)
    piece.closeSubpath()
    p.fillPath(piece, QColor(color))
    p.strokePath(piece, outline(PAPER_EDGE, 2.5))


def paint_shoe(p, side):
    p.save()
    p.rotate(12 if side == -1 else -20)
    p.scale(side, 1)
    _fold(p, "#e587a7", (-33, 6), (46, 6), (37, 16), (-28, 16))
    _fold(p, "#ffafc8", (-33, 6), (-30, -11), (-16, -2), (7, -2), (14, -18), (46, 6))
    _fold(p, "#fff4fa", (-9, 6), (-2, -20), (25, -20), (46, 6))
    _fold(p, "#ffd3e0", (25, -20), (31, 6), (46, 6))
    if side == 1:
        heart(p, 11, -7, .96)
    p.restore()


def paint_hat(p, marked=True):
    _fold(p, "#fff4fa", (-53, 0), (-7, -49), (53, 0))
    _fold(p, "#ffafc8", (-7, -49), (11, 0), (53, 0))
    _fold(p, "#ffd3e0", (-64, -10), (64, -10), (48, 13), (-48, 13))
    _fold(p, "#e587a7", (-64, -10), (-28, 13), (-48, 13))
    _fold(p, "#ffafc8", (64, -10), (48, 13), (31, 13))
    if marked:
        heart(p, 0, 1, 1.03)


def _ripple(p, x, y, width):
    p.setBrush(QColor("#b9f3fc"))
    p.setPen(outline("#5fa1ca", 2))
    p.drawEllipse(QPointF(x, y), width, 8)
    p.setBrush(Qt.NoBrush)
    p.setPen(outline("#ffffff", 3))
    p.drawArc(QRectF(x - width * .8, y - 4, width * 1.6, 9), 201 * 16, 110 * 16)


def paint_keepsake(p: QPainter, route: str, frame: int):
    """Overlay a prop in 640×360 source space, keyed to the displayed frame."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    if route == "moon" and 54 <= frame <= 112:
        cradle_transform(p, frame)
        arrive = ease(frame, 54, 60) - ease(frame, 106, 112)
        p.setOpacity(arrive)
        for side in (-1, 1):
            p.save()
            p.translate(side * 172, -126 - 18 * (1 - arrive))
            p.scale(1.18, 1.18)
            paint_shoe(p, side)
            p.restore()
    elif route == "sea" and 132 <= frame <= 163:
        # A separate little pool survives just after the main splash subsides.
        rise = ease(frame, 132, 139) - ease(frame, 155, 163)
        p.setOpacity(rise)
        p.translate(419 + 45 * ease(frame, 132, 155), 324)
        _ripple(p, 0, 0, 79)
        bob = sin((frame - 139) * .28)
        p.translate(0, 9 - 23 * rise + 3 * bob)
        p.rotate(-6 * bob)
        paint_hat(p)
    p.restore()


def paint_envelope(p: QPainter):
    """One quiet visual hint beside the existing LOOK pose."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(452, 217)
    p.rotate(14)
    _fold(p, "#ffafc8", (-42, -28), (42, -28), (42, 28), (-42, 28))
    _fold(p, "#ffd3e0", (-42, 28), (0, -5), (42, 28))
    _fold(p, "#fff4fa", (-42, -28), (42, -28), (0, 6))
    heart(p, 0, 3, 1.17)
    sparkle(p, 45, -37, 12)
    sparkle(p, 58, -21, 6)
    p.restore()


def paint_moon(p, *, shoes=True, dropped=False):
    moon = QPainterPath(QPointF(-100, -60))
    moon.cubicTo(-70, 42, 70, 42, 100, -60)
    moon.cubicTo(118, 112, -118, 112, -100, -60)
    p.strokePath(moon, outline("#a46851", 6))
    p.fillPath(moon, shade(-3, 72, "#fff49e", "#ffb65b"))
    p.strokePath(moon, outline("#fff9c8", 2.5))
    if shoes:
        for side in ((-1,) if dropped else (-1, 1)):
            p.save()
            p.translate(side * 100, -59)
            p.scale(.88, .88)
            paint_shoe(p, side)
            p.restore()
    for side in (-1, 1):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#fc9b7c"))
        p.drawEllipse(QPointF(side * 39, 38), 11, 5)
        p.setPen(outline("#804851", 3))
        p.drawArc(QRectF(side * 24 - 7, 21, 14, 12), 198 * 16, 144 * 16)
    p.drawArc(QRectF(-6, 33, 12, 10), 192 * 16, 156 * 16)


def paint_whale(p, *, marked=True, hat=True, curl=0., flick=0., paddle=0., blink=0., joy=0.,
                turn=0.):
    """Neutral on paper. In water the flukes trail the bend of the tail stock."""
    joint = QTransform()
    # At the midpoint of a turn the tail is behind the head, not a flattened profile.
    side = 1 - turn
    joint.translate((115 - 4 * curl ** 2) * side + 86 * turn, (-18 - 33 * curl) * side + 6 * turn)
    joint.rotate(-14 * curl - 10 * flick + 19 * min(0, curl) ** 2)
    joint.scale(side, side * (1 + .18 * flick))

    def tail(x, y):
        return joint.map(QPointF(x, y))

    nose = -110 + 24 * turn
    body = QPainterPath(QPointF(nose, 6))
    body.cubicTo(nose, -72, 0, -90 - 6 * curl * side, 43, -31 - 10 * curl * side - 24 * turn)
    body.cubicTo(QPointF(72, (10 - 19 * curl) * side - 43 * turn),
                 QPointF(88 - 6 * curl ** 2 * side - 2 * turn, (16 - 30 * curl) * side - 21 * turn),
                 tail(-8, 1))
    body.cubicTo(tail(-42, 4), tail(-38, -27), tail(-48, -40))
    body.quadTo(tail(-14, -41), tail(-1, -16))
    body.quadTo(tail(6, -46), tail(40, -48))
    body.cubicTo(tail(30, -32), tail(43, -10), tail(7, -1))
    body.cubicTo(108 - 22 * turn, 97 - 14 * curl * side - 8 * turn, nose, 89, nose, 6)
    water = shade(-64, 53, "#d0f7ff", "#487ccb")
    water.setColorAt(.31, QColor("#88cefc"))
    p.fillPath(body, water)
    p.save()
    p.setClipPath(body, Qt.IntersectClip)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#e5fbff"))
    p.drawEllipse(QRectF(-135 + 34 * turn, 28, 202, 108))
    p.setBrush(QColor("#b8e6ff"))
    for x, y, r in ((-3, -35, 5), (10, -26, 3), (17, -33, 2), (27, -20, 4),
                    (45, -5, 3), (61, 7, 1.7), (81, 15, 2.4)):
        p.drawEllipse(QPointF(x + 83 * turn, y - 28 * curl * (x / 81) ** 2), r, r * .7)
    p.save()
    p.translate(23 * turn, 0)
    p.setPen(outline("#d9ffffff", 5))
    highlight = QPainterPath(QPointF(-85, -39))
    highlight.quadTo(-74, -51, -53, -53)
    p.drawPath(highlight)
    p.drawPoint(QPointF(-43, -54))
    p.restore()
    p.setPen(outline("#81efffff", 3))
    p.drawLine(tail(10, -16), tail(23, -33))
    p.drawLine(tail(-14, -16), tail(-29, -28))
    p.restore()
    p.strokePath(body, outline("#345d93", 3.5))
    fin = QPainterPath(QPointF(5, 11))
    fin.cubicTo(7, 44, 43, 57, 54, 46)
    fin.quadTo(27, 35, 29, 17)
    for direction in ((1, -1) if turn else (1,)):
        p.save()
        p.scale(direction, 1)
        p.translate(16 + 54 * turn if direction == 1 else 70, 13)
        p.rotate(44 * paddle - 19 * turn)
        if direction == -1:
            p.scale(turn, turn)
        p.translate(-16, -13)
        p.fillPath(fin, shade(10, 51, "#77b5ea", "#b2e7f7"))
        p.strokePath(fin, outline("#345d93", 3))
        p.restore()
    p.save()
    p.translate(57.5 * turn, 0)
    for x in (-84, -31):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffafbb"))
        p.drawEllipse(QPointF(x + (12 if x == -31 else -12), 13), 10, 5)
        p.setBrush(QColor("#ffe1de"))
        p.drawEllipse(QPointF(x + (10 if x == -31 else -14), 12), 3, 1.5)
        if blink < .75:
            p.setBrush(QColor(INK))
            p.drawEllipse(QPointF(x, 0), 5, 7 * (1 - blink))
            p.setBrush(Qt.white)
            p.drawEllipse(QPointF(x - 1, -3 * (1 - blink)), 2, 2 * (1 - blink))
        else:
            lid = QPainterPath(QPointF(x - 6, 2))
            lid.quadTo(x, 2 - 28 * (blink - .75), x + 6, 2)
            p.strokePath(lid, outline(INK, 3.5))
    mouth = QPainterPath(QPointF(-66 - joy, 8 - 3 * joy))
    mouth.cubicTo(-64, 16 + 7 * joy, -52, 16 + 7 * joy, -50 + joy, 8 - 3 * joy)
    if joy:
        mouth.quadTo(-58, 20 - 14 * joy, -66 - joy, 8 - 3 * joy)
        p.fillPath(mouth, QColor("#cc5879"))
    p.strokePath(mouth, outline(INK, 3))
    p.restore()
    if hat:
        p.save()
        p.translate(-40 * side, -60)
        p.rotate((-9 - 5 * paddle) * side)
        paint_hat(p, marked)
        p.restore()


def _scene(p, face):
    together = face == "back"
    sky, dusk = {"moon": ("#334483", "#eabde4"), "sea": ("#1675a5", "#a2ebed"),
                 "back": ("#4467a5", "#ffd9b5")}[face]
    p.fillRect(0, 0, 500, 186, shade(0, 186, sky, dusk))
    for x, y, r in ((56, 97, 7), (118, 55, 4), (177, 32, 7), (312, 21, 4),
                    (372, 46, 6), (446, 109, 8), (405, 155, 4), (103, 146, 5)):
        sparkle(p, x, y, r, "#ffdd95")
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 130))
    for i in range(45):
        r = 1 + i % 3 * .45
        p.drawEllipse(QPointF(12 + i * 107 % 481, 12 + i * 89 % 153), r, r)
    # Clouds sit just behind the waterline.
    for x, y, r in ((0, 182, 64), (66, 184, 39), (112, 187, 21), (405, 183, 28),
                    (455, 181, 50), (500, 185, 32)):
        p.drawEllipse(QPointF(x, y), r, r * .7)
    p.fillRect(0, 183, 500, 57, shade(183, 240, "#8ccbd5", "#427ca9"))
    p.setPen(outline("#fffbdf", 2))
    p.drawLine(0, 183, 500, 183)
    p.setPen(outline("#c5efef", 2))
    for i in range(28):
        x, y = i * 139 % 497, 188 + i * 19 % 48
        p.drawLine(x, y, x + 8 + i * 7 % 29, y)
    if face != "sea":
        p.save()
        if together:
            p.translate(132, 146)
            p.scale(.72, .72)
        else:
            p.translate(250, 110)
            sparkle(p, -27, -59, 12)
            sparkle(p, 13, -29, 7)
        p.rotate(6)
        paint_moon(p)
        p.restore()
    if face != "moon":
        p.save()
        if together:
            p.translate(358, 150)
            p.scale(.74, .74)
        else:
            p.translate(230, 139)
        paint_whale(p, marked=not together)
        p.restore()
    for x in ((132, 358) if together else (250,)):
        _ripple(p, x, 198, 70 if together else 90)
        sparkle(p, x - 27, 215, 6)
        sparkle(p, x + 8, 226, 4)


def _inscription(p, face):
    title, note, _ = CAPTIONS[face]
    font = QFont()
    font.setFamilies(["KaiTi", "Microsoft YaHei UI"])
    font.setPixelSize(19)
    p.setFont(font)
    p.setPen(QColor("#fffdee"))
    p.drawText(21, 34, title)
    # A cancellation mark shaped like the paper plane on the way out.
    p.save()
    p.translate(457, 44)
    p.rotate(-12)
    p.setPen(outline("#fffde1", 1.5))
    p.setBrush(Qt.NoBrush)
    for radius in (25, 29):
        p.drawEllipse(QPointF(), radius, radius)
    for y in (-5, 1, 7):
        wave = QPainterPath(QPointF(-53, y))
        wave.cubicTo(-44, y - 8, -37, y + 8, -24, y)
        p.drawPath(wave)
    plane = QPainterPath(QPointF(-16, -10))
    for point in ((18, -5), (-12, 13), (-5, 2), (18, -5), (-6, 0), (-16, -10)):
        plane.lineTo(*point)
    p.drawPath(plane)
    p.restore()
    p.setPen(outline("#e2d4bc", 1))
    p.drawLine(24, 295, 476, 295)
    p.setPen(QColor(INK))
    font.setPixelSize(24)
    p.setFont(font)
    p.drawText(24, 283, note)
    p.setPen(QColor("#426877"))
    font.setPixelSize(20)
    p.setFont(font)
    p.drawText(407, 324, "— 深深")


class _Picture(QWidget):
    def __init__(self, route):
        super().__init__()
        self.setMinimumSize(320, 220)
        self.show_face(route)

    def show_face(self, face):
        self.face = face
        title, note, description = CAPTIONS[face]
        self.setAccessibleName(title)
        self.setAccessibleDescription(f"{description} 深深：“{note}”")
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            scale = min(self.width() / 500, self.height() / 344)
            p.translate((self.width() - 500 * scale) / 2, (self.height() - 344 * scale) / 2)
            p.scale(scale, scale)
            edge = QPainterPath()
            edge.addRoundedRect(QRectF(.5, .5, 499, 343), 10, 10)
            p.setClipPath(edge)
            p.fillPath(edge, QColor("#fffaec"))
            _scene(p, self.face)
            _inscription(p, self.face)
            p.strokePath(edge, outline("#76635144", 1))


class Postcard(QDialog):
    play_requested = Signal()

    def __init__(self, route: str, both: bool, can_play: bool, parent=None):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.route = route
        self.setWindowTitle(f"潮汐邮局 · {CAPTIONS[route][0]}")
        self.resize(528, 422)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 12)
        layout.setSpacing(12)
        self.picture = _Picture(route)
        layout.addWidget(self.picture, 1)
        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.flip = QPushButton("翻面", self)
        self.flip.setVisible(both)
        self.flip.clicked.connect(self.turn)
        actions.addWidget(self.flip)
        self.to_chat = StoryButton(self, STORIES[route])
        actions.addWidget(self.to_chat)
        actions.addStretch()
        self.play = QPushButton("看看它现在在哪儿", self)
        self.play.setVisible(can_play)
        self.play.clicked.connect(self.request_show)
        actions.addWidget(self.play)
        keep = QPushButton("收好", objectName="primary")
        keep.setDefault(True)
        keep.clicked.connect(self.accept)
        actions.addWidget(keep)
        layout.addLayout(actions)
        keep.setFocus()

    def turn(self):
        back = self.picture.face != "back"
        self.picture.show_face("back" if back else self.route)
        self.to_chat.set_story(STORIES[self.picture.face])
        self.flip.setText("翻回正面" if back else "翻面")

    def request_show(self):
        self.accept()
        self.play_requested.emit()

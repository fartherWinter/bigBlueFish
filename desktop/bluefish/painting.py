"""Shared drawing primitives for offline choreography and live props."""

from contextlib import contextmanager
from functools import lru_cache
from math import cos, pi, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QLinearGradient, QPainterPath, QPen

from .actions import IDLE, WAVE

DANCE = "可爱宅舞"


def ease(t, start, end):
    v = max(0, min(1, (t - start) / (end - start)))
    return v * v * (3 - 2 * v)


def arc(t, start, end):
    """A ballistic hop with a definite take-off and landing."""
    u = max(0, min(1, (t - start) / (end - start)))
    return 4 * u * (1 - u)


def cradle_transform(p, t):
    """Keep the live paper shoes aligned with the baked moon's moving tips."""
    lift = ease(t, 14, 54) - ease(t, 113, 154)
    swing = tau * (t - 54) / 76
    p.translate(320 + 34 * lift * sin(swing), 330 - (64 + 9 * cos(2 * swing)) * lift)
    p.rotate(7 * lift * sin(swing))
    return lift, swing


@lru_cache(maxsize=8)
def _image(directory, frame):
    path = directory / f"f_{frame:04}.webp"
    image = QImage(str(path))
    if image.isNull():
        raise ValueError(f"Cannot read pose: {path}")
    return image


def _patch(p, image, points, dx=0, dy=0):
    mask = QPainterPath(QPointF(*points[0]))
    for point in points[1:]:
        mask.lineTo(*point)
    mask.closeSubpath()
    p.save()
    p.setClipPath(mask, Qt.IntersectClip)
    p.drawImage(dx, dy, image)
    p.restore()


def pose(p, sources, name, frame, x=320, y=330, size=1, tilt=0, *, squash=0, free_arms=False):
    # The shoes in the source poses meet the floor at (320, 330).
    image = _image(sources[name], round(frame))
    p.save()
    p.translate(x, y)
    p.rotate(tilt)
    p.scale(size * (1 + .6 * squash), size * (1 - squash))
    p.translate(-320, -330)
    # Below the shoes some poses carry faint encoder residue all the way to row 359.
    p.drawImage(0, 0, image, 0, 0, 640, 340)
    if free_arms:
        # Restore the collar, apron and hair behind the arms of front poses.
        _patch(p, _image(sources[IDLE], 1),
               ((259, 239), (267, 211), (290, 207), (307, 213), (324, 213),
                (343, 206), (370, 212), (376, 241), (350, 260), (278, 260)), 4, -3)
        _patch(p, _image(sources[DANCE], 45),
               ((253, 240), (273, 238), (291, 248), (339, 248), (356, 237),
                (378, 240), (376, 278), (346, 280), (334, 266), (292, 266),
                (282, 278), (254, 278)), 0, 3)
        hair = _image(sources[WAVE], 80)
        for side in (-1, 1):
            _patch(p, hair, [(315 + side * u, v) for u, v in (
                (27, 226), (38, 232), (53, 241), (56, 252),
                (45, 257), (36, 248), (27, 244))], 4, -10)
    body = p.worldTransform()
    p.restore()
    return body


def _hand(p, sources, side, x, y, scale, fist):
    p.save()
    p.translate(x, y)
    p.scale(side * scale, scale)
    if fist:
        p.translate(-363, -225)
        _patch(p, _image(sources[DANCE], 116),
               ((353, 223), (355, 219), (359, 218), (362, 216), (366, 216),
                (371, 222), (372, 229), (370, 235), (364, 238), (357, 235), (353, 230)))
    else:
        p.translate(-315, -245)
        _patch(p, _image(sources["原地专心玩魔方"], 116),
               ((307, 242), (309, 237), (313, 236), (314, 232), (317, 232),
                (322, 236), (327, 241), (328, 249), (324, 257), (319, 260),
                (312, 256), (307, 252)))
    p.restore()


def _sleeve(p, wrist, bend):
    # The inner boundary follows the apron ruffle in the original pose.
    # Start the fabric under it, so the end of the stroke is never visible.
    outside = QPainterPath(QPointF(26, 207))
    outside.cubicTo(27, 221, 24, 231, 17, 242)
    outside.lineTo(0, 242)
    outside.lineTo(0, 330)
    outside.lineTo(160, 330)
    outside.lineTo(160, 160)
    outside.lineTo(26, 160)
    outside.closeSubpath()
    p.setClipPath(outside, Qt.IntersectClip)
    sleeve = QPainterPath(QPointF(15, 226))
    elbow = QPointF(39 + bend, (226 + wrist.y()) / 2 + 15)
    sleeve.cubicTo(QPointF(30 + .45 * bend, 226), elbow, wrist)
    p.strokePath(sleeve, QPen(QColor("#171a35"), 20, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin))
    fabric = shade(216, 250, "#30385d", "#202646")
    p.strokePath(sleeve, QPen(QBrush(fabric), 17, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin))
    cuff = sleeve.pointAtPercent(.79)
    direction = wrist - cuff
    cross = QPointF(-direction.y(), direction.x()) * (8 / max(1, direction.manhattanLength()))
    trim = QPainterPath(cuff - cross)
    trim.lineTo(cuff + cross)
    p.strokePath(trim, outline("#b9a5ab", 1.3))


@contextmanager
def hold(p, sources, body, palms, scale=1, *, fist=False, bend=0):
    """Anchor sleeves to the pose while fingers stay in the prop's coordinates."""
    scene = p.worldTransform()
    to_body, _ = body.inverted()
    for side, (x, y) in zip((-1, 1), palms):
        wrist = to_body.map(scene.map(QPointF(x, y + 3 * scale)))
        p.save()
        p.setWorldTransform(body)
        p.translate(315, 0)
        p.scale(side, 1)
        _sleeve(p, QPointF(side * (wrist.x() - 315), wrist.y()), bend)
        p.restore()
    p.save()
    try:
        yield
    finally:
        p.restore()
    for side, (x, y) in zip((-1, 1), palms):
        _hand(p, sources, side, x, y, scale, fist)


def outline(color, width):
    return QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def shade(top, bottom, light, dark):
    fill = QLinearGradient(0, top, 0, bottom)
    fill.setColorAt(0, QColor(light))
    fill.setColorAt(1, QColor(dark))
    return fill


def heart(p, x, y, size):
    p.save()
    p.translate(x, y)
    p.scale(size, size)
    shape = QPainterPath()
    shape.moveTo(0, 12)
    shape.cubicTo(-26, -6, -7, -17, 0, -7)
    shape.cubicTo(7, -17, 26, -6, 0, 12)
    p.fillPath(shape, QColor("#f16183"))
    p.strokePath(shape, outline("#fff0eb", 2))
    p.restore()


def star(p, x, y, radius, angle=0, *, color=None):
    if radius < 1:
        return
    p.save()
    p.translate(x, y)
    p.rotate(angle)
    p.scale(radius / 32, radius / 32)
    shape = QPainterPath()
    shape.moveTo(0, -32)
    for i in range(1, 11):
        r = 18 if i % 2 else 32
        shape.lineTo(r * sin(i * pi / 5), -r * cos(i * pi / 5))
    shape.closeSubpath()
    p.strokePath(shape, outline("#325982" if color else "#a66441", 7))
    p.fillPath(shape, shade(-23, 25, "#fffde2" if color else "#fff89c", color or "#ffa433"))
    p.strokePath(shape, outline("#fff3bf", 3))
    p.setPen(outline("#674155", 4))
    for side in (-1, 1):
        p.drawLine(QPointF(side * 8, -3), QPointF(side * 8, 1))
    p.drawArc(QRectF(-3, 1, 6, 6), 198 * 16, 144 * 16)
    p.restore()


def sparkle(p, x, y, radius, color="#ffcf61"):
    if radius < 1:
        return
    shape = QPainterPath()
    shape.moveTo(x, y - radius)
    for dx, dy in ((0.72, 0), (0, 1), (-0.72, 0), (0, -1)):
        shape.quadTo(x, y, x + radius * dx, y + radius * dy)
    p.fillPath(shape, QColor(color))
    p.strokePath(shape, outline("#fffbea", 1.6))

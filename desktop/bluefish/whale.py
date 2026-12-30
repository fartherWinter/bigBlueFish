"""Motion shared by the visitor on the desktop and in both plays."""

from math import sin, tau

from PySide6.QtCore import QEasingCurve, QTimeLine

from .painting import ease
from .postcards import paint_whale


def drift_clock(widget):
    """Only run while the whale is waiting on screen, never to advance a cue."""
    clock = QTimeLine(12000, widget)
    clock.setEasingCurve(QEasingCurve.Linear)
    clock.setUpdateInterval(40)
    clock.setLoopCount(0)
    clock.valueChanged.connect(widget.update)
    return clock


def swim(p, seconds, *, hat=False, stroke=0., curl=0., flick=0., paddle=0., blink=0., joy=0.,
         turn=0.):
    """Blend a directed stroke into the slower breathing and paddling cycle."""
    cycle = seconds % 12
    wave = tau * cycle / 3
    beat = 1.5 * wave + .34 * sin(wave)
    rest = 1 - stroke
    for when in (1.6, 5.2, 9.75):
        blink = max(blink, rest * (1 - ease(abs(cycle - when), .038, .13)))
    p.save()
    p.translate(rest * 3 * sin(wave / 2), -rest * (5 * sin(wave) + sin(beat)))
    p.rotate(rest * (2.6 * sin(wave - .8) + sin(beat)))
    breath = rest * .019 * sin(wave + .4)
    p.scale(1 - breath * .6, 1 + breath)
    paint_whale(p, hat=hat, curl=stroke * curl + rest * .43 * sin(beat),
                flick=stroke * flick + rest * .62 * sin(beat - .85),
                paddle=stroke * paddle + rest * .52 * sin(beat + 1.3),
                blink=blink, joy=joy, turn=turn)
    p.restore()

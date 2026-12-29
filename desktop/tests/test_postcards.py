import pytest
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest

from bluefish.postcards import Postcard, paint_keepsake


@pytest.fixture
def cards(qt):
    opened = []

    def show(route, both=True, can_play=True):
        card = Postcard(route, both, can_play)
        opened.append(card)
        card.setAttribute(Qt.WA_DontShowOnScreen)
        card.show()
        qt.processEvents()
        return card

    yield show
    for card in opened:
        card.close()
        card.deleteLater()


def test_postcards_have_two_fronts_and_one_shared_back(cards):
    moon, sea = cards("moon"), cards("sea")
    fronts = [card.picture.grab().toImage() for card in (moon, sea)]
    assert fronts[0] != fronts[1]
    backs = []
    for card, front in zip((moon, sea), fronts):
        QTest.keyClick(card.flip, Qt.Key_Space)
        backs.append(card.picture.grab().toImage())
        assert backs[-1] != front
        card.flip.click()
        assert card.picture.grab().toImage() == front
    assert backs[0] == backs[1]


def test_first_card_and_show_request_respect_dialog_lifetime(cards):
    first = cards("moon", both=False, can_play=False)
    assert not first.flip.isVisible() and not first.play.isVisible()
    QTest.keyClick(first, Qt.Key_Escape)
    assert not first.isVisible()
    card = cards("sea")
    visible_at_request = []
    card.play_requested.connect(lambda: visible_at_request.append(card.isVisible()))
    card.play.click()
    assert visible_at_request == [False]


@pytest.mark.parametrize("route, frame", [("moon", 73), ("sea", 147)])
@pytest.mark.parametrize("width, height", [(270, 152), (540, 304)])
def test_props_avoid_the_face_and_leave_idle_transparent(route, frame, width, height):
    image = QImage(width, height, QImage.Format_RGBA8888)
    for t in (0, frame, 167):
        image.fill(Qt.transparent)
        with QPainter(image) as p:
            p.scale(width / 640, height / 360)
            original = p.transform()
            paint_keepsake(p, route, t)
            assert p.transform() == original
        alpha = Image.frombytes("RGBA", (width, height), bytes(image.constBits())).getchannel("A")
        if t != frame:
            assert alpha.getbbox() is None
            continue
        left, top, right, bottom = alpha.getbbox()
        assert left > 0 and top > 0 and right < width and bottom < height
        assert not alpha.crop((width * .4, height * .1, width * .6, height * .58)).getbbox()

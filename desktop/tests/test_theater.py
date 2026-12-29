import pytest
from PySide6.QtCore import QAbstractAnimation, QPoint, Qt
from PySide6.QtTest import QTest

from bluefish.theater import Theater


@pytest.fixture
def show(qt, monkeypatch, tmp_path):
    # The show must be playable even without the optional pose cache.
    monkeypatch.setattr("bluefish.theater.FISH", tmp_path)
    dialogs = []

    def open_show(received=(), knows_knock=False, drawing=""):
        dialog = Theater(frozenset(received), knows_knock, drawing)
        dialogs.append(dialog)
        dialog.setAttribute(Qt.WA_DontShowOnScreen)
        dialog.show()
        qt.processEvents()
        return dialog

    yield open_show
    for dialog in dialogs:
        dialog.close()
        dialog.deleteLater()


def test_first_visit_can_play_entirely_by_keyboard_and_replay(show):
    dialog = show()
    motion = dialog.stage.motion
    motion.setCurrentTime(motion.duration())
    start = dialog.stage.grab().toImage()
    QTest.keyClick(dialog, Qt.Key_Return)
    assert "星星" in dialog.line.text() and not dialog.knock.isVisible()
    QTest.keyClick(dialog.next_button, Qt.Key_Space)
    assert "泡泡" in dialog.line.text() and "画完" in dialog.line.text()
    QTest.keyClick(dialog, Qt.Key_Return)
    motion.setCurrentTime(motion.duration())
    assert dialog.next_button.text() == "再演一次"
    assert dialog.stage.grab().toImage() != start
    QTest.keyClick(dialog, Qt.Key_Return)
    motion.setCurrentTime(motion.duration())
    assert dialog.stage.grab().toImage() == start
    QTest.keyClick(dialog, Qt.Key_Return)
    QTest.keyClick(dialog, Qt.Key_Escape)
    assert not dialog.isVisible() and motion.state() == QAbstractAnimation.Stopped


def test_stage_hits_follow_scaled_art_and_only_advance_in_order(show):
    dialog = show(("moon", "sea"), True, "partial")
    stage = dialog.stage
    stage.setFixedSize(960, 450)  # 1.25× plus an 80 px margin on each side.
    water = QPoint(680, 377)
    fish = QPoint(432, 364)
    QTest.mouseClick(stage, Qt.LeftButton, pos=fish)
    assert stage.step == 0
    QTest.mouseClick(stage, Qt.LeftButton, pos=QPoint(287, 172))
    assert "拖鞋" in dialog.line.text()
    QTest.mouseClick(stage, Qt.LeftButton, pos=water)
    assert "再敲" in dialog.line.text()
    QTest.mouseDClick(stage, Qt.LeftButton, pos=water)
    assert "纸帽" in dialog.line.text() and "补上尾巴" in dialog.line.text()
    QTest.mouseClick(stage, Qt.LeftButton, pos=fish)
    assert dialog.next_button.text() == "再演一次"


def test_basin_is_always_available_even_after_a_single_knock(show):
    dialog = show(("sea",), True, "complete")
    dialog.stage.setFixedSize(640, 360)
    dialog.next_button.click()
    assert "星星" in dialog.line.text()
    QTest.keyClick(dialog.knock, Qt.Key_Space)
    QTest.mouseClick(dialog.stage, Qt.LeftButton, pos=QPoint(453, 193))
    assert not dialog.knock.isVisible()
    assert "纸帽" in dialog.line.text() and "点上眼睛" in dialog.line.text()

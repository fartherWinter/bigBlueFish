import pytest
from PySide6.QtCore import QAbstractAnimation, QPoint, QSettings, Qt, QTimeLine
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QMessageBox, QPushButton

from bluefish.diving import Dive, Drawing
from bluefish.knock import HELLO, KNOWN, KnockCard
from bluefish.theater import Theater


@pytest.fixture
def play(qt, monkeypatch, tmp_path):
    monkeypatch.setattr("bluefish.theater.FISH", tmp_path)
    dialog = Theater(frozenset(), False, "")
    dialog.setAttribute(Qt.WA_DontShowOnScreen)
    dialog.show()
    yield dialog
    dialog.close()
    dialog.deleteLater()


@pytest.mark.parametrize("second", [False, True])
def test_interrupted_act_resumes_at_the_same_frame_and_finishes_once(play, second):
    if second:
        play.switch.click()
    stage = play.stage
    motion = stage.motion
    finished = []
    motion.finished.connect(lambda: finished.append(stage.step))
    for step in range(4):
        halfway = motion.duration() // 2
        motion.setCurrentTime(halfway)
        play.hide()
        assert motion.state() == QAbstractAnimation.Paused
        play.show()
        assert motion.state() == QAbstractAnimation.Running and motion.currentTime() == halfway
        assert not play.to_chat.isVisible() and not play.sail.isVisible()
        motion.setCurrentTime(motion.duration())
        if step < 3:
            play.next_button.click()
    assert finished == [0, 1, 2, 3]
    assert play.to_chat.isVisible() and play.sail.isVisible() == second
    assert play.to_chat.story == play.recap
    stage.drift.setCurrentTime(700)
    play.hide()
    assert stage.drift.state() == QTimeLine.Paused
    play.show()
    assert stage.drift.state() == QTimeLine.Running and stage.drift.currentTime() == 700
    assert finished == [0, 1, 2, 3]


def test_changing_or_leaving_an_act_discards_its_animation(play):
    play.stage.go_to(3)
    play.stage.motion.setCurrentTime(500)
    play.switch.click()
    assert play.stage.second and play.stage.step == 0 and not play.to_chat.isVisible()
    play.bonus.click()
    assert play.stage.motion.state() == QAbstractAnimation.Stopped
    play.pool.choose()
    play.bonus.click()
    assert play.pool.motion.state() == QAbstractAnimation.Stopped
    assert play.stage.step == 0 and not play.to_chat.isVisible()
    play.stage.go_to(3)
    QTest.keyClick(play, Qt.Key_Escape)
    assert play.stage.motion.state() == QAbstractAnimation.Stopped


@pytest.fixture
def blocked(tmp_path):
    # A regular file blocks creation of the settings directory until the user repairs it.
    obstacle = tmp_path / "blocked"
    obstacle.touch()
    return QSettings(str(obstacle / "settings.ini"), QSettings.IniFormat), obstacle


def test_failed_drawing_save_retries_in_place_and_preserves_old_choice(qt, monkeypatch, blocked):
    settings, obstacle = blocked
    settings.setValue(Dive.DRAWING, "partial")
    dive = Dive(settings)
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[-1]))

    def choose(dialog):
        dialog.setAttribute(Qt.WA_DontShowOnScreen)
        dialog.show()
        keep = next(b for b in dialog.findChildren(QPushButton) if b.text() == "收好")
        keep.click()
        assert warnings and dialog.isVisible() and dive.saved == "partial"
        obstacle.rename(obstacle.with_suffix(".old"))
        keep.click()
        assert not dialog.isVisible() and dialog.result() == QDialog.Accepted
        return dialog.result()

    monkeypatch.setattr(Drawing, "exec", choose)
    dive.start()
    dive._surface(None)
    assert dive.saved == "complete" and (obstacle / "settings.ini").is_file()
    assert QSettings(settings.fileName(), settings.format()).value(Dive.DRAWING) == "complete"


def test_failed_knock_card_can_be_retried_without_unlocking_early(qt, blocked):
    settings, obstacle = blocked
    card = KnockCard(settings, False)
    card.setAttribute(Qt.WA_DontShowOnScreen)
    card.show()
    try:
        for attempt in range(2):
            QTest.keyClick(card.water, Qt.Key_Space)
            assert not settings.contains(KNOWN)
            QTest.keyClick(card.water, Qt.Key_Space)
            if attempt == 0:
                assert not settings.contains(KNOWN) and "重试" in card.label.text()
                obstacle.rename(obstacle.with_suffix(".old"))
        assert card.label.text() == HELLO and settings.value(KNOWN, False, bool)
        assert (obstacle / "settings.ini").is_file()
    finally:
        card.close()
        card.deleteLater()


def test_failed_desktop_knock_explains_how_to_retry(fish, blocked, monkeypatch):
    settings, _ = blocked
    sprite = fish.sprite
    messages = []
    monkeypatch.setattr(sprite, "settings", settings)
    monkeypatch.setattr(sprite, "say", messages.append)
    monkeypatch.setattr(sprite, "allow_attention", lambda: True)
    point = sprite.geometry().center()
    sprite.knock.start(False)
    for _ in range(2):
        sprite.next_action()
        sprite.knock.sense(point + QPoint(900, 0))
        sprite.knock.sense(point)
    assert not settings.contains(KNOWN) and "敲敲海面" in messages[-1] and "重试" in messages[-1]

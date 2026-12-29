from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMenu, QPushButton
import pytest

from bluefish.diving import Dive, Drawing


@pytest.fixture
def dive(tmp_path, qt):
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    session = Dive(settings)
    yield session
    session.close()


def lantern(dive):
    image = QImage(640, 360, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as painter:
        dive.paint(painter)
    return image


@pytest.mark.parametrize("minutes", [15, 25])
def test_suspend_excludes_locked_time_and_timeout_only_changes_the_light(dive, minutes, monkeypatch):
    now = 0
    monkeypatch.setattr("bluefish.diving.monotonic", lambda: now)
    changes = []
    dive.changed.connect(lambda: changes.append((dive.active, dive.ready)))
    dive.settings.setValue("focus", True)
    dive.start(minutes)
    lit = lantern(dive)
    assert lit.pixelColor(470, 310).alpha() and dive.timer.isActive()
    now = minutes * 60 - 1
    dive.paused(True)
    now += 3000
    dive.paused(True)
    assert not dive.ready and not dive.timer.isActive()
    dive.settings.setValue("quiet", True)
    dive.paused(False)
    assert not dive.ready and dive.timer.interval() == 1000
    now += 1
    dive.timer.timeout.emit()
    assert changes == [(True, False), (True, True)]
    assert lantern(dive) != lit and not dive.saved
    assert dive.finish() == "complete"
    assert not dive.finish() and changes[-1] == (False, False)
    assert dive.settings.value("focus") and dive.settings.value("quiet")
    assert lantern(dive).pixelColor(470, 310).alpha() == 0


def test_no_session_history_and_manual_dive_has_no_deadline(dive):
    dive.start(15)
    assert dive.finish() == "partial"
    dive.start()
    assert dive.active and not dive.ready and not dive.timer.isActive()
    assert dive.finish() == "complete"
    dive.start(25)
    dive.close()
    assert not dive.timer.isActive()
    assert not dive.settings.allKeys()
    assert not Dive(dive.settings).active


def test_only_explicitly_kept_sketch_replaces_the_previous_one(dive, monkeypatch):
    def trigger(label):
        menu = QMenu()
        dive.add_menu(menu, None)
        action = next(a for a in menu.actions()[0].menu().actions() if a.text() == label)
        action.trigger()

    def choose(dialog):
        dialog.setAttribute(Qt.WA_DontShowOnScreen)
        dialog.show()
        if button == "Esc":
            QTest.keyClick(dialog, Qt.Key_Escape)
        else:
            option = next(btn for btn in dialog.findChildren(QPushButton) if btn.text() == button)
            QTest.keyClick(option, Qt.Key_Space)
        return dialog.result()

    monkeypatch.setattr(Drawing, "exec", choose)
    button = "收好"
    trigger("15 分钟")
    trigger("提前上浮，看看小画")
    assert dive.saved == "partial"
    for button in ("Esc", "不保存"):
        trigger("我叫你再上来")
        trigger("上浮，看看小画")
        assert dive.saved == "partial" and not dive.active
    button = "收好"
    trigger("我叫你再上来")
    trigger("上浮，看看小画")
    button = "合上"
    trigger("看看收好的画")
    assert Dive(dive.settings).saved == "complete"

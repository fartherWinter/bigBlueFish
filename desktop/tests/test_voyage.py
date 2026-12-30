from datetime import date

import pytest
from PySide6.QtCore import QAbstractAnimation, QPoint, QRect, Qt, QTimeLine
from PySide6.QtTest import QTest

from bluefish.starbook import STARBOOK, StarBook, StarCard
from bluefish.voyage import Voyage


@pytest.fixture
def play(qt):
    dialog = Voyage()
    dialog.setAttribute(Qt.WA_DontShowOnScreen)
    dialog.show()
    qt.processEvents()
    yield dialog
    dialog.close()
    dialog.deleteLater()


def test_three_free_courses_have_distinct_sea_endings_and_replay_in_place(play, qt):
    play.resize(play.minimumSizeHint())
    qt.processEvents()
    stage = play.stage
    frame = stage.geometry()
    endings = []
    for name, event in (("小鱼座", "珊瑚尾小鱼"), ("风帆座", "小纸船"), ("贝壳座", "小月亮")):
        assert name in play.act.text() and not stage.hat
        for i in range(3):
            QTest.keyClick(play, Qt.Key_Return)
            assert stage.busy and not play.next_button.isEnabled()
            assert not play.switch.isVisible()
            stage.motion.setCurrentTime(840)
            assert not stage.grab().isNull()
            QTest.keyClick(play, Qt.Key_Return)
            QTest.keyClick(play.focusWidget(), Qt.Key_Space)
            assert play.isVisible() and stage.motion.currentTime() == 840 and stage.step == i
            stage.motion.setCurrentTime(stage.motion.duration() - 1)
            assert not play.to_chat.isVisible()
            stage.motion.setCurrentTime(stage.motion.duration())
            qt.processEvents()
            assert stage.geometry() == frame and play.rect().contains(play.next_button.geometry())
            assert play.line.height() >= play.line.heightForWidth(play.line.width())
        assert play.to_chat.isVisible() and name in play.to_chat.story
        assert event in play.line.text() and event in play.to_chat.story
        assert "纸帽" not in play.to_chat.story
        stage.drift.setCurrentTime(0)
        bay = stage.grab(QRect(0, 120, 210, 94)).toImage()
        assert not bay.isNull() and bay not in endings
        endings.append(bay)
        QTest.keyClick(play.next_button, Qt.Key_Space)
        assert name in play.act.text() and stage.step == 0 and not play.to_chat.isVisible()
        play.switch.click()
    assert "小鱼座" in play.act.text()


def test_only_the_lit_star_responds_at_scale_and_hiding_preserves_the_jump(play, qt):
    stage = play.stage
    stage.setFixedSize(960, 450)
    qt.processEvents()
    first, second = QPoint(461, 283), QPoint(616, 258)
    for pos in (QPoint(24, 261), second):
        QTest.mouseClick(stage, Qt.LeftButton, pos=pos)
    QTest.mouseClick(stage, Qt.RightButton, pos=first)
    assert not stage.busy
    QTest.mouseClick(stage, Qt.LeftButton, pos=first)
    stage.motion.setCurrentTime(920)
    assert stage.busy
    QTest.mouseClick(stage, Qt.LeftButton, pos=second)
    play.hide()
    assert stage.motion.state() == QAbstractAnimation.Paused
    assert stage.drift.state() == QTimeLine.NotRunning
    play.show()
    assert stage.motion.state() == QAbstractAnimation.Running and stage.motion.currentTime() == 920
    stage.motion.setCurrentTime(stage.motion.duration())
    assert "薄荷星" in play.next_button.text()
    QTest.mouseClick(stage, Qt.LeftButton, pos=first)
    assert not stage.busy
    QTest.mouseClick(stage, Qt.LeftButton, pos=second)
    assert stage.busy
    QTest.keyClick(play, Qt.Key_Escape)
    assert not play.isVisible() and stage.drift.state() == QTimeLine.NotRunning
    assert stage.motion.state() != QAbstractAnimation.Running


def test_album_sails_only_on_request_with_saved_hat_and_order(fish, monkeypatch):
    first = StarCard((0, 2, 4), date(2026, 12, 9), False)
    other = StarCard((3, 0, 2), date(2026, 12, 8), True)
    assert fish.tides.album.save((first, other))
    raw = fish.settings.value(STARBOOK)
    draft = fish.chat.draft
    draft.setPlainText("那晚的星星")
    draft.selectAll()
    opened = []

    def browse(book):
        book.setAttribute(Qt.WA_DontShowOnScreen)
        book.show()
        book.following.click()
        if leave:
            QTest.keyClick(book, Qt.Key_Escape)
        else:
            QTest.keyClick(book.sail, Qt.Key_Space)
        assert not book.isVisible()

    def sail(dialog):
        dialog.setAttribute(Qt.WA_DontShowOnScreen)
        dialog.show()
        stage = dialog.stage
        opened.append(stage.route)
        assert stage.hat and not dialog.switch.isVisible()
        for name in ("丁香星", "珊瑚星", "薄荷星"):
            assert name in dialog.next_button.text()
            dialog.next_button.click()
            stage.motion.setCurrentTime(stage.motion.duration())
        assert not dialog.switch.isVisible()
        fish.busy = True
        dialog.to_chat.click()
        assert dialog.isVisible() and draft.toPlainText() == "那晚的星星"
        fish.busy = False
        dialog.to_chat.click()
        assert not dialog.isVisible()

    monkeypatch.setattr(StarBook, "exec", browse)
    monkeypatch.setattr(Voyage, "exec", sail)
    for leave in (True, False):
        fish.tides.starbook()
    assert opened == [other.route]
    assert draft.toPlainText().startswith("那晚的星星\n")
    assert all(s in draft.toPlainText() for s in ("纸帽", "丁香星、珊瑚星、薄荷星", "贝壳座", "小月亮"))
    draft.undo()
    assert draft.toPlainText() == "那晚的星星" and fish.settings.value(STARBOOK) == raw
    assert not fish.conversation.session.messages and not fish.conversation.memory.load()

from itertools import permutations

import pytest
from PySide6.QtCore import QAbstractAnimation, QEvent, QPoint, QRect, Qt, QTimeLine
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog

from bluefish.theater import Theater


@pytest.fixture
def show(qt, monkeypatch, tmp_path):
    # The show must be playable even without the optional pose cache.
    monkeypatch.setattr("bluefish.theater.FISH", tmp_path)
    dialogs = []

    def open_show(received=(), knows_knock=False, drawing="", **options):
        dialog = Theater(frozenset(received), knows_knock, drawing, **options)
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
    assert not dialog.to_chat.isVisible()
    QTest.keyClick(dialog, Qt.Key_Return)
    assert "星星" in dialog.line.text() and not dialog.knock.isVisible()
    QTest.keyClick(dialog.next_button, Qt.Key_Space)
    assert "泡泡" in dialog.line.text() and "画完" in dialog.line.text()
    QTest.keyClick(dialog, Qt.Key_Return)
    assert not dialog.to_chat.isVisible()
    motion.setCurrentTime(motion.duration())
    assert dialog.next_button.text() == "再演一次"
    assert dialog.to_chat.isVisible()
    assert dialog.stage.grab().toImage() != start
    QTest.keyClick(dialog, Qt.Key_Return)
    motion.setCurrentTime(motion.duration())
    assert not dialog.to_chat.isVisible()
    assert dialog.stage.grab().toImage() == start
    QTest.keyClick(dialog, Qt.Key_Return)
    QTest.keyClick(dialog, Qt.Key_Escape)
    assert not dialog.isVisible() and motion.state() == QAbstractAnimation.Stopped


@pytest.mark.parametrize("received,drawing,props", [
    ((), "", ("星星", "泡泡", "刚画好")),
    (("moon",), "partial", ("拖鞋", "泡泡", "尾巴")),
    (("sea",), "complete", ("星星", "纸帽", "眼睛")),
    (("moon", "sea"), "partial", ("拖鞋", "纸帽", "尾巴")),
])
def test_curtain_call_can_take_this_performance_to_chat(show, received, drawing, props):
    dialog = show(received, True, drawing)
    for _ in range(3):
        dialog.next_button.click()
    dialog.stage.motion.setCurrentTime(dialog.stage.motion.duration())
    assert dialog.to_chat.isVisible() and dialog.to_chat.text() == "带到聊天"
    dialog.to_chat.setFocus()
    QTest.keyClick(dialog.to_chat, Qt.Key_Space)
    assert not dialog.isVisible() and dialog.result() == QDialog.Accepted
    assert all(prop in dialog.recap for prop in props)
    assert "\n" not in dialog.recap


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


def test_hover_tracks_only_the_active_prop_on_a_letterboxed_stage(show, qt):
    dialog = show(second=True)
    stage = dialog.stage
    stage.setFixedSize(960, 450)

    def move(point):
        event = QMouseEvent(QEvent.MouseMove, point, stage.mapToGlobal(point),
                            Qt.NoButton, Qt.NoButton, Qt.NoModifier)
        qt.sendEvent(stage, event)
        return stage.cursor().shape()

    assert move(QPoint(40, 149)) == Qt.ArrowCursor
    assert move(QPoint(305, 149)) == Qt.PointingHandCursor
    QTest.mouseClick(stage, Qt.LeftButton, pos=QPoint(305, 149))
    assert move(QPoint(680, 375)) == Qt.ArrowCursor
    assert move(QPoint(646, 240)) == Qt.PointingHandCursor


def test_small_stage_stays_put_when_extra_actions_appear(show, qt):
    dialog = show(knows_knock=True, lamp="partial", second=True)
    dialog.resize(dialog.minimumSizeHint())
    qt.processEvents()
    original = dialog.stage.geometry()
    for _ in range(3):
        dialog.next_button.click()
        dialog.stage.motion.setCurrentTime(dialog.stage.motion.duration())
        qt.processEvents()
        assert dialog.stage.geometry() == original
        assert dialog.line.height() >= dialog.line.heightForWidth(dialog.line.width())
        assert dialog.rect().contains(dialog.next_button.geometry())


def test_keyboard_can_visit_the_fog_without_keepsakes_replay_and_return(show):
    dialog = show()
    motion = dialog.stage.motion
    QTest.keyClick(dialog.next_button, Qt.Key_Tab)
    assert dialog.focusWidget() == dialog.switch
    QTest.keyClick(dialog.switch, Qt.Key_Space)
    assert "雾里那一盏" in dialog.windowTitle() and "纸星" in dialog.next_button.text()
    motion.setCurrentTime(motion.duration())
    unlit = dialog.stage.grab().toImage()
    QTest.keyClick(dialog, Qt.Key_Return)
    assert not dialog.knock.isVisible() and "敲" not in dialog.line.text()
    QTest.keyClick(dialog.next_button, Qt.Key_Space)
    assert "纸星" in dialog.line.text()
    QTest.keyClick(dialog, Qt.Key_Return)
    motion.setCurrentTime(motion.duration() // 2)
    assert not dialog.to_chat.isVisible() and "到家" not in dialog.line.text()
    motion.setCurrentTime(motion.duration())
    assert "到家" in dialog.line.text() and dialog.to_chat.isVisible()
    assert "纸星灯" in dialog.to_chat.story and "暗号" not in dialog.to_chat.story
    QTest.keyClick(dialog, Qt.Key_Return)
    motion.setCurrentTime(motion.duration())
    assert not dialog.to_chat.isVisible() and dialog.stage.grab().toImage() == unlit
    dialog.switch.click()
    assert "月亮" in dialog.next_button.text() and not dialog.to_chat.isVisible()
    dialog.switch.click()
    QTest.keyClick(dialog, Qt.Key_Escape)
    assert not dialog.isVisible() and motion.state() == QAbstractAnimation.Stopped


def test_each_finale_changes_the_bay_beyond_the_lamp_and_guide(show):
    bays = []
    for lamp, detail in (("star", "天上"), ("hat", "灯火"), ("partial", "月光"), ("complete", "整群小鱼")):
        dialog = show(lamp=lamp, second=True)
        stage = dialog.stage
        stage.setFixedSize(640, 360)
        for _ in range(3):
            dialog.next_button.click()
        stage.motion.setCurrentTime(stage.motion.duration())
        assert detail in dialog.line.text() and detail in dialog.to_chat.story
        image = stage.grab().toImage()
        bay = image.copy(image.width() // 2, 0, image.width() // 2, image.height())
        assert not bay.isNull() and bay not in bays
        bays.append(bay)


@pytest.mark.parametrize("second", [False, True])
def test_whale_keeps_swimming_without_replaying_cues(show, second):
    dialog = show(("sea",), True, second=second)
    stage = dialog.stage
    stage.setFixedSize(640, 360)
    dialog.next_button.click()
    dialog.knock.click()
    dialog.knock.click()
    for step in (2, 3):
        assert stage.drift.state() == QTimeLine.NotRunning
        stage.motion.setCurrentTime(stage.motion.duration())
        assert stage.drift.state() == QTimeLine.Running
        area = QRect(184, 152, 248, 144) if second and step == 3 else QRect(370, 93, 188, 110)
        still = stage.grab(area).toImage()
        line, story = dialog.line.text(), dialog.recap
        stage.drift.setCurrentTime(700)
        assert stage.grab(area).toImage() != still
        assert stage.step == step and stage.motion.currentValue() == 1
        assert dialog.line.text() == line and dialog.recap == story
        assert dialog.to_chat.isVisible() == (step == 3)
        if step == 2:
            waiting = stage.grab(area).toImage()
            dialog.next_button.click()
            assert stage.grab(area).toImage() == waiting
    dialog.next_button.click()
    assert stage.drift.state() == QTimeLine.NotRunning and not stage.used_knock
    for leave in (dialog.switch.click, dialog.close):
        dialog.next_button.click()
        dialog.next_button.click()
        stage.motion.setCurrentTime(stage.motion.duration())
        assert stage.drift.state() == QTimeLine.Running
        leave()
        assert stage.drift.state() == QTimeLine.NotRunning


@pytest.mark.parametrize("lamp,guide", [
    ("star", "纸星"), ("hat", "纸帽翻成的小船"),
    ("partial", "还没画完尾巴的小鱼"), ("complete", "珊瑚尾小鱼"),
])
def test_fog_paths_follow_scaled_picture_and_only_recount_the_actual_reply(show, lamp, guide):
    dialog = show(("sea",), True, "complete", lamp=lamp, second=True)
    stage = dialog.stage
    stage.setFixedSize(960, 450)
    endings = []
    for taps in (2, 1, 0):
        QTest.mouseClick(stage, Qt.LeftButton, pos=QPoint(305, 149))
        assert dialog.knock.isVisible()
        if taps:
            QTest.mouseClick(stage, Qt.LeftButton, pos=QPoint(680, 375))
            assert "再敲" in dialog.line.text()
        if taps == 2:
            QTest.mouseDClick(stage, Qt.LeftButton, pos=QPoint(680, 375))
        else:
            QTest.mouseClick(stage, Qt.LeftButton, pos=QPoint(646, 240))
        assert guide in dialog.line.text()
        QTest.mouseClick(stage, Qt.LeftButton, pos=QPoint(415, 367))
        assert not dialog.to_chat.isVisible()
        stage.motion.setCurrentTime(stage.motion.duration())
        assert dialog.to_chat.isVisible()
        story = dialog.to_chat.story
        assert guide in story and ("暗号" in story) == (taps == 2)
        assert ("水盆" in story) == (taps != 2)
        endings.append(stage.grab().toImage())
        dialog.next_button.click()
    assert endings[0] != endings[1] == endings[2]


def test_fishing_by_keyboard_waits_for_the_whale_and_returns_to_the_right_act(show, qt):
    dialog = show(second=True)
    QTest.keyClick(dialog.next_button, Qt.Key_Tab)
    assert dialog.focusWidget() == dialog.switch
    QTest.keyClick(dialog.switch, Qt.Key_Tab)
    assert dialog.focusWidget() == dialog.bonus
    QTest.keyClick(dialog.bonus, Qt.Key_Space)
    pool = dialog.pool
    assert dialog.focusWidget() == pool and "捞星星" in dialog.windowTitle()
    assert dialog.stage.motion.state() == QAbstractAnimation.Stopped
    dialog.resize(dialog.minimumSizeHint())
    qt.processEvents()
    original = pool.geometry()
    for key, name in ((Qt.Key_Left, "珊瑚星"), (Qt.Key_Left, "浪花星"), (Qt.Key_Right, "薄荷星")):
        QTest.keyClick(pool, key)
        assert name in dialog.next_button.text()
        QTest.keyClick(pool, Qt.Key_Return)
        assert not dialog.next_button.isEnabled()
        pool.motion.setCurrentTime(650)
        flying = pool.grab().toImage()
        QTest.keyClick(pool, Qt.Key_Space)
        QTest.keyClick(pool, Qt.Key_Left)
        assert pool.motion.currentTime() == 650 and name in dialog.line.text()
        pool.motion.setCurrentTime(pool.motion.duration() - 1)
        assert not dialog.to_chat.isVisible()
        pool.motion.setCurrentTime(pool.motion.duration())
        qt.processEvents()
        assert pool.geometry() == original and pool.grab().toImage() != flying
        assert dialog.line.height() >= dialog.line.heightForWidth(dialog.line.width())
    assert dialog.to_chat.isVisible() and "风帆座" in dialog.to_chat.story
    assert "珊瑚星、浪花星、薄荷星" in dialog.to_chat.story
    QTest.keyClick(pool, Qt.Key_Space)
    assert not dialog.to_chat.isVisible() and "0 / 3" in dialog.act.text()
    QTest.keyClick(pool, Qt.Key_Tab)
    assert dialog.focusWidget() == dialog.bonus
    QTest.keyClick(dialog.bonus, Qt.Key_Space)
    assert not pool.isVisible() and pool.drift.state() == QTimeLine.NotRunning
    assert "雾里" in dialog.windowTitle() and dialog.stage.step == 0
    QTest.keyClick(dialog, Qt.Key_Return)
    assert dialog.stage.step == 1


def test_fishing_scaled_hits_skip_old_stars_and_pause_when_hidden(show):
    dialog = show(("sea",), stars=True)
    pool = dialog.pool
    pool.setFixedSize(960, 450)
    first, second = QPoint(190, 224), QPoint(770, 224)
    QTest.mouseClick(pool, Qt.LeftButton, pos=QPoint(53, 224))
    QTest.mouseClick(pool, Qt.RightButton, pos=first)
    assert not pool.busy
    QTest.mouseClick(pool, Qt.LeftButton, pos=first)
    pool.motion.setCurrentTime(230)
    QTest.mouseClick(pool, Qt.LeftButton, pos=second)
    assert "珊瑚星" in dialog.line.text() and pool.motion.currentTime() == 230
    dialog.hide()
    assert pool.motion.state() == QAbstractAnimation.Paused and pool.drift.state() == QTimeLine.NotRunning
    dialog.show()
    assert pool.motion.state() == QAbstractAnimation.Running
    pool.motion.setCurrentTime(pool.motion.duration())
    QTest.mouseClick(pool, Qt.LeftButton, pos=first)
    assert not pool.busy and "1 / 3" in dialog.act.text()
    QTest.mouseClick(pool, Qt.LeftButton, pos=second)
    assert "浪花星" in dialog.line.text()
    dialog.bonus.click()
    assert "月亮" in dialog.windowTitle() and not dialog.to_chat.isVisible()
    dialog.bonus.click()
    assert not pool.busy and "0 / 3" in dialog.act.text()
    QTest.keyClick(pool, Qt.Key_Escape)
    assert not dialog.isVisible() and pool.drift.state() == QTimeLine.NotRunning


def test_every_star_order_has_its_own_draft_and_three_distinct_endings(show):
    dialog = show(stars=True)
    pool = dialog.pool
    pool.setFixedSize(640, 360)
    stars = (("珊瑚星", 88, 179), ("蜜糖星", 198, 82), ("薄荷星", 318, 153),
             ("丁香星", 443, 81), ("浪花星", 552, 179))
    stories = set()
    endings = {}
    for route in permutations(stars, 3):
        for name, x, y in route:
            QTest.mouseClick(pool, Qt.LeftButton, pos=QPoint(x, y))
            assert pool.busy and name in dialog.line.text()
            pool.motion.setCurrentTime(pool.motion.duration())
        story = dialog.to_chat.story
        assert dialog.to_chat.isVisible() and "、".join(s[0] for s in route) in story
        stories.add(story)
        ending = next(label for label in ("小鱼座", "贝壳座", "风帆座") if label in dialog.line.text())
        assert ending in story
        if ending not in endings:
            endings[ending] = pool.grab(QRect(160, 34, 320, 166)).toImage()
        dialog.next_button.click()
        assert not dialog.to_chat.isVisible()
    assert len(stories) == 60 and len(endings) == 3
    fish, shell, sail = endings["小鱼座"], endings["贝壳座"], endings["风帆座"]
    assert fish != shell and fish != sail and shell != sail

from datetime import date, datetime, timedelta
from threading import Event

import pytest
from PySide6.QtCore import QEvent, QPoint, QSettings, Qt, QTimeLine, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QToolButton,
)

from bluefish.actions import (
    ALL_ACTIONS,
    CAUGHT,
    DRAG,
    FESTIVALS,
    HOP,
    IDLE,
    LAND,
    LOOK,
    MOVES,
    ORIGINALS,
    PLANE,
    POUT,
    SHOWS,
    SHY,
    SLEEP,
    SNACK,
    SPIN,
    STAGE_SHOWS,
    STAR,
    THINK,
    TICKLE,
    WAVE,
)
from bluefish.dialogue import MEMORY_MARK, MemoryMode
from bluefish.diving import Drawing
from bluefish.emotion import Emotion
from bluefish.knock import KNOWN, TAP, KnockCard
from bluefish.postcards import Postcard
from bluefish.postoffice import PostOffice
from bluefish.sprite import CLIP_LIMIT, SCALES
from bluefish.theater import Theater
from bluefish.tides import EXTRAS, MAIL
from bluefish.windows import Chat, Memories, Message, Preferences, theme


def until(condition, timeout=6000):
    from time import monotonic

    end = monotonic() + timeout / 1000
    while not condition() and monotonic() < end:
        QTest.qWait(15)
    assert condition()


def test_real_frames_double_click_open_chat_and_no_secret_in_ini(fish, tmp_path):
    until(lambda: not fish.sprite.image.isNull())
    assert fish.sprite.image.width() == 640
    QTest.mouseDClick(fish.sprite, Qt.LeftButton)
    assert fish.chat.isVisible()
    dialog = Preferences(fish.settings, False)
    dialog.setAttribute(Qt.WA_DontShowOnScreen)
    dialog.show()
    assert dialog.key.echoMode() == dialog.key.EchoMode.Password
    dialog.reject()
    dialog.deleteLater()
    fish.settings.sync()
    assert not any("key" in name.lower() for name in fish.settings.allKeys())


def test_small_conversation_is_visible(fish):
    fish.open_chat()
    fish.chat.message("user", "你好")
    message = fish.chat.message("assistant", "我是深深，今天过得怎么样？")
    QTest.qWait(100)
    viewport = fish.chat.scroll.viewport()
    assert viewport.rect().contains(message.mapTo(viewport, message.rect().center()))
    assert fish.chat.scroll.verticalScrollBar().maximum() == 0


def test_message_tools_follow_keyboard_focus_without_reflow(qt):
    chat = Chat()
    chat.setAttribute(Qt.WA_DontShowOnScreen)
    chat.resize(340, 410)
    chat.caption.setText("相处 1234 天  ·  默契  ·  开心")
    label = chat.message("assistant", "辛苦啦！先把今天的烦恼放一边，陪我听一会儿海浪吧。")
    spoken, pinned = [], []
    chat.read.connect(spoken.append)
    chat.pin.connect(pinned.append)
    chat.show()
    try:
        chat.activateWindow()
        chat.draft.setFocus()
        QTest.qWait(40)
        tools = label.parentWidget().findChildren(QToolButton)
        assert len(tools) == 2 and all(b.isHidden() for b in tools)
        assert chat.caption.heightForWidth(chat.caption.width()) <= chat.caption.height()
        before = label.geometry()
        label.setFocus(Qt.TabFocusReason)
        until(lambda: all(b.isVisible() for b in tools))
        assert label.geometry() == before
        for _ in tools:
            QTest.keyClick(qt.focusWidget(), Qt.Key_Tab)
            assert qt.focusWidget() in tools
            QTest.keyClick(qt.focusWidget(), Qt.Key_Space)
        assert spoken == pinned == [label.toPlainText()]
        chat.draft.setFocus()
        until(lambda: all(b.isHidden() for b in tools))
    finally:
        chat.close()
        chat.deleteLater()


@pytest.mark.parametrize("dark", [False, True])
def test_small_preferences_and_memory_selection(fish, qt, dark):
    qt.setStyleSheet(theme(dark))
    prefs = Preferences(fish.settings, False)
    manager = Memories(fish.conversation, fish.chat)
    try:
        for dialog in (prefs, manager):
            dialog.setAttribute(Qt.WA_DontShowOnScreen)
            dialog.resize(dialog.minimumSize())
            dialog.show()
        QTest.qWait(40)
        assert manager.empty.isVisible() and not manager.remove.isEnabled()
        assert prefs.findChild(QScrollArea).verticalScrollBar().maximum() > 0
        assert prefs.rect().contains(prefs.save.mapTo(prefs, prefs.save.rect().bottomRight()))
        switch = prefs.options["careEnabled"]
        QTest.mouseClick(switch, Qt.LeftButton, pos=QPoint(switch.width() - 16, switch.height() // 2))
        assert not switch.isChecked() and not prefs.options["careVoice"].isEnabled()
        prefs.volume.setValue(38)
        assert prefs.findChild(QLabel, "value").text() == "38%"
        first = "我喜欢听小提琴"
        assert fish.conversation.remember(first)
        assert fish.conversation.remember("我喜欢在周末去海边的咖啡馆，坐在靠窗的位置读一下午的书。")
        manager.reload()
        QTest.qWait(40)
        assert manager.list.isVisible() and not manager.empty.isVisible()
        item = manager.list.item(1)
        manager.list.scrollToItem(item)
        QTest.mouseClick(manager.list.viewport(), Qt.LeftButton, pos=manager.list.visualItemRect(item).center())
        assert manager.list.currentItem().text() == first
        assert manager.details.isVisible() and "手动" in manager.details.text()
        assert manager.edit.isEnabled() and manager.remove.isEnabled()
    finally:
        prefs.close()
        manager.close()
        # Release both dialogs before restoring the application theme on Windows.
        prefs.deleteLater()
        manager.deleteLater()
        qt.sendPostedEvents(None, QEvent.DeferredDelete)
        qt.setStyleSheet(theme(False))


def test_offline_settings_survive_without_opening_chat(fish, monkeypatch):
    def save(dialog):
        dialog.options["roam"].setChecked(False)
        dialog.volume.setValue(23)
        dialog.save.click()
        return dialog.result()

    monkeypatch.setattr(Preferences, "exec", save)
    fish.preferences()
    assert not fish.settings.value("roam", True, bool)
    assert fish.settings.value("volume", 70, int) == 23
    assert not fish.key and not fish.chat.isVisible()


def test_mood_window_starts_after_reading(fish, monkeypatch):
    now = 100
    monkeypatch.setattr("bluefish.actions.monotonic", lambda: now)
    sprite = fish.sprite
    sprite.react("好耶" + "呀" * 58, Emotion.HAPPY)
    now += 13
    sprite.bubble.hide()
    now += 10
    sprite.head_pat = True
    sprite.pat()
    assert sprite.action == STAR


def test_quiet_stops_a_walk_and_stays_still(fish, monkeypatch):
    sprite = fish.sprite
    sprite.play(MOVES[0], 1)
    fish.set_quiet(True)
    assert not sprite.direction
    monkeypatch.setattr("bluefish.sprite.random.random", lambda: 0)
    for _ in range(6):
        sprite.next_action()
        assert not sprite.direction
    fish.set_quiet(False)
    assert fish.settings.value("roam", True, bool)


def test_stop_discards_late_transcription(fish, monkeypatch):
    started, release, returned = Event(), Event(), Event()

    def decode(*args):
        started.set()
        release.wait(3)
        returned.set()
        return "已经取消"

    monkeypatch.setattr(fish.recognizer, "decode", decode)
    fish.chat.draft.setPlainText("原文")
    fish.transcribe()
    until(started.is_set)
    fish.chat.stop.click()
    release.set()
    until(returned.is_set)
    QTest.qWait(30)
    assert fish.chat.draft.toPlainText() == "原文"
    assert fish.chat.send.isEnabled() and fish.chat.mic.isEnabled()
    assert not fish.transcribing


def test_hover_needs_a_fresh_visit(fish, monkeypatch):
    now = 100
    sprite = fish.sprite
    monkeypatch.setattr("bluefish.sprite.monotonic", lambda: now)
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    point = sprite.geometry().center()
    sprite.sense_cursor(point)
    assert sprite.action == IDLE
    now += 1
    sprite.sense_cursor(point)
    assert sprite.action == LOOK
    sprite.next_action()
    for _ in range(3):
        now += 2
        sprite.sense_cursor(point)
        assert sprite.action == IDLE
    sprite.sense_cursor(point - QPoint(300, 0))
    sprite.sense_cursor(point)
    now += 1
    sprite.sense_cursor(point)
    assert sprite.action == LOOK


def post_menu(fish, menu):
    fish.tides.add_menu(menu)
    return menu.actions()[0].menu()


@pytest.mark.parametrize("choice", ["带到聊天", "合上小剧场", "Esc"])
def test_theater_menu_only_drafts_on_explicit_choice(fish, monkeypatch, choice):
    def finish(play):
        play.setAttribute(Qt.WA_DontShowOnScreen)
        play.show()
        for _ in range(3):
            play.next_button.click()
        play.stage.motion.setCurrentTime(play.stage.motion.duration())
        if choice == "Esc":
            QTest.keyClick(play, Qt.Key_Escape)
        else:
            button = next(b for b in play.findChildren(QPushButton) if b.text() == choice)
            QTest.mouseClick(button, Qt.LeftButton)
        return play.result()

    monkeypatch.setattr(Theater, "exec", finish)
    monkeypatch.setattr(Preferences, "exec", lambda *_: pytest.fail("打开草稿不需要配置 Key"))
    assert fish.tides._save(PostOffice(received=frozenset({"moon"})))
    fish.settings.setValue(fish.sprite.dive.DRAWING, "partial")
    menu = QMenu()
    fish.tides.add_menu(menu)
    next(action for action in menu.actions() if action.text() == "看看海底").trigger()
    draft = fish.chat.draft
    assert not fish.conversation.session.messages and not fish.conversation.memory.load()
    assert not fish.growth.state(datetime.now()).days and not fish.busy
    if choice != "带到聊天":
        assert not fish.chat.isVisible() and not draft.toPlainText()
        return
    assert fish.chat.isVisible()
    text = draft.toPlainText()
    assert "拖鞋" in text and "泡泡" in text and "尾巴" in text
    assert "纸帽" not in text and "星星" not in text
    requests = []
    fish.key = "local fixture"
    monkeypatch.setattr(fish, "request", requests.append)
    draft.insertPlainText("后来呢？")
    assert not requests
    fish.chat.send.click()
    assert requests == [text + "后来呢？"]


def test_story_preserves_selected_draft_and_can_be_undone(fish):
    draft = fish.chat.draft
    draft.setPlainText("还没写完的原文")
    draft.selectAll()
    fish.draft_story("星星回去了。")
    assert draft.toPlainText() == "还没写完的原文\n星星回去了。"
    draft.undo()
    assert draft.toPlainText() == "还没写完的原文"
    draft.setPlainText("记住话题：明天面试")
    fish.draft_story("星星回去了。")
    assert draft.toPlainText() == "记住话题：明天面试"
    assert "记忆指令" in fish.chat.status.text()


@pytest.mark.parametrize("route,turns,detail", [
    ("moon", 0, "纸拖鞋"), ("sea", 0, "纸帽"), ("sea", 1, "泡脚"), ("moon", 2, "纸拖鞋"),
])
def test_share_only_current_postcard_face(fish, route, turns, detail):
    assert fish.tides._save(PostOffice(received=frozenset({"sea", "moon"})))
    fish.tides._open(route, False)
    card = fish.sprite.findChild(Postcard)
    for _ in range(turns):
        card.flip.click()
    assert not fish.chat.isVisible()
    QTest.keyClick(card.to_chat, Qt.Key_Space)
    text = fish.chat.draft.toPlainText()
    assert fish.chat.isVisible() and detail in text and text.count("。") == 1
    assert not fish.conversation.session.messages and not fish.conversation.memory.load()
    assert not fish.recent_shows


def test_share_waits_for_busy_chat_without_dismissing_the_picture(fish, monkeypatch):
    assert fish.tides._save(PostOffice(received=frozenset({"moon"})))
    fish.tides._open("moon", False)
    card = fish.sprite.findChild(Postcard)
    monkeypatch.setattr("bluefish.story_chat.QToolTip.showText", lambda *_: None)
    fish.chat.draft.setPlainText("原文")
    for owner, field in ((fish, "busy"), (fish, "transcribing"), (fish.mic, "source")):
        with monkeypatch.context() as state:
            state.setattr(owner, field, True)
            card.to_chat.click()
            assert card.isVisible() and getattr(owner, field)
            assert fish.chat.draft.toPlainText() == "原文"
    card.to_chat.click()
    assert not card.isVisible() and fish.chat.draft.toPlainText().startswith("原文\n我拆开")


def test_knock_story_requires_the_second_tap(fish, monkeypatch):
    def tap(panel):
        panel.setAttribute(Qt.WA_DontShowOnScreen)
        panel.show()
        assert not panel.to_chat.isVisible()
        panel.water.click()
        assert not panel.to_chat.isVisible()
        panel.water.click()
        assert panel.to_chat.isVisible()
        panel.to_chat.click()

    monkeypatch.setattr(KnockCard, "exec", tap)
    fish.tides.knock(card=True)
    text = fish.chat.draft.toPlainText()
    assert "小鲸鱼" in text and "两下" in text and "纸帽" not in text


@pytest.mark.parametrize("minutes,detail", [(15, "还没补上尾巴"), (None, "珊瑚色")])
def test_sharing_a_new_drawing_never_replaces_the_saved_one(fish, monkeypatch, minutes, detail):
    dive = fish.sprite.dive
    original = "complete" if minutes else "partial"
    fish.settings.setValue(dive.DRAWING, original)

    def share(dialog):
        dialog.to_chat.click()
        return dialog.result()

    monkeypatch.setattr(Drawing, "exec", share)
    dive.start(minutes)
    dive._surface(fish.sprite)
    assert detail in fish.chat.draft.toPlainText()
    assert dive.saved == original and not fish.conversation.session.messages


def test_send_from_menu_and_discover_once_after_midnight(fish, monkeypatch):
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    sprite = fish.sprite
    menu = QMenu()
    post = post_menu(fish, menu)
    post.actions()[0].trigger()
    assert fish.tides.mail.pending == "moon" and not fish.recent_shows
    assert PostOffice.loads(fish.settings.value(MAIL)) == fish.tides.mail
    until(lambda: sprite.bubble.isVisible())
    assert sprite.action == PLANE
    fish.suspend(True, "session_lock")
    fish.suspend(False, "session_unlock")
    assert not sprite.mailing and not sprite.bubble.isVisible() and sprite.action == IDLE
    assert fish.tides.mail.pending == "moon"
    tomorrow = date.today() + timedelta(days=1)
    monkeypatch.setattr("bluefish.tides.date", type("Clock", (), {"today": lambda: tomorrow}))
    point = sprite.geometry().center()
    sprite.sense_cursor(point)
    sprite.hover_since -= 2
    sprite.sense_cursor(point)
    assert sprite.action == LOOK and sprite.envelope
    assert PostOffice.loads(fish.settings.value(MAIL)).hinted
    sprite.play(IDLE)
    sprite.sense_cursor(point - QPoint(800, 0))
    sprite.sense_cursor(point)
    sprite.hover_since -= 2
    sprite.sense_cursor(point)
    assert not sprite.envelope and sprite.action == LOOK
    assert not fish.conversation.session.messages and not fish.growth.state(datetime.now()).days


def test_clearing_mail_requires_confirmation_and_keeps_other_stories(fish, monkeypatch):
    fish.settings.setValue(KNOWN, True)
    fish.settings.setValue(fish.sprite.dive.DRAWING, "partial")
    fish.settings.setValue(EXTRAS, False)
    letter = PostOffice(received=frozenset({"moon"})).send("sea", date.today())
    assert fish.tides._save(letter)
    replies = iter([QMessageBox.No, QMessageBox.Yes])
    monkeypatch.setattr(QMessageBox, "question", lambda *args: next(replies))
    fish.tides.clear()
    assert PostOffice.loads(fish.settings.value(MAIL)) == letter
    fish.tides.clear()
    assert not fish.settings.contains(MAIL) and fish.tides.mail == PostOffice()
    assert fish.settings.value(KNOWN, False, bool) and fish.sprite.dive.saved == "partial"
    assert not fish.settings.value(EXTRAS, True, bool)


def test_failed_post_can_be_retried_after_storage_is_repaired(fish, tmp_path, monkeypatch):
    blocked = tmp_path / "unavailable"
    blocked.touch()  # A file where QSettings needs to create its directory.
    path = blocked / "settings.ini"
    fish.tides.settings = QSettings(str(path), QSettings.IniFormat)
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[-1]))
    fish.tides.send("moon")
    assert warnings and not fish.tides.mail.pending and not fish.tides.settings.contains(MAIL)
    blocked.rename(tmp_path / "previous-file")
    fish.tides.send("sea")
    assert fish.tides.mail.pending == "sea"
    assert path.is_file()
    assert PostOffice.loads(QSettings(str(path), QSettings.IniFormat).value(MAIL)) == fish.tides.mail


def test_read_postcard_then_revisit_without_touching_normal_shows(fish, monkeypatch):
    from bluefish.actions import MOON

    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    pending = PostOffice().send("moon", date.today() - timedelta(days=2))
    fish.tides._save(pending)
    menu = QMenu()
    opened = []

    class Letter(Postcard):
        def __init__(self, *args):
            super().__init__(*args)
            self.setAttribute(Qt.WA_DontShowOnScreen)
            opened.append(self.route)
            QTimer.singleShot(0, self, self.request_show)

    monkeypatch.setattr("bluefish.tides.Postcard", Letter)
    receive = post_menu(fish, menu).actions()[0]
    receive.trigger()
    receive.trigger()  # stale menu
    until(lambda: bool(fish.recent_shows))
    assert opened == ["moon"]
    assert fish.tides.received == {"moon"}
    sprite = fish.sprite
    assert sprite.action == MOON and sprite.keepsake == "moon"
    assert fish.recent_shows == [MOON]
    sprite.play(MOON)
    assert not sprite.keepsake
    fish.settings.setValue(EXTRAS, False)
    fish.play_show(MOON)
    assert not sprite.keepsake


def test_knock_needs_two_visits_and_yields_to_normal_input(fish, monkeypatch):
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    sprite = fish.sprite
    point = sprite.geometry().center()
    outside = point + QPoint(900, 0)
    monkeypatch.setattr("bluefish.knock.QCursor.pos", lambda: point)
    fish.tides.knock()
    assert sprite.action == TAP and fish.block_care()
    for i in (0, 1):
        sprite.next_action()
        sprite.knock.sense(point)
        assert sprite.knock.visits == i
        sprite.knock.sense(outside)
        sprite.knock.sense(point)
    assert fish.settings.value(KNOWN, False, bool) and sprite.bubble.isVisible()
    QTest.mouseClick(sprite, Qt.LeftButton)
    assert not sprite.knock.active and sprite.click.isActive()
    sprite.cancel_interaction()
    fish.tides.knock()
    sprite.next_action()
    sprite.sleep(True)
    assert not sprite.knock.active and not sprite.knock.timer.isActive()
    assert not fish.recent_shows and not fish.conversation.session.messages


def test_knock_by_keyboard_from_passthrough(fish, monkeypatch):
    fish.sprite.set_passthrough(True)

    def play(card):
        card.setAttribute(Qt.WA_DontShowOnScreen)
        card.show()
        for i in (1, 2):
            QTest.keyClick(card.water, Qt.Key_Space)
            assert card.water.visits == i
            assert (card.water.drift.state() == QTimeLine.Running) == (i == 2)
        visitor = card.water.grab().toImage()
        card.water.drift.setCurrentTime(680)
        assert card.water.grab().toImage() != visitor
        card.accept()
        assert card.water.drift.state() == QTimeLine.NotRunning

    monkeypatch.setattr(KnockCard, "exec", play)
    fish.tides.knock()
    assert fish.settings.value(KNOWN, False, bool)
    assert fish.sprite.passthrough and not fish.sprite.knock.active


def test_diving_pauses_only_its_own_clock_across_both_suspensions(fish, monkeypatch):
    now = 100
    monkeypatch.setattr("bluefish.diving.monotonic", lambda: now)
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    sprite = fish.sprite
    fish.play_show(PLANE)
    sprite.dive.start(15)
    assert sprite.action == PLANE and sprite.calm and fish.block_care()
    assert not sprite.focused and not fish.settings.value("focus", False, bool)
    fish.suspend(True, "session_lock")
    fish.suspend(True, "power_suspend")
    now += 1200
    fish.suspend(False, "power_resume")
    now += 1200
    fish.suspend(False, "session_unlock")
    assert not sprite.dive.ready
    fish.set_focus(True)
    fish.set_quiet(True)
    now += 905
    assert sprite.dive.ready and sprite.dive.finish() == "complete"
    assert sprite.focused and fish.quiet and not sprite.bubble.isVisible()


def test_silent_post_does_not_take_a_milestone_or_interrupt_a_show(fish, monkeypatch):
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    sprite = fish.sprite
    sprite.react("第七天", Emotion.HAPPY, milestone=7)
    fish.tides.send("sea")
    QTest.qWait(20)
    assert sprite.milestone == 7 and fish.tides.mail.pending == "sea"
    sprite.expire_bubble()
    assert sprite.action == PLANE and not sprite.mailing
    assert not fish.recent_shows and not fish.conversation.session.messages


def test_snack_protest_reassure_and_secret(fish):
    sprite = fish.sprite
    sprite.perform(SNACK)
    QTest.mouseClick(sprite, Qt.LeftButton)
    until(lambda: sprite.action == CAUGHT)
    for _ in range(3):
        drag_to_edge(sprite)
    until(lambda: sprite.action == POUT)
    sprite.head_pat = True
    sprite.pat()
    assert sprite.action == SHY
    sprite.cancel_interaction()
    for _ in range(4):
        sprite.pat()
    assert sprite.action == PLANE


def test_edge_story_returns_inward_and_can_be_interrupted(fish):
    sprite = fish.sprite
    sprite.move(sprite.screen().availableGeometry().topLeft())
    sprite.play(MOVES[0], -1)
    sprite.next_action()
    assert sprite.action == LOOK
    sprite.next_action()
    assert sprite.action == SLEEP and not sprite.sleeping
    sprite.next_action()
    assert sprite.direction == 1
    sprite.perform("小提琴演奏")
    sprite.react("好耶！", Emotion.HAPPY)
    sprite.next_action()
    assert sprite.action == IDLE and sprite.bubble.isVisible()


def test_return_waits_for_last_unlock(fish, monkeypatch):
    now = 100
    monkeypatch.setattr("bluefish.app.monotonic", lambda: now)
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    fish.suspend(True, "session_lock")
    fish.suspend(True, "power_suspend")
    now += 2000
    fish.suspend(False, "power_resume")
    assert fish.sprite.action == IDLE
    fish.suspend(False, "session_unlock")
    assert fish.sprite.action == HOP
    fish.suspend(True, "session_lock")
    now += 90
    fish.suspend(False, "session_unlock")
    assert fish.sprite.action == "超大伸懒腰"


def test_listening_thinking_nod_and_draft(fish, monkeypatch):
    monkeypatch.setattr(fish.mic, "begin", lambda: None)
    monkeypatch.setattr(fish.recognizer, "decode", lambda *_: "只写草稿")
    fish.listen()
    assert fish.sprite.action == LOOK
    fish.transcribe()
    assert fish.sprite.action == THINK
    until(lambda: not fish.transcribing)
    assert fish.chat.draft.toPlainText() == "只写草稿"
    assert fish.sprite.action == IDLE and fish.sprite.gesture
    until(lambda: not fish.sprite.gesture)
    assert not fish.conversation.session.messages


def test_scale_passthrough_and_focus_from_tray(fish, monkeypatch):
    sprite = fish.sprite
    area = sprite.screen().availableGeometry()
    sprite.move(area.topLeft())
    sprite.say("今天也一起努力吧。")
    handle = sprite.winId()
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)

    class Options(QMenu):
        def exec(self, point):
            options = {a.text(): a for a in self.actions()}
            sizes = options["桌宠大小"].menu()
            for percent, option in zip(SCALES, sizes.actions(), strict=True):
                option.trigger()
                assert sprite.width() == 360 * percent // 100
                assert area.contains(sprite.geometry()) and area.contains(sprite.bubble.geometry())
            options["鼠标穿透"].trigger()
            assert sprite.testAttribute(Qt.WA_TransparentForMouseEvents)
            assert sprite.windowHandle().flags() & Qt.WindowTransparentForInput
            assert sprite.winId() == handle
            options["鼠标穿透"].trigger()
            assert not sprite.testAttribute(Qt.WA_TransparentForMouseEvents)
            sprite.bubble.hide()
            sprite.play(MOVES[0], 1)
            options["专注模式"].trigger()
            assert fish.block_care() and not sprite.direction
            assert not fish.quiet and fish.settings.value("roam", True, bool)
            options["专注模式"].trigger()
            assert not fish.block_care()

    monkeypatch.setattr("bluefish.app.QMenu", Options)
    fish.show_menu(QPoint())


@pytest.mark.parametrize("selected", [PLANE, "年年有鱼"])
def test_favorites_and_recents_are_manual_only(fish, selected):
    for name in list(SHOWS["音乐与舞蹈"]) + [selected, selected]:
        fish.play_show(name)
    fish.sprite.play(LOOK)
    assert fish.recent_shows[0] == selected and len(set(fish.recent_shows)) == 6
    menu = QMenu()
    fish.shows_menu(menu)
    shows = menu.actions()[0].menu()
    next(a for a in shows.actions() if a.text().startswith("收藏「")).trigger()
    fish.settings.sync()
    assert fish.settings.value("favorites", [], list) == [selected]
    fish.play_show(STAR)
    menu = QMenu()
    fish.shows_menu(menu)
    favorites = next(a.menu() for a in menu.actions()[0].menu().actions() if a.text() == "我的收藏")
    favorites.actions()[0].trigger()
    assert fish.sprite.action == selected and fish.recent_shows[0] == selected
    fish.toggle_favorite(selected)
    assert not fish.settings.value("favorites", [], list)


def test_bounded_cache_reopens_clips_after_hide(fish):
    sprite = fish.sprite
    first = sprite.clips[IDLE]
    for action in (*SHOWS["音乐与舞蹈"], *ORIGINALS, *FESTIVALS):
        sprite.perform(action)
        QTest.qWait(25)
    assert len(sprite.clips) <= CLIP_LIMIT
    sprite.hide()
    sprite.show()
    sprite.perform(IDLE)
    until(lambda: sprite.clips[IDLE].currentFrameNumber() > 2)
    assert sprite.clips[IDLE] is not first
    assert not sprite.image.isNull()


def test_final_excerpt_preserves_full_answer_and_fade_is_interruptible(fish, monkeypatch):
    answer = "先喝杯水。再休息一会儿！" + "很长的补充" * 30
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter([answer]))
    fish.settings.setValue("voice", False)
    fish.request("聊聊天")
    until(lambda: not fish.busy)
    sprite = fish.sprite
    assert sprite.bubble.document.toPlainText() == "先喝杯水。再休息一会儿！…"
    assert fish.conversation.session.messages[-1].content == answer
    sprite.bubble_timer.timeout.emit()
    QTest.qWait(80)
    sprite.say("新的回复")
    QTest.qWait(200)
    assert sprite.bubble.isVisible()
    sprite.bubble_timer.timeout.emit()
    until(lambda: not sprite.bubble.isVisible())


@pytest.mark.parametrize("days,action", [(7, PLANE), (30, STAR)])
def test_milestone_follows_reply_only_once(fish, monkeypatch, days, action):
    calls = []

    def reply(*args, **kwargs):
        calls.append(True)
        yield "刚刚的回答"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    fish.settings.setValue("voice", False)
    fish.settings.setValue("growth/days", days - 1)
    fish.settings.setValue("growth/last", (datetime.now() - timedelta(days=3)).timestamp())
    fish.request("聊聊天")
    until(lambda: not fish.busy)
    sprite = fish.sprite
    assert sprite.bubble.document.toPlainText() == "刚刚的回答"
    sprite.bubble_timer.timeout.emit()
    until(lambda: sprite.action == action)
    assert str(days) in sprite.bubble.document.toPlainText()
    assert len(calls) == 1 and len(fish.conversation.session.messages) == 2
    fish.request("再说一句")
    until(lambda: not fish.busy)
    sprite.bubble_timer.timeout.emit()
    until(lambda: not sprite.bubble.isVisible())
    assert fish.growth.state(datetime.now()).days == days


def test_tired_is_temporary_and_no_extra_memory(fish, monkeypatch):
    now = 150
    monkeypatch.setattr("bluefish.app.monotonic", lambda: now)
    monkeypatch.setattr("bluefish.sprite.monotonic", lambda: now)
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter(["我陪你。"]))
    monkeypatch.setattr("bluefish.sprite.random.random", lambda: 0)
    fish.settings.setValue("voice", False)
    fish.request("我今天很累")
    until(lambda: not fish.busy)
    sprite = fish.sprite
    sprite.bubble.hide()
    sprite.next_action()
    assert not sprite.direction and sprite.calm
    assert not fish.conversation.memory.load()
    now += 1801
    assert not sprite.calm


def test_music_preference_follows_saved_memory_and_undo(fish, monkeypatch):
    observed = {}

    def select(pool, weights):
        observed.update(zip(pool, weights))
        return [pool[0]]

    monkeypatch.setattr("bluefish.actions.random.choices", select)
    fish.save_memory("我喜欢听音乐", automatic=True)
    pool = [LOOK, "小提琴演奏", "吹笛子"]
    fish.sprite.choreography.choose_idle(pool)
    assert observed["小提琴演奏"] == observed["吹笛子"] > observed[LOOK]
    fish.confirm_memory()
    assert not fish.conversation.memory.load()
    assert not fish.sprite.choreography.likes_music
    fish.pin("记住：我不喜欢音乐")
    assert not fish.sprite.choreography.likes_music


def test_approach_and_familiar_greeting(fish, monkeypatch):
    sprite = fish.sprite
    area = sprite.screen().availableGeometry()
    sprite.move(area.topLeft())
    sprite.idle_preference = IDLE
    sprite.last_contact -= 3700
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    monkeypatch.setattr("bluefish.sprite.random.random", lambda: 0)
    monkeypatch.setattr("bluefish.sprite.QCursor.pos", lambda: area.bottomRight())
    sprite.next_action()
    assert sprite.direction == 1
    sprite.next_action()
    assert sprite.action == WAVE and not sprite.bubble.isVisible()
    sprite.stage = "熟悉"
    fish.settings.setValue("roam", False)
    sprite.play(IDLE)
    sprite.last_contact -= 1900
    sprite.next_action()
    assert sprite.action == WAVE and not sprite.direction
    assert not fish.conversation.session.messages


@pytest.mark.parametrize("separator", ["", "\n"])
def test_speech_bubble_has_soft_corners_and_two_lines(fish, separator):
    sprite = fish.sprite
    sprite.say(f"嘿嘿，你好呀～{separator}今天过得怎么样呀？")
    bubble = sprite.bubble
    image = bubble.grab().toImage()
    assert image.pixelColor(0, 0).alpha() == 0
    assert bubble.windowFlags() & Qt.WindowTransparentForInput
    assert bubble.geometry().center().x() == sprite.geometry().center().x()
    # Count the actual ink bands, not the expected number of source newlines.
    ink = [any(image.pixelColor(x, y).alpha() > 200 and image.pixelColor(x, y).lightness() < 110
               for x in range(image.width() // 8, 7 * image.width() // 8))
           for y in range(image.height())]
    assert sum(row and not prev for prev, row in zip([False] + ink, ink)) == 2


def test_speech_tail_points_towards_sprite_at_screen_edges(fish):
    sprite = fish.sprite
    area = sprite.screen().availableGeometry()
    for top in (False, True):
        sprite.move(area.left(), area.top() if top else area.bottom() - sprite.height())
        sprite.say("深深在呢！")
        bubble = sprite.bubble
        assert area.contains(bubble.geometry())
        assert (bubble.y() > sprite.y()) == top
        image = bubble.grab().toImage()
        y = round(12 * image.devicePixelRatio())
        if not top:
            y = image.height() - 1 - y
        assert image.pixelColor(image.width() // 2, y).alpha() > 200
        assert image.pixelColor(image.width() // 3, y).alpha() < 100


def test_long_unbroken_text_is_wrapped_and_selectable(fish):
    fish.open_chat()
    text = "https://example.invalid/" + "abc123" * 28
    message = fish.chat.message("assistant", "…")
    QTest.qWait(50)
    message.setPlainText(text)
    QTest.qWait(100)
    assert message.toPlainText() == text
    assert message.document().firstBlock().layout().lineCount() > 1
    assert message.verticalScrollBar().maximum() == 0
    assert message.horizontalScrollBar().maximum() == 0


def test_transcript_does_not_send_and_both_paths_read_aloud(fish, monkeypatch):
    spoken, requests = [], []

    def reply(messages, *_, **kwargs):
        requests.append(messages[-1]["content"])
        yield "没"
        yield "问题"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    monkeypatch.setattr(fish.speaker, "speak", lambda text, *, rate: spoken.append((text, rate)))
    monkeypatch.setattr(fish.recognizer, "decode", lambda *_: "语音草稿")
    fish.key = "local fixture"
    fish.open_chat()
    fish.mic.captured.emit(b"", 16000, 1, None)
    until(lambda: fish.chat.draft.toPlainText() == "语音草稿")
    assert not requests
    fish.chat.send.click()
    until(lambda: len(spoken) == 1)
    fish.chat.draft.setPlainText("文字")
    QTest.keyClick(fish.chat.draft, Qt.Key_Return)
    until(lambda: len(spoken) == 2)
    assert requests == ["语音草稿", "文字"]
    assert spoken == [("没问题", 1.0), ("没问题", 1.0)]


def test_background_quiet_mode_and_manual_memory(fish, monkeypatch):
    calls = []
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    monkeypatch.setattr(fish, "request", lambda text, **opts: calls.append(opts))
    fish.key = "local fixture"
    now = datetime(2026, 12, 17, 9)
    fish.set_quiet(True)
    fish.check_in(now)
    fish.set_quiet(False)
    fish.open_chat()
    fish.chat.draft.setPlainText("记住：叫我小陈")
    fish.send()
    assert fish.conversation.memory.load()[0]["text"] == "叫我小陈"
    fish.check_in(now)
    assert not calls
    fish.chat.hide()
    fish.settings.setValue("careEnabled", False)
    fish.check_in(now)
    assert not calls
    fish.settings.setValue("careEnabled", True)
    fish.check_in(now)
    fish.check_in(now)
    assert calls == [{"care": True}]
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: True)
    fish.check_in(now.replace(hour=14))
    assert len(calls) == 1


def test_cancelling_stale_reply(fish, monkeypatch):
    waiting = Event()

    def reply(messages, key, stop, **kwargs):
        waiting.set()
        stop.wait(3)
        yield "过期回复"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    fish.key = "local fixture"
    fish.open_chat()
    fish.chat.draft.setPlainText("取消这一条")
    fish.send()
    until(waiting.is_set)
    assert fish.sprite.bubble.dots.isActive()
    fish.chat.stop.click()
    assert not fish.busy
    assert not fish.sprite.bubble.dots.isActive()
    assert not fish.sprite.bubble.isVisible()
    assert not fish.conversation.session.messages
    assert fish.growth.state(datetime.now()).days == 0
    assert fish.chat.draft.toPlainText() == "取消这一条"


def test_hidden_clip_and_lock_survive_power_resume(fish, monkeypatch):
    from bluefish.sprite import IDLE, THINK

    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    fish.sprite.hide()
    fish.sprite.play(THINK)
    fish.sprite.show()
    fish.sprite.play(IDLE)
    clip = fish.sprite.clips[IDLE]
    until(lambda: clip.currentFrameNumber() > 1)
    fish.suspend(True, "session_lock")
    fish.suspend(True, "power_suspend")
    fish.suspend(False, "power_resume")
    assert fish.block_care()
    fish.suspend(False, "session_unlock")
    assert not fish.block_care()


def test_late_check_in_is_not_shown_or_spoken(fish, monkeypatch):
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter(["夜间问候"]))
    monkeypatch.setattr(fish.care, "daytime", lambda _: False)
    fish.settings.setValue("careVoice", True)
    spoken = []
    monkeypatch.setattr(fish.speaker, "speak", lambda text, **_: spoken.append(text))
    fish.request("问候", care=True)
    until(lambda: not fish.busy)
    assert not fish.sprite.bubble.isVisible()
    assert not fish.conversation.session.messages
    assert not spoken


def test_muted_playback_and_stop(fish):
    from PySide6.QtMultimedia import QMediaPlayer

    from bluefish.paths import MODEL

    speaker = fish.speaker
    speaker.output.setMuted(True)
    audio = ((MODEL / "test_wavs/zh.wav").read_bytes(), "测试")
    speaker.play(audio, 0.9)
    until(lambda: speaker.player.position() > 0)
    assert speaker.player.playbackRate() == pytest.approx(0.9)
    fish.chat.stop.click()
    assert speaker.player.playbackState() == QMediaPlayer.StoppedState
    assert not speaker.buffer.isOpen()
    speaker.play(audio)
    assert speaker.player.playbackRate() == 1.0


@pytest.mark.parametrize("answer,action,rate", [
    ("我们一步步来。", "待机呼吸休闲", 1.0),
    ("太棒啦！", "点击回应-开心跃动", 1.06),
    ("我都脸红啦。", "点击回应-害羞惊讶", 0.95),
    ("哼，才没有呢。", "点击回应-傲娇生气", 1.02),
    ("晚安，做个好梦。", "打瞌睡被惊醒", 0.9),
    ("一起放松会儿吧。", "悠闲哼歌", 0.96),
])
def test_reply_links_action_bubble_and_speech(fish, monkeypatch, answer, action, rate):
    spoken = []
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter(answer))
    monkeypatch.setattr(fish.speaker, "speak", lambda text, *, rate: spoken.append((text, rate)))
    fish.request("深深？")
    until(lambda: not fish.busy)
    assert fish.sprite.action == action
    assert not fish.sprite.sleeping
    bubble = fish.sprite.bubble
    assert bubble.emotion.action == action
    assert not bubble.dots.isActive()
    assert not bubble.grab().isNull()
    assert bubble.document.toPlainText() == answer
    assert fish.conversation.session.messages[-1].content == answer
    assert "相处 1 天" in fish.chat.caption.text()
    assert spoken == [(answer, rate)]


def test_thinking_ends_on_failure_and_does_not_interrupt_a_drag(fish, monkeypatch):
    def fail(*_, **kwargs):
        raise RuntimeError("请求中断")

    monkeypatch.setattr("bluefish.app.stream_reply", fail)
    fish.request("保留草稿")
    assert fish.sprite.bubble.dots.isActive()
    until(lambda: not fish.busy)
    assert not fish.sprite.bubble.isVisible()
    assert fish.chat.draft.toPlainText() == "保留草稿"
    assert fish.sprite.action == "待机呼吸休闲"
    fish.settings.setValue("voice", False)
    dragging = Event()

    def reply(*_, **kwargs):
        assert dragging.wait(3)
        yield "太好啦"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    fish.request("成功了")
    QTest.mousePress(fish.sprite, Qt.LeftButton)
    QTest.mouseMove(fish.sprite, QPoint(100, 80))
    assert fish.sprite.dragging
    dragging.set()
    until(lambda: not fish.busy)
    assert fish.conversation.session.messages[-1].content == "太好啦"
    assert fish.sprite.action == "被鼠标拖拽悬空反馈"
    assert not fish.sprite.bubble.isVisible()
    QTest.mouseRelease(fish.sprite, Qt.LeftButton)


def test_memory_vote_streams_body_only_and_needs_confirmation(fish, monkeypatch):
    requests, spoken = [], []
    resume = Event()

    def reply(messages, *_, **kwargs):
        requests.append(messages)
        yield MEMORY_MARK
        yield "太棒"
        assert resume.wait(3)
        yield "啦！"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    monkeypatch.setattr(fish.speaker, "speak", lambda text, **_: spoken.append(text))
    fish.settings.setValue("memorySuggestions", True)
    fish.open_chat()
    fish.request("我喜欢火锅")
    live = fish.chat.messages.itemAt(fish.chat.messages.count() - 1).widget().findChild(Message)
    until(lambda: live.toPlainText() == "太棒")
    bubble = fish.sprite.bubble
    assert bubble.isVisible() and bubble.document.toPlainText() == "太棒"
    assert not bubble.dots.isActive() and not fish.sprite.bubble_timer.isActive()
    assert not spoken
    assert not fish.chat.suggestion.isVisible()
    resume.set()
    until(lambda: not fish.busy)
    assert len(requests) == 1 and MEMORY_MARK in requests[0][0]["content"]
    assert live.toPlainText() == "太棒啦！"
    assert fish.sprite.bubble.document.toPlainText() == "太棒啦！"
    assert fish.sprite.bubble_timer.isActive()
    assert spoken == ["太棒啦！"]
    assert [m.content for m in fish.conversation.session.messages] == ["我喜欢火锅", "太棒啦！"]
    assert not fish.conversation.memory.load()
    assert fish.chat.suggestion.isVisible()
    fish.chat.confirm.click()
    assert [m["text"] for m in fish.conversation.memory.load()] == ["我喜欢火锅"]
    manager = Memories(fish.conversation, fish.chat)
    assert "已确认" in manager.details.text()
    assert manager.list.currentItem().text() == "我喜欢火锅"
    manager.reject()
    fish.chat.confirm.click()
    assert not fish.conversation.memory.load()
    assert not fish.chat.suggestion.isVisible()


def test_live_bubble_follows_long_answer_and_clears_on_stop(fish, monkeypatch):
    more = Event()
    prefix = "这一段比较长。" * 16

    def reply(messages, key, stop, **kwargs):
        yield prefix
        assert more.wait(3)
        yield "刚刚说到这里。"
        stop.wait(3)
        yield "已经取消的内容"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    fish.request("继续说")
    bubble = fish.sprite.bubble
    until(lambda: bubble.document.toPlainText().endswith("长。"))
    more.set()
    until(lambda: bubble.document.toPlainText().endswith("刚刚说到这里。"))
    assert len(bubble.document.toPlainText().replace("\n", "")) <= 90
    assert fish.busy and bubble.isVisible() and not fish.sprite.bubble_timer.isActive()
    fish.stop()
    QTest.qWait(50)
    assert not bubble.isVisible() and fish.sprite.action == IDLE
    assert not fish.conversation.session.messages


def test_manual_default_dismissal_and_cancel_leave_no_long_term_memory(fish, monkeypatch):
    requests = []

    def reply(messages, *_, **kwargs):
        requests.append(messages)
        yield (MEMORY_MARK if MEMORY_MARK in messages[0]["content"] else "") + "一起吃吧。"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    fish.settings.setValue("voice", False)
    fish.open_chat()
    fish.request("我喜欢火锅")
    until(lambda: not fish.busy)
    assert MEMORY_MARK not in requests[0][0]["content"]
    assert not fish.chat.suggestion.isVisible()
    fish.settings.setValue("memorySuggestions", True)
    fish.request("我喜欢面条")
    until(lambda: not fish.busy)
    assert fish.chat.suggestion.isVisible()
    fish.chat.dismiss.click()
    assert not fish.chat.suggestion.isVisible()
    fish.request("我喜欢辣椒")
    fish.stop()
    QTest.qWait(50)
    assert not fish.chat.suggestion.isVisible()
    assert not fish.conversation.memory.load()


def test_auto_memory_setting_save_and_undo(fish, monkeypatch):
    requests, spoken = [], []

    def choose_auto(dialog):
        assert dialog.memory_modes[MemoryMode.MANUAL].isChecked()
        dialog.memory_modes[MemoryMode.AUTO].click()
        assert not dialog.memory_modes[MemoryMode.MANUAL].isChecked()
        dialog.save.click()
        return dialog.result()

    def reply(messages, *_, **kwargs):
        requests.append(messages)
        yield MEMORY_MARK + "番茄锅"
        yield "怎么样？"

    monkeypatch.setattr(Preferences, "exec", choose_auto)
    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    monkeypatch.setattr(fish.speaker, "speak", lambda text, **_: spoken.append(text))
    fish.key = "local fixture"
    fish.open_chat()
    fish.preferences()
    assert MemoryMode.read(fish.settings) is MemoryMode.AUTO
    reopened = Preferences(fish.settings, True)
    assert reopened.memory_modes[MemoryMode.AUTO].isChecked()
    reopened.reject()
    reopened.deleteLater()
    fish.chat.draft.setPlainText("我喜欢火锅")
    fish.send()
    until(lambda: not fish.busy)
    assert len(requests) == 1
    system = requests[0][0]["content"]
    assert "自动保存" in system and MEMORY_MARK in system and "逐条确认" not in system
    assert spoken == ["番茄锅怎么样？"]
    assert fish.conversation.session.messages[-1].content == "番茄锅怎么样？"
    assert fish.sprite.bubble.document.toPlainText() == "番茄锅怎么样？"
    entry, = fish.conversation.memory.load()
    assert (entry["text"], entry["source"]) == ("我喜欢火锅", "auto")
    assert fish.chat.suggestion.isVisible() and "已自动记住" in fish.chat.suggestion_text.text()
    assert fish.chat.confirm.text() == "撤销"
    manager = Memories(fish.conversation, fish.chat)
    assert "AI 自动保存" in manager.details.text()
    manager.reject()
    fish.chat.confirm.click()
    assert not fish.conversation.memory.load()
    assert not fish.chat.suggestion.isVisible()


@pytest.mark.parametrize("start,end", [("confirm", "auto"), ("auto", "manual"), ("auto", "confirm")])
def test_memory_mode_change_during_reply_disables_vote(fish, monkeypatch, start, end):
    resume = Event()

    def reply(*_, **kwargs):
        yield MEMORY_MARK
        assert resume.wait(3)
        yield "好呀。"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    fish.settings.setValue("voice", False)
    fish.settings.setValue("memoryMode", start)
    fish.request("我喜欢蓝色")
    fish.settings.setValue("memoryMode", end)
    resume.set()
    until(lambda: not fish.busy)
    assert fish.conversation.session.messages[-1].content == "好呀。"
    assert not fish.conversation.memory.load() and not fish.chat.candidate


@pytest.mark.parametrize("failure", ["conflict", "capacity", "disk", "commit"])
def test_auto_memory_failure_keeps_chat_usable(fish, monkeypatch, failure):
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter([MEMORY_MARK, "知道啦。"]))
    fish.settings.setValue("memoryMode", "auto")
    fish.settings.setValue("voice", False)
    assert fish.pin("记住：我喜欢蓝色")
    memory = fish.conversation.memory
    if failure == "capacity":
        memory.max_entries = 1
    elif failure == "disk":
        monkeypatch.setattr(memory, "apply_ops", lambda *a, **k: False)
    elif failure == "commit":
        monkeypatch.setattr(fish.conversation.store, "save", lambda *_: False)
    fish.request("我不喜欢蓝色" if failure == "conflict" else "我喜欢火锅")
    until(lambda: not fish.busy)
    assert fish.chat.send.isEnabled() and not fish.chat.undo_id
    assert [m["text"] for m in memory.load()] == ["我喜欢蓝色"]
    assert fish.sprite.bubble.document.toPlainText() == "知道啦。"
    notice = {"conflict": "冲突", "capacity": "已满", "disk": "记忆未保存", "commit": "对话未能保存"}
    assert notice[failure] in fish.chat.status.text()


def test_auto_memory_skips_no_vote_failed_stream_and_cancellation(fish, monkeypatch):
    requests = []

    def reply(messages, *_, **kwargs):
        requests.append(messages[0]["content"])
        if messages[-1]["content"] == "我喜欢阅读":
            yield MEMORY_MARK + "书"
            raise RuntimeError("回复中断")
        yield "嗯嗯。"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    fish.settings.setValue("memoryMode", "auto")
    fish.settings.setValue("voice", False)
    for text in ("我喜欢蓝色", "今天加班到十一点，好累", "我常用的手机号", "我喜欢阅读"):
        fish.request(text)
        until(lambda: not fish.busy)
    assert [MEMORY_MARK in system for system in requests] == [True, False, False, True]
    assert fish.chat.draft.toPlainText() == "我喜欢阅读"
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter([MEMORY_MARK, "好。"]))
    fish.request("我喜欢火锅")
    fish.stop()
    QTest.qWait(50)
    assert not fish.conversation.memory.load() and not fish.chat.candidate


def test_auto_memory_drives_one_dated_check_in_without_sharing_chat(fish, monkeypatch):
    requests = []

    def reply(messages, *_, care):
        requests.append(messages)
        yield "今天辛苦啦。" if care else MEMORY_MARK + "祝你顺利！"

    monkeypatch.setattr("bluefish.app.stream_reply", reply)
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    monkeypatch.setattr(fish.care, "daytime", lambda _: True)
    fish.key = "local fixture"
    fish.settings.setValue("memoryMode", "auto")
    fish.settings.setValue("voice", False)
    fish.request("我明天有面试")
    until(lambda: not fish.busy)
    tomorrow = (datetime.now() + timedelta(days=1)).replace(hour=18)
    assert str(tomorrow.date()) in fish.chat.suggestion_text.text()
    fish.check_in(tomorrow)
    until(lambda: not fish.busy)
    fish.check_in(tomorrow.replace(hour=20))
    assert len(requests) == 2
    system, prompt = requests[-1]
    assert "面试" in prompt["content"] and "我明天有面试" not in prompt["content"]
    assert MEMORY_MARK not in system["content"] and "面试" not in system["content"]
    assert len(fish.conversation.memory.load()) == 1


def test_sleep_and_stop_override_reactions(fish, monkeypatch):
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter(["好耶！"]))
    fish.settings.setValue("voice", False)
    fish.request("再试一次")
    fish.sprite.sleep(True)
    QTest.qWait(60)
    assert not fish.busy and not fish.conversation.session.messages
    assert fish.sprite.sleeping and not fish.sprite.bubble.isVisible()
    assert fish.sprite.action == SLEEP
    fish.sprite.perform("轻快摇摆舞")
    assert fish.sprite.action == SLEEP
    fish.sprite.sleep(False)
    assert fish.sprite.action == "超大伸懒腰"
    fish.request("你好")
    until(lambda: not fish.busy)
    assert fish.sprite.action == "点击回应-开心跃动"
    fish.stop()
    assert fish.sprite.action == "待机呼吸休闲"
    assert not fish.sprite.bubble.isVisible()


@pytest.mark.parametrize("name", ["小提琴演奏", *ORIGINALS, *FESTIVALS])
def test_shows_menu_plays_the_selected_clip_and_returns_to_idle(fish, monkeypatch, name):
    sprite = fish.sprite
    assert set(sprite.paths) == ALL_ACTIONS

    class ShowMenu(QMenu):
        def exec(self, point):
            shows = next(a.menu() for a in self.actions() if a.text() == "表演")
            assert shows.isEnabled() == (not sprite.sleeping)
            if sprite.sleeping:
                return
            groups = {a.text(): a.menu() for a in shows.actions() if a.menu()}
            assert groups.keys() == SHOWS.keys()
            assert sum(len(group.actions()) for group in groups.values()) == 104
            stage = groups[next(title for title, names in SHOWS.items() if name in names)]
            next(a for a in stage.actions() if a.text() == name).trigger()

    monkeypatch.setattr("bluefish.app.QMenu", ShowMenu)
    fish.show_menu(QPoint())
    assert sprite.action == name
    clip = sprite.clips[sprite.action]
    until(lambda: clip.currentFrameNumber() > 1)
    clip.jumpToFrame(clip.frameCount() // 2)
    assert clip.currentFrameNumber() == clip.frameCount() // 2
    assert not clip.currentPixmap().isNull()
    clip.jumpToFrame(clip.frameCount() - 1)
    until(lambda: sprite.action == SHY)
    until(lambda: sprite.action == IDLE)
    assert clip.currentPixmap() is None
    assert not sprite.sleeping
    sprite.perform(name)
    until(lambda: clip.currentFrameNumber() > 1)
    sprite.perform(IDLE)
    assert sprite.action == IDLE and clip.currentPixmap() is None
    sprite.sleep(True)
    fish.show_menu(QPoint())
    assert sprite.action == SLEEP


def test_pats_and_idle_avoid_recent_shows_without_moving(fish):
    sprite = fish.sprite
    fish.settings.setValue("roam", False)
    for y in (85, 145):
        names = []
        for _ in range(6):
            QTest.mouseClick(sprite, Qt.LeftButton, pos=QPoint(180, y))
            sprite.click.stop()
            sprite.pat()
            names.append(sprite.action)
        assert len(set(names)) == 6
        if y == 85:
            assert "点击回应-傲娇生气" not in names
    sprite.play(IDLE)
    names = []
    for _ in range(6):
        sprite.next_action()
        assert sprite.direction == 0
        names.append(sprite.action)
        sprite.next_action()
        assert sprite.action == IDLE
    assert len(set(names)) == 6


def test_roam_cooldown_falls_back_to_stationary_idle_and_allows_requests(fish, monkeypatch):
    sprite = fish.sprite
    fish.settings.setValue("roam", True)
    sprite.idle_preference = Emotion.SLEEPY.action
    monkeypatch.setattr("bluefish.sprite.random.random", lambda: 0.0)
    moves = []
    for _ in MOVES:
        sprite.next_action()
        assert sprite.direction != 0
        moves.append(sprite.action)
        sprite.next_action()
    assert set(moves) == set(MOVES)
    sprite.next_action()
    assert sprite.direction == 0 and sprite.action not in (*MOVES, IDLE)
    first = sprite.action
    sprite.perform(first)
    assert sprite.action == first
    sprite.next_action()
    if first in STAGE_SHOWS:
        assert sprite.action == SHY
        sprite.next_action()
    assert sprite.action == IDLE
    sprite.next_action()
    assert sprite.direction == 0 and sprite.action not in (*MOVES, IDLE, first)


def test_confirmed_clicks_and_a_double_click_use_real_timer(fish):
    sprite = fish.sprite
    sprite.idle_preference = IDLE
    head = QPoint(180, 80)
    QTest.mousePress(sprite, Qt.LeftButton, pos=head)
    QTest.mouseMove(sprite, head + QPoint(1, 0))
    QTest.mouseRelease(sprite, Qt.LeftButton, pos=head)
    assert sprite.click.isActive() and sprite.action == IDLE
    until(lambda: sprite.action == WAVE)
    assert sprite.clips[WAVE].currentFrameNumber() > 0
    for y, expected in ((80, SHY), (80, "凭空生花"), (140, TICKLE), (140, SPIN)):
        QTest.mouseClick(sprite, Qt.LeftButton, pos=QPoint(180, y))
        until(lambda expected=expected: sprite.action == expected)
    opened = []
    sprite.chat.connect(lambda: opened.append(True))
    QTest.mouseClick(sprite, Qt.LeftButton, pos=head)
    QTest.mouseDClick(sprite, Qt.LeftButton, pos=head)
    QTest.mouseRelease(sprite, Qt.LeftButton, pos=head)
    QTest.qWait(sprite.click.interval() + 80)
    assert opened == [True] and fish.chat.isVisible()
    assert sprite.action == IDLE
    assert not fish.conversation.session.messages
    assert fish.growth.state(datetime.now()).closeness == 0


def drag_to_edge(sprite):
    sprite.move(sprite.screen().availableGeometry().topLeft())
    QTest.mousePress(sprite, Qt.LeftButton, pos=QPoint(180, 90))
    QTest.mouseMove(sprite, QPoint(90, 50))
    assert sprite.action == DRAG and not sprite.click.isActive()
    QTest.mouseRelease(sprite, Qt.LeftButton, pos=QPoint(90, 50))


def test_drag_lands_once_at_edge_and_menu_uses_full_clip(fish):
    sprite = fish.sprite
    drag_to_edge(sprite)
    assert sprite.action == LAND
    frames = []
    sprite.clips[LAND].frameChanged.connect(frames.append)
    until(lambda: sprite.action == IDLE, timeout=3000)
    assert 60 in frames and 192 in frames and 100 not in frames
    assert sprite.pos() == sprite.screen().availableGeometry().topLeft()
    assert fish.settings.value("position", None, QPoint) == sprite.pos()
    sprite.perform(LAND)
    clip = sprite.clips[LAND]
    assert clip.currentFrameNumber() == 0
    clip.jumpToFrame(65)
    assert clip.currentFrameNumber() == 65
    clip.jumpToFrame(205)
    assert sprite.action == LAND


def test_redrag_reply_and_incomplete_landing(fish, tmp_path):
    sprite = fish.sprite
    drag_to_edge(sprite)
    assert sprite.action == LAND
    drag_to_edge(sprite)
    sprite.react("好耶！", Emotion.HAPPY)
    QTest.qWait(1400)
    assert sprite.action == Emotion.HAPPY.action and sprite.bubble.isVisible()
    sprite.paths[LAND] = tmp_path
    drag_to_edge(sprite)
    assert sprite.action == IDLE and not sprite.click.isActive()


def test_pat_cannot_steal_a_reply_or_restart_speech(fish, monkeypatch):
    sprite = fish.sprite
    spoken, stopped = [], []
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter(["好耶！"]))
    monkeypatch.setattr(fish.speaker, "speak", lambda text, **_: spoken.append(text))
    monkeypatch.setattr(fish.speaker, "stop", lambda: stopped.append(True))
    QTest.mouseClick(sprite, Qt.LeftButton)
    fish.request("成功啦")
    until(lambda: not fish.busy)
    assert not sprite.click.isActive()
    before = sprite.bubble_timer.remainingTime()
    action = sprite.action
    QTest.mouseClick(sprite, Qt.LeftButton)
    QTest.qWait(sprite.click.interval() + 80)
    assert sprite.action == action and sprite.bubble.isVisible()
    assert sprite.bubble.document.toPlainText() == "好耶！"
    assert 0 < sprite.bubble_timer.remainingTime() < before
    assert spoken == ["好耶！"] and not stopped
    sprite.bubble.hide()
    QTest.mouseClick(sprite, Qt.LeftButton, pos=QPoint(180, 80))
    until(lambda: sprite.action == STAR)
    fish.stop()
    assert stopped == [True] and spoken == ["好耶！"]


def test_sleep_hide_and_suspend_cancel_pending_gestures(fish):
    sprite = fish.sprite
    QTest.mouseClick(sprite, Qt.LeftButton)
    sprite.sleep(True)
    assert not sprite.click.isActive()
    QTest.mouseClick(sprite, Qt.LeftButton)
    until(lambda: not sprite.sleeping)
    assert sprite.action == "超大伸懒腰"
    QTest.mouseClick(sprite, Qt.LeftButton)
    sprite.hide()
    sprite.show()
    assert not sprite.click.isActive()
    drag_to_edge(sprite)
    fish.suspend(True, "session_lock")
    fish.suspend(False, "session_unlock")
    assert sprite.action == IDLE
    QTest.mouseClick(sprite, Qt.LeftButton)
    fish.suspend(True, "power_suspend")
    fish.suspend(False, "power_resume")
    QTest.qWait(sprite.click.interval() + 80)
    assert sprite.action == IDLE
    # Resume refreshes energy from the local clock. Use the daytime greeting here.
    sprite.idle_preference = IDLE
    QTest.mouseClick(sprite, Qt.LeftButton, pos=QPoint(180, 80))
    until(lambda: sprite.action == WAVE)


def test_chat_choreography_stops_and_keeps_thinking_priority(fish, monkeypatch):
    sprite = fish.sprite
    sprite.react("…", Emotion.THINKING)
    first = sprite.action
    sprite.pat()
    sprite.perform("扑克魔术")
    assert sprite.action == first
    sprite.next_action()
    assert sprite.action != first and sprite.bubble.dots.isActive()
    sprite.finish_thinking()
    assert sprite.action == IDLE and not sprite.bubble.isVisible()
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter(["好呀！"]))
    fish.settings.setValue("voice", False)
    fish.request("给我拉一段小提琴吧")
    until(lambda: not fish.busy)
    assert sprite.action == "小提琴演奏"
    assert sprite.bubble.document.toPlainText() == "好呀！"
    fish.stop()
    assert sprite.action == IDLE and not sprite.bubble.isVisible()
    sprite.react("太棒啦！", Emotion.HAPPY)
    first = sprite.action
    sprite.react("太棒啦！", Emotion.HAPPY)
    assert sprite.action != first
    assert sprite.bubble.emotion is Emotion.HAPPY
    sprite.next_action()
    assert sprite.action == IDLE and sprite.bubble.isVisible()
    fish.stop()
    assert not sprite.bubble.isVisible()


def test_care_opt_out_discards_late_response_and_never_grows_bond(fish, monkeypatch):
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    monkeypatch.setattr(fish.care, "daytime", lambda _: True)
    monkeypatch.setattr("bluefish.app.stream_reply", lambda *a, **k: iter(["早上好呀！"]))
    fish.settings.setValue("memorySuggestions", True)
    fish.request("问候", care=True)
    fish.settings.setValue("careEnabled", False)
    until(lambda: not fish.busy)
    assert not fish.conversation.session.messages
    assert not fish.sprite.bubble.isVisible()
    fish.settings.setValue("careEnabled", True)
    fish.request("问候", care=True)
    until(lambda: not fish.busy)
    assert [m.role for m in fish.conversation.session.messages] == ["assistant"]
    assert fish.growth.state(datetime.now()).days == 0
    assert not fish.conversation.memory.load()

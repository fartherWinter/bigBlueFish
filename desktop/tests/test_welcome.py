import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPushButton

from bluefish.starbook import STARBOOK
from bluefish.theater import Theater
from bluefish.windows import Preferences, Welcome


@pytest.mark.parametrize("choice", ["一起捞星星", "在桌面陪我", "设置聊天", "Esc", "关闭"])
def test_welcome_routes_once_and_leaves_chat_optional(fish, qt, monkeypatch, choice):
    opened = []

    def choose(dialog):
        opened.append("欢迎")
        dialog.setAttribute(Qt.WA_DontShowOnScreen)
        dialog.show()
        if choice == "Esc":
            QTest.keyClick(dialog, Qt.Key_Escape)
        elif choice == "关闭":
            dialog.close()
        else:
            button = next(b for b in dialog.findChildren(QPushButton) if b.text() == choice)
            QTest.mouseClick(button, Qt.LeftButton)
        return dialog.result()

    def play(dialog):
        opened.append("一起捞星星")
        assert dialog.scenes.currentWidget() is dialog.pool
        assert not dialog.pool.guide and not dialog.pool.caught
        dialog.reject()

    monkeypatch.setattr(Welcome, "exec", choose)
    monkeypatch.setattr(Theater, "exec", play)
    monkeypatch.setattr(Preferences, "exec", lambda _: opened.append("设置聊天"))
    fish.start()
    qt.processEvents()
    saved = QSettings(fish.settings.fileName(), QSettings.IniFormat)
    assert saved.value("welcomeSeen", False, bool) and saved.value("offline", False, bool)
    fish.start()
    qt.processEvents()
    assert opened == (["欢迎", choice] if choice in ("一起捞星星", "设置聊天") else ["欢迎"])
    assert fish.sprite.isVisible() and not fish.chat.isVisible()
    assert not fish.key and not fish.busy and not fish.conversation.session.messages
    assert not fish.conversation.memory.load() and not saved.contains(STARBOOK)


@pytest.mark.parametrize("existing", ["settings", "album", "messages", "memory", "key"])
def test_upgrades_skip_the_welcome_card(fish, qt, monkeypatch, existing):
    if existing == "settings":
        fish.settings.setValue("roam", False)
    elif existing == "album":
        fish.settings.setValue(STARBOOK, '[[[0,2,3],"2026-12-30",false]]')
    elif existing == "messages":
        assert fish.conversation.commit("你好", "你好呀")
    elif existing == "memory":
        assert fish.conversation.remember("我喜欢蓝色")
    else:
        fish.key = "fixture"
    before = fish.settings.allKeys()
    opened = []
    monkeypatch.setattr(Welcome, "exec", lambda _: opened.append("欢迎"))
    monkeypatch.setattr(Preferences, "exec", lambda _: opened.append("设置"))
    fish.start()
    qt.processEvents()
    assert not opened and fish.settings.allKeys() == before


@pytest.mark.parametrize("keyboard", [False, True])
def test_connecting_chat_never_sends_the_waiting_draft(fish, monkeypatch, keyboard):
    sent, credentials = [], {}
    monkeypatch.setattr(fish, "request", sent.append)
    monkeypatch.setattr("bluefish.app.SecretStore.set", lambda _, key, value: bool(credentials.setdefault(key, value)))
    monkeypatch.setattr("bluefish.app.SecretStore.get", lambda _, key: credentials.get(key, ""))

    def configure(dialog):
        dialog.key.setText("test-key")
        dialog.save.click()
        return dialog.result()

    fish.draft_story("今晚看到了三颗星。")
    draft = fish.chat.draft
    submit = (lambda: QTest.keyClick(draft, Qt.Key_Return)) if keyboard else fish.chat.send.click
    assert fish.chat.send.text() == "设置聊天"
    monkeypatch.setattr(Preferences, "exec", lambda dialog: dialog.reject())
    submit()
    assert draft.toPlainText() == "今晚看到了三颗星。" and not fish.key and not sent
    monkeypatch.setattr(Preferences, "exec", configure)
    submit()
    assert fish.key and fish.chat.send.text() == "发送"
    assert draft.toPlainText() == "今晚看到了三颗星。" and not sent
    assert not fish.conversation.session.messages and not fish.conversation.memory.load()
    draft.insertPlainText("后来呢？")
    submit()
    assert sent == ["今晚看到了三颗星。后来呢？"] and not draft.toPlainText()


def test_offline_memory_command_stays_local(fish, monkeypatch):
    monkeypatch.setattr(fish, "preferences", lambda: pytest.fail("本地记忆不需要配置聊天"))
    monkeypatch.setattr(fish, "request", lambda *_: pytest.fail("本地记忆不应联网"))
    fish.chat.draft.setPlainText("记住：我喜欢海边")
    assert fish.chat.send.text() == "记住"
    fish.chat.send.click()
    assert fish.conversation.memory.load()[0]["text"] == "我喜欢海边"
    assert not fish.chat.draft.toPlainText() and fish.chat.send.text() == "设置聊天"

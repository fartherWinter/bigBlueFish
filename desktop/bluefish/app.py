import ctypes
import subprocess
import sys
import winreg
from ctypes import wintypes
from datetime import datetime
from functools import partial
from pathlib import Path
from time import monotonic

import keyring
from pet.chat.memory import MAX_ENTRY_CHARS, parse_remember_command
from pet.chat.models import SecretStore
from pet.context_menus.icons import vector_menu_icon
from pet.island.balance import fetch_balance, format_balance
from pet.session_watcher import SessionWatcher
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from .actions import IDLE, LOOK, SHOWS, SPIN, STAR, THINK
from .audio import Microphone, Recognizer, Speaker
from .dialogue import (
    MEMORY_MARK,
    Care,
    Conversation,
    MemoryMode,
    memory_candidate,
    stream_reply,
)
from .emotion import Emotion, feeling_tired, reply_emotion
from .growth import Growth
from .jobs import Jobs
from .paths import ROOT
from .sprite import SCALES, Sprite, fit, work_area
from .tides import Tides
from .windows import Chat, Memories, Preferences, Welcome


def desktop_busy():
    """Only query notification state and bounds; never read titles or screen contents."""
    state = ctypes.c_int()
    if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) != 0:
        return True
    if state.value != 5:  # QUNS_ACCEPTS_NOTIFICATIONS
        return True
    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = wintypes.HWND
    hwnd = user.GetForegroundWindow()
    if not hwnd:
        return True
    user.GetShellWindow.restype = wintypes.HWND
    if hwnd == user.GetShellWindow():
        return False
    user.MonitorFromWindow.restype = wintypes.HANDLE
    monitor = user.MonitorFromWindow(wintypes.HWND(hwnd), 2)

    class Info(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("screen", wintypes.RECT),
                    ("work", wintypes.RECT), ("flags", wintypes.DWORD)]

    info, rect = Info(), wintypes.RECT()
    info.size = ctypes.sizeof(info)
    if not (user.GetMonitorInfoW(wintypes.HANDLE(monitor), ctypes.byref(info))
            and user.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect))):
        return True
    return (rect.left <= info.screen.left and rect.top <= info.screen.top
            and rect.right >= info.screen.right and rect.bottom >= info.screen.bottom)


def autostart(enabled):
    path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as registry:
        if enabled:
            command = [sys.executable] if getattr(sys, "frozen", False) else [
                str(Path(sys.executable).with_name("pythonw.exe")), str(ROOT / "main.py")]
            winreg.SetValueEx(registry, "BigBlueFish", 0, winreg.REG_SZ,
                              subprocess.list2cmdline(command))
        else:
            try:
                winreg.DeleteValue(registry, "BigBlueFish")
            except FileNotFoundError:
                pass


class Companion:
    def __init__(self, root: Path, tray=True, *, self_test=False):
        self.conversation = Conversation(root)
        self.settings = QSettings(str(root / "settings.ini"), QSettings.IniFormat)
        self.care = Care(self.settings)
        self.growth = Growth(self.settings)
        self.secrets = SecretStore("BigBlueFish-SelfTest" if self_test else "BigBlueFish")
        self.key = self.secrets.get("deepseek")
        self.busy = self.background = self.transcribing = False
        self.prompt = ""
        self.jobs = Jobs()
        self.chat = Chat()
        self.chat.populate(self.conversation.session.messages)
        self.sprite = Sprite(self.settings, self.allow_attention)
        self.tides = Tides(self.settings, self.sprite, self.story_available, self.play_show, self.share_story)
        self.sprite.dive.changed.connect(self.dive_changed)
        self.favorites = self.settings.value("favorites", [], list)
        self.recent_shows = self.settings.value("recentShows", [], list)
        self.refresh_preferences()
        self.show_growth(datetime.now())
        self.sprite.chat.connect(self.open_chat)
        self.sprite.menu.connect(self.show_menu)
        self.sprite.sleep_changed.connect(self.sleep_changed)
        self.chat.preferences.clicked.connect(self.preferences)
        self.chat.erase.clicked.connect(self.clear)
        self.chat.memories.clicked.connect(lambda: self.manage_memories(self.chat))
        self.chat.pin.connect(self.pin)
        self.chat.confirm.clicked.connect(self.confirm_memory)
        self.chat.update_send(bool(self.key))
        self.chat.draft.textChanged.connect(lambda: self.chat.update_send(bool(self.key)))
        self.chat.draft.submitted.connect(self.send)
        self.chat.send.clicked.connect(self.send)
        self.chat.stop.clicked.connect(self.stop)
        self.recognizer = Recognizer()
        self.mic = Microphone(self.chat)
        self.mic.failed.connect(self.mic_failed)
        self.mic.captured.connect(self.transcribe)
        self.chat.mic.pressed.connect(self.listen)
        self.chat.mic.released.connect(self.mic.finish)
        self.chat.dismissed.connect(self.cancel_recording)
        self.speaker = Speaker(self.jobs)
        self.speaker.notice.connect(self.chat.notice)
        self.speaker.output.setVolume(self.settings.value("volume", 70, int) / 100)
        self.chat.read.connect(self.read)
        self.tray = None
        self.suspensions = set()
        self.away_since = None
        self.watcher = SessionWatcher(on_suspend_change=self.suspend)
        if self.watcher.install():
            self.watcher.register_session_notifications(self.sprite.winId())
        if tray:
            self.tray = QSystemTrayIcon(QApplication.windowIcon(), self.sprite)
            self.tray.setToolTip("蓝色大肥鱼 · 深深")
            self.tray.activated.connect(self.on_tray)
            self.tray.show()
        self.timer = QTimer(self.sprite, interval=5 * 60 * 1000)
        self.timer.timeout.connect(self.check_in)
        self.timer.start()

    @property
    def quiet(self):
        return self.settings.value("quiet", False, bool)

    def start(self):
        self.sprite.show()
        # Existing preferences and story collections predate the welcomeSeen flag.
        if (not self.key and not self.settings.allKeys() and self.settings.status() == QSettings.NoError
                and not self.conversation.session.messages and not self.conversation.memory.load()):
            QTimer.singleShot(0, self.sprite, self.welcome)

    def welcome(self):
        dialog = Welcome()
        choice = dialog.exec()
        dialog.deleteLater()
        self.settings.setValue("welcomeSeen", True)
        self.settings.setValue("offline", True)
        self.settings.sync()
        if choice == Welcome.STARS:
            self.tides.theater(stars=True)
        elif choice == Welcome.CHAT:
            self.preferences()

    def preferences(self):
        dialog = Preferences(self.settings, bool(self.key), self.chat if self.chat.isVisible() else None)

        def save():
            new_key = dialog.key.text().strip()
            if new_key:
                if not new_key.isascii() or any(c.isspace() for c in new_key):
                    QMessageBox.warning(dialog, "API Key", "请检查 Key 中的空格或非英文字符。")
                    return
                if not self.secrets.set("deepseek", new_key) or self.secrets.get("deepseek") != new_key:
                    QMessageBox.warning(dialog, "保存失败", "无法写入 Windows 凭据管理器。")
                    return
                self.stop()
                self.key = new_key
            enabled = dialog.options["autostart"].isChecked()
            if enabled != self.settings.value("autostart", False, bool):
                try:
                    autostart(enabled)
                except OSError:
                    QMessageBox.warning(dialog, "登录启动", "Windows 拒绝更改启动项。")
                    return
            for name, option in dialog.options.items():
                self.settings.setValue(name, option.isChecked())
            mode = next(mode for mode, button in dialog.memory_modes.items() if button.isChecked())
            self.settings.setValue("memoryMode", mode.value)
            self.settings.setValue("volume", dialog.volume.value())
            self.settings.setValue("offline", not self.key)
            self.settings.sync()
            if not self.settings.value("roam", True, bool) and self.sprite.direction:
                self.sprite.play(IDLE)
            self.speaker.output.setVolume(dialog.volume.value() / 100)
            if not self.settings.value("voice", True, bool):
                self.speaker.stop()
            if mode is not MemoryMode.CONFIRM and not self.chat.undo_id:
                self.chat.offer_memory()
            if self.background and not self.settings.value("careEnabled", True, bool):
                self.stop()
            dialog.accept()

        def forget():
            if QMessageBox.question(dialog, "移除 Key", "从 Windows 凭据管理器移除 Key？") != QMessageBox.Yes:
                return
            try:
                keyring.delete_password("BigBlueFish", "deepseek")
            except keyring.errors.KeyringError:
                QMessageBox.warning(dialog, "移除失败", "请检查 Windows 凭据管理器。")
                return
            self.stop()
            self.key = ""
            dialog.reject()

        dialog.save.clicked.connect(save)
        dialog.forget.clicked.connect(forget)
        start_chat = not self.key and not self.chat.isVisible()
        accepted = dialog.exec()
        dialog.key.clear()
        dialog.deleteLater()
        self.chat.update_send(bool(self.key))
        if accepted and start_chat and self.key:
            self.open_chat()

    def open_chat(self):
        self.sprite.clear_star_hint()
        self.sprite.knock.cancel()
        if self.background:
            self.stop()
        if self.sprite.sleeping:
            self.sprite.sleep(False)
        self.show_growth(datetime.now())
        self.sprite.bubble.hide()
        if not self.chat.isVisible():
            area = work_area(self.sprite.geometry().center())
            pos = self.sprite.pos()
            pos.setX(pos.x() - self.chat.width() + 50)
            if pos.x() < area.left():
                pos.setX(self.sprite.geometry().right() - 50)
            pos.setY(self.sprite.geometry().bottom() - self.chat.height())
            self.chat.move(fit(pos, self.chat.size(), area))
        self.chat.showNormal()
        self.chat.raise_()
        self.chat.activateWindow()
        self.chat.draft.setFocus()
        self.chat.bottom()

    def share_story(self, button):
        if self.busy or self.transcribing or self.mic.source:
            button.wait_for_chat()
            return
        button.finish()
        self.draft_story(button.story)

    def draft_story(self, text: str):
        self.open_chat()
        draft = self.chat.draft
        if parse_remember_command(draft.toPlainText()) is not None:
            self.chat.notice("草稿里有记忆指令，已保留原文，没有追加剧情。")
            return
        draft.appendPlainText(text)
        draft.moveCursor(QTextCursor.End)

    def show_growth(self, now):
        state = self.growth.state(now)
        self.sprite.stage = state.stage
        self.sprite.idle_preference = state.idle_action()
        if state.days:
            self.chat.caption.setText(f"相处 {state.days} 天  ·  {state.stage}  ·  {state.mood.label}")
        self.chat.caption.setToolTip(f"蓝色大肥鱼  ·  DeepSeek\n亲密度 {state.closeness}  ·  精力{state.energy}")

    def refresh_preferences(self):
        self.sprite.choreography.likes_music = self.conversation.likes_music()

    def manage_memories(self, parent):
        Memories(self.conversation, parent).exec()
        self.refresh_preferences()

    def pin(self, text):
        if len(text) > MAX_ENTRY_CHARS:
            self.chat.notice(f"最多记住 {MAX_ENTRY_CHARS} 字，请在记忆列表里手动摘录。")
        elif self.conversation.remember(text):
            self.refresh_preferences()
            self.chat.offer_memory()
            self.chat.notice("记住啦，已经存在本机。")
            return True
        else:
            self.chat.notice("没有保存，检查记忆内容或数据目录。")
        return False

    def confirm_memory(self):
        if self.chat.undo_id:
            if self.conversation.memory.remove(self.chat.undo_id):
                self.refresh_preferences()
                self.chat.offer_memory()
                self.chat.notice("已撤销保存。")
            else:
                self.chat.notice("撤销失败，请在记忆列表里重试。")
            return
        self.save_memory(self.chat.candidate)

    def save_memory(self, text, *, automatic=False):
        try:
            entry_id = self.conversation.save_suggestion(text, automatic=automatic)
        except ValueError as exc:
            self.chat.notice(str(exc))
        else:
            self.refresh_preferences()
            self.chat.offer_memory(text, entry_id, automatic=automatic)
            self.chat.notice("")

    def clear(self):
        if QMessageBox.question(self.chat, "清空对话", "清空聊天记录？长期记忆和相处进度将保留。") == QMessageBox.Yes:
            self.stop()
            self.chat.offer_memory()
            if not self.conversation.clear():
                self.chat.notice("清空失败。")
            self.chat.populate([])

    def listen(self):
        self.speaker.stop()
        self.sprite.voice(LOOK)
        self.chat.notice("正在听…")
        self.chat.mic.setText("松开识别")
        self.mic.begin()

    def cancel_recording(self):
        self.sprite.voice(None)
        if self.mic.source:
            self.mic.cancel()
            self.chat.notice("已取消录音。")
        if self.transcribing:
            self.jobs.cancel("asr")
            self.transcribing = False
            self.refresh()
            self.chat.notice("已取消听写。")
        self.chat.mic.setText("按住说话")

    def mic_failed(self, text):
        self.cancel_recording()
        self.chat.notice(text)

    def transcribe(self, *args):
        self.transcribing = True
        self.sprite.voice(THINK)
        self.refresh()
        self.chat.mic.setText("正在识别")
        self.chat.notice("本机听写中…")

        def finished(text="", error=""):
            self.transcribing = False
            self.sprite.voice(None, nod=bool(text))
            self.refresh()
            self.chat.mic.setText("按住说话")
            self.chat.notice(error)
            if text:
                self.chat.draft.insertPlainText(text)
                self.chat.draft.setFocus()

        self.jobs.run("asr", lambda *_: self.recognizer.decode(*args), finished,
                      lambda e: finished(error=str(e) if isinstance(e, ValueError)
                                         else "本机识别失败，请检查模型文件。"))

    def refresh(self):
        self.sprite.thinking = self.busy and not self.background
        ready = not (self.busy or self.transcribing)
        self.chat.send.setEnabled(ready)
        self.chat.mic.setEnabled(ready)
        self.chat.erase.setEnabled(ready)

    def send(self):
        text = self.chat.draft.toPlainText().strip()
        if self.busy or self.transcribing or self.mic.source:
            return
        if parse_remember_command(text) is not None:
            if self.pin(text):
                self.chat.draft.clear()
            return
        if not self.key:
            self.preferences()
            if self.key and text:
                self.chat.notice("聊天已设置，草稿还没发出。确认后点「发送」。")
            self.chat.draft.setFocus()
            return
        if not text:
            return
        self.speaker.stop()
        self.chat.draft.clear()
        self.request(text)

    def request(self, text, *, care=False):
        self.busy, self.background = True, care
        self.prompt = "" if care else text
        self.refresh()
        started = datetime.now()
        mode = MemoryMode.read(self.settings)
        candidate = "" if care or mode is MemoryMode.MANUAL else memory_candidate(text, started)
        context = self.conversation.context(text, tone=self.growth.state(started).tone(),
                                            care=care, mode=mode, suggest=bool(candidate))
        key = self.key
        if not care:
            self.chat.offer_memory()
            self.chat.notice("深深正在想…")
            self.chat.message("user", text)
            label = self.chat.message("assistant", "…")
            if not self.quiet:
                self.sprite.react("…", Emotion.THINKING)

        def work(stop, emit):
            answer = ""
            proposed = False
            for part in stream_reply(context, key, stop, care=care):
                if candidate and MEMORY_MARK in part:
                    if not answer.strip() and part.lstrip().startswith(MEMORY_MARK):
                        proposed = True
                    part = part.replace(MEMORY_MARK, "")
                    if not part:
                        continue
                answer += part
                if not care:
                    emit(answer)
            if not answer.strip():
                raise RuntimeError("没有收到回复，请重试。")
            return answer.strip(), proposed

        def progress(answer):
            label.setPlainText(answer)
            self.chat.bottom()
            # done() also updates the label, then presents the final emotion once.
            if self.sprite.thinking and not self.quiet and (body := answer.strip()):
                self.sprite.say(body)

        def done(result):
            answer, proposed = result
            now = datetime.now()
            if care and (not self.care.daytime(now) or self.block_care()):
                self.stop()
                return
            emotion = reply_emotion(answer, self.prompt)
            saved = self.conversation.commit(self.prompt, answer)
            milestone = 0
            if saved and not care:
                milestone = self.growth.record(now, emotion)
                if feeling_tired(text):
                    self.sprite.tired_until = monotonic() + 1800
                self.show_growth(now)
            self.busy = self.background = False
            self.prompt = ""
            self.refresh()
            if care:
                self.chat.message("assistant", answer)
            else:
                progress(answer)
            self.chat.notice("" if saved else "本次对话未能保存。")
            if saved and proposed and mode is MemoryMode.read(self.settings):
                if mode is MemoryMode.AUTO:
                    self.save_memory(candidate, automatic=True)
                else:
                    try:
                        self.conversation.check_suggestion(candidate)
                    except ValueError as exc:
                        self.chat.notice(str(exc))
                    else:
                        self.chat.offer_memory(candidate)
            if not self.quiet:
                self.sprite.react(answer, emotion, prompt="" if care else text, milestone=milestone)
            if self.settings.value("careVoice" if care else "voice", not care, bool):
                self.read(answer, emotion)

        def failed(exc):
            self.stop()
            if not care:
                self.chat.notice(str(exc) if isinstance(exc, RuntimeError) else "请求失败，请重试。")

        self.jobs.run("chat", work, done, failed, progress)

    def read(self, text, emotion=None):
        if not self.quiet and not self.sprite.sleeping and not self.sprite.suspended and not self.mic.source:
            self.speaker.speak(text, rate=(emotion or reply_emotion(text)).rate)

    def stop(self):
        self.cancel_recording()
        self.speaker.stop()
        if self.busy:
            self.jobs.cancel("chat")
            if not self.background:
                self.chat.populate(self.conversation.session.messages)
                if not self.chat.draft.toPlainText():
                    self.chat.draft.setPlainText(self.prompt)
                self.chat.notice("已停止生成。")
                self.sprite.finish_thinking()
            self.prompt = ""
            self.busy = self.background = False
            self.refresh()
        else:
            self.sprite.stop_reaction()

    def allow_attention(self):
        return (not self.chat.isVisible() and not self.busy and not self.transcribing
                and QApplication.activeModalWidget() is None and QApplication.activePopupWidget() is None
                and not desktop_busy())

    def story_available(self):
        sprite = self.sprite
        return (sprite.can_perform() and not sprite.calm and not sprite.manual_show
                and not sprite.knock.active and not sprite.bubble.isVisible()
                and not sprite.click.isActive() and sprite.anchor is None
                and not self.mic.source and not self.speaker.active and self.allow_attention())

    def block_care(self):
        return (not self.settings.value("careEnabled", True, bool)
                or self.sprite.dive.active or self.sprite.knock.active
                or self.sprite.mailing or self.sprite.envelope or self.sprite.star_hint is not None
                or self.sprite.keepsake != ""
                or self.quiet or self.sprite.focused or self.sprite.sleeping or self.sprite.suspended
                or not self.sprite.isVisible()
                or self.chat.isVisible() or self.transcribing or self.sprite.dragging
                or QApplication.activeModalWidget() is not None or desktop_busy())

    def set_focus(self, enabled):
        self.settings.setValue("focus", enabled)
        self.sprite.focused = enabled
        if enabled:
            self._pause_roaming()

    def _pause_roaming(self):
        self.sprite.clear_star_hint()
        if self.background:
            self.stop()
        if self.sprite.action == STAR:
            self.sprite.keepsake = ""
            self.sprite.update()
        self.sprite.knock.cancel()
        if (self.sprite.can_perform() and not self.sprite.bubble.isVisible()
                and not self.sprite.manual_show and not self.sprite.click.isActive()
                and self.sprite.anchor is None):
            self.sprite.cancel_interaction()
            self.sprite.play(IDLE)

    def dive_changed(self):
        if self.sprite.dive.active and not self.sprite.dive.ready:
            self._pause_roaming()
        self.sprite.update()

    def check_in(self, now=None):
        now = now or datetime.now()
        self.show_growth(now)
        if not self.key or self.busy or not self.care.due(now) or self.block_care():
            return
        topics = self.conversation.memory.load() if 17 <= now.hour < 21 else ()
        greeting = self.care.greeting(now, self.conversation.session.messages[-16:], topics)
        if not greeting:
            return
        self.care.claim(now)
        self.request(greeting, care=True)

    def set_quiet(self, enabled):
        self.settings.setValue("quiet", enabled)
        self.sprite.quiet = enabled
        if enabled:
            self.sprite.voice(None)
            self.sprite.finish_thinking()
            self.sprite.bubble.hide()
            self.sprite.cancel_interaction()
            if not self.sprite.sleeping:
                self.sprite.play(IDLE)
            self.speaker.stop()
            if self.background:
                self.stop()

    def sleep_changed(self, enabled):
        if enabled:
            self.stop()
            self.chat.hide()

    def suspend(self, active, reason):
        # A power resume must not undo an outstanding screen lock.
        source = reason.split("_", 1)[0]
        if active:
            if not self.suspensions:
                self.away_since = monotonic()
            self.suspensions.add(source)
            self.sprite.suspended = True
            self.sprite.cancel_interaction()
            self.cancel_recording()
            self.speaker.stop()
            self.sprite.finish_thinking()
            self.sprite.bubble.hide()
            if self.background:
                self.stop()
        else:
            self.suspensions.discard(source)
        self.sprite.suspended = bool(self.suspensions)
        self.sprite.dive.paused(self.sprite.suspended)
        self.sprite.update_playback()
        if not self.suspensions and self.away_since is not None:
            seconds = monotonic() - self.away_since
            self.away_since = None
            self.show_growth(datetime.now())
            self.sprite.welcome(seconds)

    def balance(self):
        if not self.key:
            self.preferences()
            return
        key = self.key
        self.sprite.say("查询中…")
        self.jobs.run("balance", lambda *_: format_balance(fetch_balance("https://api.deepseek.com", key)),
                      self.sprite.say, lambda _: self.sprite.say("余额查询失败，请检查网络或 Key。"))

    def on_tray(self, reason):
        if reason == QSystemTrayIcon.Context:
            from PySide6.QtGui import QCursor
            self.show_menu(QCursor.pos())
        elif reason == QSystemTrayIcon.Trigger:
            self.sprite.show()
            self.open_chat()

    def play_show(self, name):
        if self.sprite.can_perform():
            self.sprite.perform(name, keepsake=self.tides.keepsake(name))
            self.recent_shows = [name, *(item for item in self.recent_shows if item != name)][:6]
            self.settings.setValue("recentShows", self.recent_shows)

    def toggle_favorite(self, name):
        if name in self.favorites:
            self.favorites.remove(name)
        else:
            self.favorites.append(name)
        self.settings.setValue("favorites", self.favorites)

    def shows_menu(self, menu):
        shows = menu.addMenu("表演")
        shows.setIcon(vector_menu_icon(menu, "play"))
        shows.setEnabled(self.sprite.can_perform())
        shows.addAction("恢复待机", partial(self.sprite.perform, IDLE))
        available = {name for group in SHOWS.values() for name in group if name in self.sprite.paths}
        recent = [name for name in self.recent_shows if name in available]
        favorites = [name for name in self.favorites if name in available]
        if recent:
            last = recent[0]
            command = "取消收藏" if last in favorites else "收藏"
            shows.addAction(f"{command}「{last.split('-')[-1]}」", partial(self.toggle_favorite, last))
        for title, names in (("我的收藏", favorites), ("最近播放", recent)):
            if names:
                submenu = shows.addMenu(title)
                for name in names:
                    submenu.addAction(name.split("-")[-1], partial(self.play_show, name))
        shows.addSeparator()
        for title, group in SHOWS.items():
            names = [name for name in group if name in available]
            if not names:
                continue
            submenu = shows.addMenu(title)
            for name in names:
                label = "原地转圈" if name == SPIN else name.split("-")[-1]
                submenu.addAction(label, partial(self.play_show, name))

    def show_menu(self, point):
        menu = QMenu()
        menu.ensurePolished()
        menu.addAction(vector_menu_icon(menu, "chat"), "和深深聊天", self.open_chat)
        self.shows_menu(menu)
        self.tides.add_menu(menu)
        menu.addAction(vector_menu_icon(menu, "pin"), "我的记忆", lambda: self.manage_memories(self.sprite))
        menu.addAction(vector_menu_icon(menu, "balance"), "查询余额", self.balance)
        menu.addSeparator()
        sizes = menu.addMenu("桌宠大小")
        sizes.setIcon(vector_menu_icon(menu, "size"))
        for percent in SCALES:
            choice = sizes.addAction(f"{percent}%", partial(self.sprite.set_scale, percent))
            choice.setCheckable(True)
            choice.setChecked(percent == self.sprite.scale_percent)
        for title, checked, change in (("鼠标穿透", self.sprite.passthrough, self.sprite.set_passthrough),
                                       ("专注模式", self.sprite.focused, self.set_focus),
                                       ("免打扰", self.quiet, self.set_quiet)):
            option = menu.addAction(title)
            option.setCheckable(True)
            option.setChecked(checked)
            option.toggled.connect(change)
        menu.addSeparator()
        menu.addAction(vector_menu_icon(menu, "pet" if self.sprite.sleeping else "pause"),
                       "唤醒" if self.sprite.sleeping else "睡觉",
                       lambda: self.sprite.sleep(not self.sprite.sleeping))
        menu.addAction(vector_menu_icon(menu, "hide" if self.sprite.isVisible() else "character"),
                       "隐藏桌宠" if self.sprite.isVisible() else "显示桌宠",
                       lambda: self.sprite.setVisible(not self.sprite.isVisible()))
        menu.addSeparator()
        menu.addAction(vector_menu_icon(menu, "settings"), "设置", self.preferences)
        menu.addAction(vector_menu_icon(menu, "exit"), "退出", QApplication.quit)
        menu.exec(point)

    def close(self):
        self.timer.stop()
        self.watcher.unregister_session_notifications()
        self.watcher.uninstall()
        self.mic.cancel()
        self.speaker.stop()
        self.jobs.close()
        if self.tray:
            self.tray.hide()
        self.sprite.shutdown()
        self.conversation.store.flush()
        self.settings.sync()

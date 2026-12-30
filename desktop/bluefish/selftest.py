"""Offline installation check. No access to user settings, microphone or live API."""

import json
import tempfile
import wave
from datetime import date, timedelta
from pathlib import Path

import edge_tts
from pet.tts import sapi
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QImage

from .actions import ALL_ACTIONS
from .app import Companion
from .journal import Journal
from .paths import FISH, MODEL
from .postoffice import PostOffice
from .starbook import StarBook
from .theater import Theater
from .tides import PENDING_STAR
from .voyage import Voyage
from .windows import Preferences, Welcome


def verify_stories(fish, root):
    welcome = Welcome()
    welcome.setAttribute(Qt.WA_DontShowOnScreen)
    welcome.show()
    try:
        if welcome.grab().isNull():
            return False
    finally:
        welcome.close()
        welcome.deleteLater()
    book = Journal(fish.sprite, False, "", "", fish.tides.hang)
    book.suggest("和小鲸鱼捞三颗星，拼成一张星图。", "去捞星星", None)
    book.setAttribute(Qt.WA_DontShowOnScreen)
    book.show()
    try:
        book.hang.click()
        if fish.tides.lamp != "star" or book.preview.grab().isNull():
            return False
    finally:
        book.close()
        book.deleteLater()
    today = date.today()
    mail = PostOffice().send("moon", today - timedelta(days=1)).receive("moon", today)
    if not fish.tides._save(mail, silent=True) or "moon" not in fish.tides.received:
        return False
    play = Theater(fish.tides.received, True, "partial", fish.sprite,
                   lamp=fish.tides.lamp, album=fish.tides.album)
    play.setAttribute(Qt.WA_DontShowOnScreen)
    play.show()
    try:
        play.next_button.click()
        play.knock.click()
        play.knock.click()
        stage = play.stage
        stage.motion.setCurrentTime(stage.motion.duration())
        # The stage decodes the current pose on its first paint, including offscreen.
        if stage.step != 2 or stage.grab().isNull() or stage.pet.isNull():
            return False
        pose = stage.pet.toImage()
        play.switch.click()
        for _ in range(3):
            play.next_button.click()
        stage.motion.setCurrentTime(stage.motion.duration())
        if not (play.to_chat.isVisible() and "纸星灯" in play.to_chat.story
                and "暗号" not in play.to_chat.story and not stage.grab().isNull()
                and not stage.pet.isNull() and stage.pet.toImage() != pose):
            return False
        play.bonus.click()
        for _ in range(3):
            play.next_button.click()
            play.pool.motion.setCurrentTime(play.pool.motion.duration())
        if not (play.to_chat.isVisible() and "小鱼座" in play.to_chat.story
                and play.keep.isVisible() and not play.pool.grab().isNull()):
            return False
        play.keep.click()
        if not fish.tides.album.cards:
            return False
        if fish.settings.value(PENDING_STAR) != fish.tides.album.cards[0].route_id:
            return False
    finally:
        play.close()
        play.deleteLater()
    album = StarBook(fish.tides.album, parent=fish.sprite)
    album.setAttribute(Qt.WA_DontShowOnScreen)
    album.show()
    try:
        path = root / "小鱼座.png"
        if (album.view.grab().isNull() or not album.view.card.export(path)
                or QImage(str(path)).size() != QSize(2160, 1440)):
            return False
        album.sail.click()
        card = album.sail_card
        if card != fish.tides.album.cards[0]:
            return False
    finally:
        album.close()
        album.deleteLater()
    voyage = Voyage(card, parent=fish.sprite, back_title="回到原卡")
    voyage.setAttribute(Qt.WA_DontShowOnScreen)
    voyage.show()
    try:
        for _ in card.route:
            voyage.next_button.click()
            voyage.stage.motion.setCurrentTime(voyage.stage.motion.duration())
        return (voyage.back.isVisible() and voyage.to_chat.isVisible() and card.name in voyage.to_chat.story
                and not voyage.stage.grab().isNull())
    finally:
        voyage.close()
        voyage.deleteLater()


def verify(app):
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        fish = Companion(root, tray=False, self_test=True)
        if not fish.secrets.available or not edge_tts.Communicate or app.windowIcon().isNull():
            return 2
        if not fish.conversation.remember("记住：喜欢蓝色"):
            return 3
        clips = list(FISH.glob("*/*/meta.json"))
        if {path.parent.name for path in clips} != ALL_ACTIONS:
            return 4
        for path in clips:
            count = json.loads(path.read_text(encoding="utf-8"))["frames"]
            names = {p.name for p in path.parent.glob("f_*.webp")}
            if (names != {f"f_{i:04}.webp" for i in range(1, count + 1)}
                    or any(QImage(str(path.parent / f"f_{i:04}.webp")).isNull() for i in (1, count // 2, count))):
                return 4
        with wave.open(str(MODEL / "test_wavs/zh.wav")) as sample:
            text = fish.recognizer.decode(sample.readframes(sample.getnframes()), sample.getframerate())
        # Release the native model before Qt starts tearing down the test windows.
        fish.recognizer.engine = None
        if "早上9点" not in text:
            return 5
        if sapi.installed_voices():
            try:
                sapi.PROVIDER.synth("你好，深深。", sapi.PROVIDER.plan({}), root / "local.wav")
            finally:
                sapi.release_thread_com()
        fish.sprite.setAttribute(Qt.WA_DontShowOnScreen)
        fish.sprite.bubble.setAttribute(Qt.WA_DontShowOnScreen)
        fish.sprite.show()
        if not verify_stories(fish, root):
            return 8
        fish.sprite.say("嘿嘿，你好呀～今天过得怎么样呀？")
        bubble = fish.sprite.bubble.grab().toImage()
        if bubble.isNull() or bubble.pixelColor(0, 0).alpha() or not bubble.pixelColor(
                bubble.width() // 2, bubble.height() // 2).alpha():
            return 7
        dialog = Preferences(fish.settings, False)
        dialog.setAttribute(Qt.WA_DontShowOnScreen)
        dialog.show()
        # Let Qt destroy the dialog before Python tears down the Windows style.
        app.aboutToQuit.connect(dialog.deleteLater)
        app.aboutToQuit.connect(fish.close)
        QTimer.singleShot(1500, lambda: app.exit(6 if fish.sprite.image.isNull() else 0))
        return app.exec()

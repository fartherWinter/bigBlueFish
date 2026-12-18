"""Offline installation check. No access to user settings, microphone or live API."""

import json
import tempfile
import wave
from pathlib import Path

import edge_tts
from pet.tts import sapi
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage

from .actions import ALL_ACTIONS
from .app import Companion
from .paths import FISH, MODEL
from .windows import Preferences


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

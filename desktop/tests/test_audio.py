import wave
from threading import Event

import pytest

from bluefish.audio import Recognizer, synthesize
from bluefish.paths import MODEL


def test_recognizes_bundled_chinese_sample():
    with wave.open(str(MODEL / "test_wavs/zh.wav")) as sample:
        assert sample.getsampwidth() == 2 and sample.getnchannels() == 1
        text = Recognizer().decode(sample.readframes(sample.getnframes()), sample.getframerate())
    assert "早上9点" in text and "下午5点" in text


def test_short_recording_does_not_load_model():
    with pytest.raises(ValueError, match="短"):
        Recognizer().decode(bytes(2000), 16000)


def test_online_failure_uses_windows_speech(monkeypatch):
    async def offline(*args, **kwargs):
        raise OSError("unreachable")

    monkeypatch.setattr("bluefish.audio.online_voice", offline)
    data, source = synthesize("你好，这是离线朗读。", Event())
    assert data.startswith(b"RIFF") and len(data) > 1000
    assert "本机" in source


def test_cancelled_speech_sends_nothing(monkeypatch):
    monkeypatch.setattr("bluefish.audio.online_voice", lambda *a: pytest.fail("sent after stop"))
    stop = Event()
    stop.set()
    assert synthesize("取消", stop) is None

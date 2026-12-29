import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

from pet.chat_reply_voice import clean_for_speech
from pet.tts import edge, sapi
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject, QTimer, QUrl, Signal
from PySide6.QtMultimedia import (
    QAudioFormat,
    QAudioOutput,
    QAudioSource,
    QMediaDevices,
    QMediaPlayer,
)

from .paths import MODEL


class Recognizer:
    engine = None

    def decode(self, pcm: bytes, rate: int, channels=1, sample_format=QAudioFormat.Int16) -> str:
        import numpy as np

        dtype = {
            QAudioFormat.Int16: np.int16, QAudioFormat.Int32: np.int32,
            QAudioFormat.Float: np.float32, QAudioFormat.UInt8: np.uint8,
        }[sample_format]
        samples = np.frombuffer(pcm, dtype=dtype).astype(np.float32)
        if len(samples) < rate * channels * 0.3:
            raise ValueError("录音太短，请按住说完一句话。")
        if dtype != np.float32:
            if dtype == np.uint8:
                samples -= 128
            samples /= float(np.iinfo(dtype).max + 1)
        if channels > 1:
            samples = samples.reshape(-1, channels).mean(axis=1)
        if np.max(np.abs(samples)) < 0.003:
            raise ValueError("没有听到声音，请检查麦克风。")
        if self.engine is None:
            import sherpa_onnx

            self.engine = sherpa_onnx.OfflineRecognizer.from_sense_voice(
                model=str(MODEL / "model.int8.onnx"), tokens=str(MODEL / "tokens.txt"),
                num_threads=2, language="zh", use_itn=True,
            )
        stream = self.engine.create_stream()
        stream.accept_waveform(rate, samples)
        self.engine.decode_stream(stream)
        text = stream.result.text.strip()
        if not text:
            raise ValueError("没听清，再说一遍吧。")
        return text


class Microphone(QObject):
    captured = Signal(bytes, int, int, object)
    failed = Signal(str)

    def __init__(self, parent):
        super().__init__(parent)
        self.source = None
        self.buffer = QBuffer(self)
        self.limit = QTimer(self, singleShot=True, interval=60000)
        self.limit.timeout.connect(self.finish)

    def begin(self):
        device = QMediaDevices.defaultAudioInput()
        if device.isNull():
            self.failed.emit("没有可用的麦克风，仍可打字聊天。")
            return
        fmt = QAudioFormat()
        fmt.setChannelCount(1)
        fmt.setSampleRate(16000)
        fmt.setSampleFormat(QAudioFormat.Int16)
        if not device.isFormatSupported(fmt):
            fmt = device.preferredFormat()
        self.buffer.open(QIODevice.WriteOnly | QIODevice.Truncate)
        self.source = QAudioSource(device, fmt, self)
        self.source.start(self.buffer)
        if self.source.error().value:
            self.cancel()
            self.failed.emit("麦克风无法打开，请检查 Windows 麦克风权限。")
            return
        self.limit.start()

    def cancel(self, *, capture=False):
        self.limit.stop()
        if self.source:
            self.source.stop()
            self.source.deleteLater()
            self.source = None
        pcm = bytes(self.buffer.data()) if capture else None
        self.buffer.close()
        self.buffer.setData(QByteArray())
        return pcm

    def finish(self):
        if not self.source:
            return
        fmt = self.source.format()
        pcm = self.cancel(capture=True)
        self.captured.emit(pcm, fmt.sampleRate(), fmt.channelCount(), fmt.sampleFormat())


async def online_voice(text: str) -> bytes:
    import edge_tts

    voice = edge_tts.Communicate(text, edge.DEFAULT_VOICE, proxy=edge.resolve_proxy())
    audio = bytearray()
    async with asyncio.timeout(10):
        async for chunk in voice.stream():
            if chunk["type"] == "audio":
                audio.extend(chunk["data"])
    if not audio:
        raise OSError("No speech returned")
    return bytes(audio)


def synthesize(text: str, stop: Event):
    from aiohttp import ClientError
    from edge_tts.exceptions import EdgeTTSException

    text = clean_for_speech(text)
    if stop.is_set() or not text:
        return None
    try:
        return asyncio.run(online_voice(text)), "晓晓"
    except (OSError, ClientError, EdgeTTSException, ValueError):
        if stop.is_set():
            return None
        # Only synthesized reply audio goes to SAPI's temporary file, never microphone PCM.
        with TemporaryDirectory() as folder:
            output = Path(folder) / "reply.wav"
            try:
                female = next((name for name, _ in sapi.installed_voices()
                               if "Huihui" in name or "Yaoyao" in name), "")
                sapi.PROVIDER.synth(text, sapi.PROVIDER.plan({"voice": female}), output)
                return output.read_bytes(), "本机语音"
            finally:
                sapi.release_thread_com()


class Speaker(QObject):
    notice = Signal(str)

    def __init__(self, jobs):
        super().__init__(jobs)
        self.jobs = jobs
        self.player = QMediaPlayer(self)
        self.output = QAudioOutput(self)
        self.player.setAudioOutput(self.output)
        self.buffer = QBuffer(self)
        self.preparing = False
        self.player.errorOccurred.connect(lambda *_: self.notice.emit("播放失败，请检查音频设备。"))

    @property
    def active(self):
        return self.preparing or self.player.playbackState() == QMediaPlayer.PlayingState

    def stop(self):
        self.preparing = False
        self.jobs.cancel("voice")
        self.player.stop()
        self.player.setSource(QUrl())
        self.buffer.close()
        self.buffer.setData(QByteArray())

    def speak(self, text, *, rate=1.0):
        self.stop()
        self.preparing = True

        def failed(_):
            self.preparing = False
            self.notice.emit("在线和本机朗读都不可用。")

        self.jobs.run("voice", lambda stop, _: synthesize(text, stop), lambda data: self.play(data, rate),
                      failed)

    def play(self, result, rate=1.0):
        self.preparing = False
        if not result:
            return
        data, source = result
        self.buffer.setData(data)
        self.buffer.open(QIODevice.ReadOnly)
        self.player.setSourceDevice(self.buffer, QUrl("reply.wav" if data.startswith(b"RIFF") else "reply.mp3"))
        self.player.setPlaybackRate(rate)
        self.player.play()
        if source == "本机语音":
            self.notice.emit("在线朗读暂不可用，已切换到本机语音。")

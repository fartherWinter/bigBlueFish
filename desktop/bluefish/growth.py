from dataclasses import dataclass
from datetime import datetime

from PySide6.QtCore import QSettings

from .emotion import Emotion


@dataclass(frozen=True)
class Personality:
    days: int
    closeness: int
    mood: Emotion
    energy: str

    @property
    def stage(self) -> str:
        if self.days >= 7 and self.closeness >= 30:
            return "默契"
        if self.days >= 2 and self.closeness >= 8:
            return "熟悉"
        return "初识"

    def tone(self) -> str:
        style = {
            "初识": "友好自然，不冒昧用亲昵称呼",
            "熟悉": "像熟悉的朋友，偶尔俏皮地接话",
            "默契": "像默契的老友，偶尔自然撒娇，不编造共同经历",
        }[self.stage]
        return (f"你的状态：心情{self.mood.label}，精力{self.energy}。{style}。"
                "只影响闲聊语气，不报状态或分数；认真提问和倾诉时以对方的需要为先。")

    def idle_action(self) -> str:
        if self.energy == "偏低":
            return Emotion.SLEEPY.action
        if self.mood in (Emotion.HAPPY, Emotion.RELAXED) or self.stage == "默契":
            return Emotion.RELAXED.action
        return Emotion.NORMAL.action


class Growth:
    """Count days with real exchanges, never absences or unsolicited greetings."""

    def __init__(self, settings: QSettings):
        self.settings = settings

    def state(self, now: datetime) -> Personality:
        last = self.settings.value("growth/last", 0, float)
        mood = Emotion.NORMAL
        if 0 <= now.timestamp() - last < 7200:
            mood = Emotion.__members__.get(self.settings.value("growth/mood"), Emotion.NORMAL)
        if now.hour >= 22 or now.hour < 8 or mood is Emotion.SLEEPY:
            energy = "偏低"
        elif 13 <= now.hour < 15 or mood is Emotion.RELAXED:
            energy = "平稳"
        else:
            energy = "充沛"
        return Personality(self.settings.value("growth/days", 0, int),
                           self.settings.value("growth/closeness", 0, int), mood, energy)

    def record(self, now: datetime, emotion: Emotion) -> int:
        previous = self.state(now)
        last = self.settings.value("growth/last", 0, float)
        new_day = datetime.fromtimestamp(last).date() != now.date()
        days = previous.days + int(new_day)
        self.settings.setValue("growth/days", days)
        self.settings.setValue("growth/closeness", min(100, previous.closeness + (3 if new_day else 1)))
        self.settings.setValue("growth/mood", emotion.name)
        self.settings.setValue("growth/last", now.timestamp())
        return days if new_day and days in (7, 30) else 0

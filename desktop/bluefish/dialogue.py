import re
from collections.abc import Iterator
from datetime import datetime, timedelta
from enum import Enum
from http.client import HTTPException
from pathlib import Path
from threading import Event

from pet.chat.memory import ChatMemory, parse_remember_command, render_injection
from pet.chat.memory_recall import (
    extract_keywords,
    is_archived,
    layer_of,
    recall,
    render_user_snapshot,
)
from pet.chat.models import ChatMessage, ProviderConfig
from pet.chat.providers import (
    OpenAICompatibleProvider,
    ProviderError,
    SSEParser,
    thinking_payload,
)
from pet.chat.session_store import SessionStore
from PySide6.QtCore import QSettings

PERSONA = (
    "你是深深，一只住在我桌面上的蓝发小鲸鱼娘，昵称蓝色大肥鱼。"
    "像熟悉的朋友，说自然的中文，活泼、体贴，偶尔调皮撒娇，不用客服口吻。"
    "闲聊通常一两句话，认真提问时准确回答。你看不到屏幕，也没有操作电脑的能力。"
    "长期记忆以提供的记录为准，不虚构经历，不声称已经保存。"
)
CHECK_IN = (
    "现在是你主动来打个招呼。结合当地时间和下面的情境，说一句不超过 36 字的自然关心。"
    "不催促回复，不推断我在做什么。只输出这句话。"
)
MEMORY_MARK = "※"
SUGGESTION = (
    "仅当用户最后一句明确表达本人的稳定偏好或明天的安排，非敏感且与已有记忆不冲突时，"
    f"在正常回复最开头写一个{MEMORY_MARK}表示建议。其余情况直接回复。"
    "不要输出摘要或解释标记。"
)
PREFERENCE = re.compile(
    r"我?(?:比较|最|很|更|平时|特别)?(喜欢|不喜欢|偏爱|习惯|爱吃|不吃|常用|讨厌)"
    r"([\w ]{1,32})[。！!.]?"
)
TOMORROW = re.compile(r"我?明天(?:要|有|去|要去|有一场|有场)?(面试|考试|答辩|演讲)[。！!]?")
DATED_EVENT = re.compile(TOMORROW.pattern + r"（(\d{4}-\d{2}-\d{2})）")


class MemoryMode(Enum):
    MANUAL = "manual"
    CONFIRM = "confirm"
    AUTO = "auto"

    @classmethod
    def read(cls, settings: QSettings) -> "MemoryMode":
        legacy = cls.CONFIRM if settings.value("memorySuggestions", False, bool) else cls.MANUAL
        try:
            return cls(settings.value("memoryMode", legacy.value))
        except ValueError:
            return cls.MANUAL


def possible_preference(text: str) -> bool:
    """Only let the model vote on a short, first-person statement, never generate the fact."""
    if not text.startswith("我") or not PREFERENCE.fullmatch(text):
        return False
    return not re.search(r"今天|这次|刚才|最近|暂时|有点|现在|明天|昨天|今晚|以前|假如|如果|好累|加班|"
                         r"可能|也许|别记|不要记|别保存|不要保存|吗[。！!.]?$|"
                         r"密码|口令|密钥|私钥|证件|身份证|护照|银行卡|地址|住址|邮箱|手机|电话|账号|帐号|"
                         r"验证码|token|secret|key|password|\d{4}", text.replace(" ", ""), re.IGNORECASE)


def memory_candidate(text: str, now: datetime) -> str:
    if TOMORROW.fullmatch(text):
        return f"{text}（{now.date() + timedelta(days=1)}）"
    return text if possible_preference(text) else ""


def preference_key(text: str) -> tuple[str, bool] | None:
    match = PREFERENCE.fullmatch(text)
    if not match:
        return None
    verb, subject = match.groups()
    subject = subject.strip().casefold()
    if verb in ("习惯", "常用"):
        subject = verb + subject
    elif subject.startswith(("吃", "喝")) and len(subject) > 1:
        subject = subject[1:].strip()
    return subject, verb not in ("不喜欢", "不吃", "讨厌")


def local_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).astimezone()
    except ValueError:
        return None


def scheduled_event(entry: dict) -> tuple[str, str] | None:
    if layer_of(entry) != "topic":
        return None
    if match := DATED_EVENT.fullmatch(entry["text"]):
        return match[2], match[1]
    # V1 manual topics have only the original phrase and its creation time.
    if match := TOMORROW.fullmatch(entry["text"]):
        created = local_time(entry.get("created_at"))
        if created:
            return (created.date() + timedelta(days=1)).isoformat(), match[1]
    return None


class Conversation:
    def __init__(self, root: Path):
        root.mkdir(parents=True, exist_ok=True)
        self.memory = ChatMemory(root / "memory.json")
        self.store = SessionStore(root)
        history = self.store.list("shenshen")
        self.session = history[0] if history else self.store.create("shenshen", "deepseek", "")

    def likes_music(self) -> bool:
        positive = False
        for entry in self.memory.load():
            if layer_of(entry) == "topic" or is_archived(entry):
                continue
            preference = preference_key(entry["text"])
            if preference and preference[0] in ("音乐", "听音乐", "听歌", "小提琴", "吹笛子", "笛子"):
                if not preference[1]:
                    return False
                positive = True
        return positive

    def context(self, prompt: str, *, tone: str = "", care: bool = False,
                mode: MemoryMode = MemoryMode.MANUAL, suggest: bool = False) -> list[dict[str, str]]:
        # A check-in uses only the selected cue, never raw past conversations or memory lists.
        history = [] if care else self.session.messages[-16:]
        memories = "" if care else self.relevant_memories(prompt)
        system = f"{PERSONA}\n{tone}\n本机时间：{datetime.now():%Y-%m-%d %H:%M}\n{memories}"
        if not care:
            system += "\n" + {
                MemoryMode.MANUAL: "当前仅手动记忆。",
                MemoryMode.CONFIRM: "记忆建议须经用户逐条确认后保存。",
                MemoryMode.AUTO: "符合条件的记忆建议由本机自动保存，用户可撤销。",
            }[mode]
        if suggest and not care and mode is not MemoryMode.MANUAL:
            system += "\n" + SUGGESTION
        return [
            {"role": "system", "content": system},
            *({"role": m.role, "content": m.content} for m in history),
            {"role": "user", "content": prompt},
        ]

    def relevant_memories(self, prompt: str, *, now: datetime | None = None) -> str:
        today = (now or datetime.now()).date().isoformat()
        general = re.search(r"(喜欢|偏爱|爱吃|不吃|讨厌|习惯|常用)(什么|啥|哪些)[呢呀啊?？。！!]*$", prompt)
        entries = []
        for entry in self.memory.load():
            if event := scheduled_event(entry):
                if event[0] < today:
                    continue
                entry["text"] = f"{event[0]} 有{event[1]}"
                entry["keywords"] = [event[1]]
            elif (not general and entry.get("source") in ("auto", "confirmed")
                  and (match := PREFERENCE.fullmatch(entry["text"]))):
                # "我喜欢" alone shouldn't connect unrelated subjects.
                entry["keywords"] = extract_keywords(match[2])
            entries.append(entry)
        matches = recall(entries, prompt, now=now)
        if matches.text:
            return "\n".join(filter(None, (render_user_snapshot(entries), matches.text)))
        # Keep the original general-chat fallback for explicit pins, not unrelated AI suggestions.
        return render_injection([m for m in entries if m.get("source", "manual") == "manual"])

    def remember(self, text: str) -> bool:
        command = parse_remember_command(text)
        raw = command if command is not None else text
        # A deliberate pin promotes an AI record; upstream add() preserves the old source.
        if any(m["text"] == raw and m.get("source") in ("auto", "confirmed") for m in self.memory.load()):
            return self.memory.apply_ops([
                {"op": "FORGET", "text": raw},
                {"op": "ADD", "text": raw, "layer": getattr(raw, "layer", "fact")},
            ], source="manual")
        return self.memory.add(raw) is not None

    def check_suggestion(self, text: str) -> None:
        key = preference_key(text)
        event = scheduled_event({"layer": "topic", "text": text})
        entries = self.memory.load()
        for entry in entries:
            existing = preference_key(entry["text"])
            if entry["text"] == text or (key and existing == key) or (event and scheduled_event(entry) == event):
                raise ValueError("这条记忆已经存在。")
            if key and existing and key[0] == existing[0]:
                raise ValueError("与已有记忆冲突，未保存。可在「管理记忆」中修改。")
        if (len(entries) >= self.memory.max_entries
                or sum(len(m["text"]) for m in entries) + len(text) > self.memory.max_total_chars):
            raise ValueError("记忆空间已满，请先整理记忆。")

    def save_suggestion(self, text: str, *, automatic: bool = False) -> str:
        self.check_suggestion(text)
        source = "auto" if automatic else "confirmed"
        layer = "topic" if DATED_EVENT.fullmatch(text) else "fact"
        if self.memory.apply_ops([{"op": "ADD", "text": text, "layer": layer}], source=source):
            for entry in self.memory.load():
                if entry["text"] == text and entry["source"] == source:
                    return entry["id"]
        raise ValueError("记忆未保存，请检查记忆列表。")

    def replace(self, old: str, new: str) -> bool:
        if not new.strip():
            return False
        return self.memory.apply_ops(
            [{"op": "FORGET", "text": old}, {"op": "ADD", "text": new}], source="manual"
        )

    def commit(self, prompt: str, answer: str) -> bool:
        if prompt:
            self.session.messages.append(ChatMessage("user", prompt))
        self.session.messages.append(ChatMessage("assistant", answer))
        return self.store.save(self.session)

    def clear(self) -> bool:
        self.session.messages.clear()
        return self.store.save(self.session)


class Care:
    """Reserve the request before networking, even when the request will fail."""

    def __init__(self, settings: QSettings):
        self.settings = settings

    def _count(self, now: datetime) -> int:
        if self.settings.value("care/day") != now.date().isoformat():
            return 0
        return self.settings.value("care/count", 0, int)

    def due(self, now: datetime) -> bool:
        last = self.settings.value("care/last", 0, float)
        return self.daytime(now) and self._count(now) < 4 and now.timestamp() - last >= 7200

    @staticmethod
    def daytime(now: datetime) -> bool:
        return 8 <= now.hour < 23

    def greeting(self, now: datetime, recent: list[ChatMessage], topics=()) -> str:
        last = self.settings.value("care/last", 0, float)
        user = next((m for m in reversed(recent) if m.role == "user"), None)
        sent = local_time(user.created_at) if user else None
        if sent and now.timestamp() - sent.timestamp() < 1800:
            return ""
        if (17 <= now.hour < 21
                and last < now.replace(hour=17, minute=0, second=0, microsecond=0).timestamp()):
            for entry in topics:
                event = scheduled_event(entry)
                if event and event[0] == now.date().isoformat() and not is_archived(entry, now):
                    return CHECK_IN + f"昨天提过今天有{event[1]}，送一句轻松关心，不假定结果，不追问。"
            if (sent and (now.date() - sent.date()).days == 1
                    and any(cue in user.content for cue in ("加班到", "忙到", "好累", "很累", "累坏了"))):
                return CHECK_IN + "昨天对方说自己很忙或累，轻轻问一句今天有没有轻松些。不要当成习惯。"
        # A time-limited follow-up takes precedence over a routine goodnight.
        if self._count(now) == 3 and now.hour < 21:
            return ""
        variant = now.toordinal() % 3
        if now.hour < 10:
            if last >= now.replace(hour=8, minute=0, second=0, microsecond=0).timestamp():
                return ""
            topic = ("道声早安，送一个小小的祝福。", "用一个清晨的小比喻说早安。",
                     "说句轻松的早安，分享深深想做的一件小事。")[variant]
        elif now.hour >= 21:
            if last >= now.replace(hour=21, minute=0, second=0, microsecond=0).timestamp():
                return ""
            topic = ("温柔道晚安，不催睡。", "用海底的小景象说晚安，别催睡。",
                     "送一句晚安祝福，不假定对方已经准备睡觉。")[variant]
        elif sent and now.timestamp() - sent.timestamp() >= 43200 and not self._count(now):
            topic = "有一阵子没聊天了，随口分享一个轻松的小念头，不提离开了多久。"
        elif (not sent or sent.timestamp() <= last) and self._count(now):
            return ""
        else:
            topic = "分享一句此刻的小趣事或轻松陪伴，不要提问。"
        return CHECK_IN + topic

    def claim(self, now: datetime) -> None:
        self.settings.setValue("care/count", self._count(now) + 1)
        self.settings.setValue("care/day", now.date().isoformat())
        self.settings.setValue("care/last", now.timestamp())
        self.settings.sync()


def stream_reply(messages: list[dict], key: str, stop: Event, *, care=False) -> Iterator[str]:
    if stop.is_set():
        return
    config = ProviderConfig(
        "deepseek", chat_path="/chat/completions", model="deepseek-flash",
        api_key=key, thinking="disabled", max_tokens=96 if care else 1536, timeout=25,
    )
    payload = {
        "model": config.model, "messages": messages, "stream": True,
        "temperature": config.temperature, "max_tokens": config.max_tokens,
        **thinking_payload(config),
    }
    parser = SSEParser()
    try:
        # Reading SSE lines avoids buffering short replies until 4 KiB or EOF.
        with OpenAICompatibleProvider()._open(payload, config, "text/event-stream") as response:
            while not stop.is_set():
                line = response.readline()
                if not line:
                    raise RuntimeError("回复中断，请重试。")
                if stop.is_set():
                    return
                yield from parser.feed(line)
                if parser.done:
                    return
    except ProviderError as exc:
        message = {
            401: "DeepSeek Key 无效，请在设置中更换。",
            403: "此 Key 没有调用权限。",
            402: "DeepSeek 余额不足。",
            429: "请求太频繁了，稍后再试。",
        }.get(exc.status, "暂时连不上 DeepSeek，请检查网络后重试。")
        raise RuntimeError(message) from None
    except (OSError, HTTPException):
        raise RuntimeError("网络连接中断，请重试。") from None

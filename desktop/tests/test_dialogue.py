from datetime import datetime, timedelta
from threading import Event
from urllib.error import HTTPError

import pytest
from pet.chat.models import ChatMessage
from PySide6.QtCore import QSettings

from bluefish.dialogue import (
    Care,
    Conversation,
    MemoryMode,
    memory_candidate,
    possible_preference,
    stream_reply,
)
from bluefish.emotion import Emotion, reply_emotion
from bluefish.growth import Growth


def test_explicit_memory_and_round_trip(tmp_path):
    chat = Conversation(tmp_path)
    chat.commit("你好", "在呢！")
    assert not chat.memory.load()
    assert chat.remember("记住：我喜欢蓝色")
    assert chat.remember("记住:我喜欢蓝色")
    assert len(chat.memory.load()) == 1
    assert chat.store.flush()
    chat = Conversation(tmp_path)
    context = chat.context("我喜欢什么？")
    assert "我喜欢蓝色" in context[0]["content"]
    assert [m["content"] for m in context[1:]] == ["你好", "在呢！", "我喜欢什么？"]
    assert chat.replace("我喜欢蓝色", "我喜欢紫色")
    assert "我喜欢蓝色" not in chat.context("你好")[0]["content"]
    assert "我喜欢紫色" in chat.context("你好")[0]["content"]
    assert chat.memory.remove(chat.memory.load()[0]["id"])
    assert "紫色" not in chat.context("你好")[0]["content"]
    assert chat.clear()
    assert chat.store.flush()
    assert not Conversation(tmp_path).session.messages


def test_recall_prefers_matching_memories_across_restart(tmp_path):
    chat = Conversation(tmp_path)
    assert chat.remember("记住偏好：叫我小陈")
    assert chat.remember("记住：火锅不要香菜")
    assert chat.remember("记住：周五游泳")
    assert chat.store.flush()
    chat = Conversation(tmp_path)
    prompt = "今晚吃火锅怎么样"
    system = chat.context(prompt)[0]["content"]
    assert "叫我小陈" in system and "火锅不要香菜" in system
    assert "周五游泳" not in system
    entry = next(m for m in chat.memory.load() if "火锅" in m["text"])
    assert chat.memory.remove(entry["id"])
    assert "不要香菜" not in chat.context(prompt)[0]["content"]


@pytest.mark.parametrize("text", [
    "今天加班到十一点，好累", "我喜欢今天的晚霞", "我喜欢蓝色吗？", "她喜欢火锅",
    "我喜欢研究密码", "我常用的手机号", "我常用的身份证", "我常用的 API Key", "我喜欢看书\n其他信息",
    "我喜欢今晚的电影", "我喜欢这个吗", "我常用123 456", "我喜欢火锅但别记住",
])
def test_no_memory_vote_on_sensitive_temporary_or_ambiguous_input(text):
    assert not possible_preference(text)


def test_confirmed_memory_survives_restart_without_evicting_manual_entries(tmp_path):
    chat = Conversation(tmp_path)
    assert chat.remember("记住：我喜欢蓝色")
    ident = chat.save_suggestion("我喜欢火锅")
    assert chat.store.flush()
    chat = Conversation(tmp_path)
    assert "我喜欢火锅" in chat.context("火锅吃什么好")[0]["content"]
    assert "我喜欢火锅" not in chat.context("散步去吗")[0]["content"]
    with pytest.raises(ValueError, match="已经存在"):
        chat.save_suggestion("我喜欢蓝色")
    chat.memory.max_entries = 2
    with pytest.raises(ValueError, match="已满"):
        chat.save_suggestion("我喜欢阅读")
    assert chat.clear()
    assert chat.memory.remove(ident)
    assert "我喜欢火锅" not in chat.context("火锅吃什么好")[0]["content"]
    assert [m["text"] for m in chat.memory.load()] == ["我喜欢蓝色"]
    assert chat.store.flush()


def test_memory_mode_preserves_legacy_choice_and_defaults_to_manual(tmp_path):
    settings = QSettings(str(tmp_path / "local.ini"), QSettings.IniFormat)
    assert MemoryMode.read(settings) is MemoryMode.MANUAL
    settings.setValue("memorySuggestions", True)
    assert MemoryMode.read(settings) is MemoryMode.CONFIRM
    settings.setValue("memoryMode", "manual")
    assert MemoryMode.read(settings) is MemoryMode.MANUAL
    settings.setValue("memoryMode", "unknown")
    assert MemoryMode.read(settings) is MemoryMode.MANUAL


def test_auto_memory_recall_deletion_and_manual_pin(tmp_path):
    chat = Conversation(tmp_path)
    ident = chat.save_suggestion("我喜欢火锅！", automatic=True)
    assert chat.store.flush()
    chat = Conversation(tmp_path)
    assert "我喜欢火锅！" in chat.context("火锅吃什么好")[0]["content"]
    assert "我喜欢火锅！" in chat.context("我喜欢什么？")[0]["content"]
    assert "我喜欢火锅！" not in chat.context("我喜欢学习 Python")[0]["content"]
    assert "我喜欢火锅！" not in chat.context("我喜欢什么电影？")[0]["content"]
    assert "我喜欢火锅！" not in chat.context("散步去吗")[0]["content"]
    assert chat.memory.remove(ident)
    assert "我喜欢火锅！" not in chat.context("火锅吃什么好")[0]["content"]
    auto_id = chat.save_suggestion("我喜欢蓝色", automatic=True)
    assert chat.remember("记住偏好：我喜欢蓝色")
    assert chat.memory.remove(auto_id)
    entry, = chat.memory.load()
    assert (entry["source"], entry["layer"]) == ("manual", "user")


def test_auto_memory_does_not_overwrite_manual_preferences_or_exceed_budget(tmp_path):
    chat = Conversation(tmp_path)
    assert chat.remember("记住偏好：我喜欢火锅。")
    original = chat.memory.load()
    with pytest.raises(ValueError, match="已经存在"):
        chat.save_suggestion("我最爱吃火锅", automatic=True)
    with pytest.raises(ValueError, match="冲突"):
        chat.save_suggestion("我不喜欢吃火锅", automatic=True)
    chat.memory.max_total_chars = 8
    with pytest.raises(ValueError, match="已满"):
        chat.save_suggestion("我喜欢蓝色", automatic=True)
    assert chat.memory.load() == original


def test_care_daily_cap_and_quiet_hours_survive_restart(tmp_path):
    def care():
        return Care(QSettings(str(tmp_path / "local.ini"), QSettings.IniFormat))

    now = datetime(2026, 12, 17, 8)
    assert not care().due(now - timedelta(seconds=1))
    for hour in [8, 10, 12, 14]:
        t = now.replace(hour=hour)
        assert care().due(t)
        care().claim(t)
        assert not care().due(t + timedelta(minutes=119))
    assert not care().due(now.replace(hour=18))
    assert not care().due(now.replace(hour=23) + timedelta(days=1))
    assert care().due(now + timedelta(days=1))


def test_greetings_use_only_a_fresh_user_cue_once(tmp_path):
    care = Care(QSettings(str(tmp_path / "local.ini"), QSettings.IniFormat))
    now = datetime(2026, 12, 17, 18)
    yesterday = (now - timedelta(days=1)).replace(hour=23).astimezone().isoformat()
    message = ChatMessage("user", "今天加班到十一点，好累", yesterday)
    assert "早安" in care.greeting(now.replace(hour=8), [])
    assert "晚安" in care.greeting(now.replace(hour=22), [])
    assert "昨天" not in care.greeting(now, [ChatMessage("assistant", "好累", yesterday)])
    assert "昨天" not in care.greeting(now + timedelta(days=1), [message])
    assert "昨天" in care.greeting(now, [message])
    care.claim(now)
    assert not care.greeting(now + timedelta(hours=2), [message])
    assert not care.greeting(now, [ChatMessage("user", "刚聊过", now.isoformat())])
    chat = Conversation(tmp_path)
    chat.remember("记住：私人偏好")
    chat.commit("我的私事", "只在聊天里说")
    prompt = care.greeting(now.replace(hour=22), [])
    context = chat.context(prompt, care=True)
    assert len(context) == 2 and "私人偏好" not in context[0]["content"]
    assert chat.store.flush()


def test_deleted_archived_and_expired_event_cannot_trigger_followup(tmp_path):
    chat = Conversation(tmp_path)
    care = Care(QSettings(str(tmp_path / "local.ini"), QSettings.IniFormat))
    assert chat.remember("记住话题：明天面试")
    entry = chat.memory.load()[0]
    tomorrow = (datetime.now() + timedelta(days=1)).replace(hour=18)
    assert "面试" in care.greeting(tomorrow, [], chat.memory.load())
    assert "面试" not in care.greeting(tomorrow + timedelta(days=1), [], chat.memory.load())
    assert chat.memory.set_archived(entry["id"], True)
    assert "面试" not in care.greeting(tomorrow, [], chat.memory.load())
    assert chat.memory.restore_topic(entry["id"])
    assert chat.memory.remove(entry["id"])
    assert "面试" not in care.greeting(tomorrow, [], chat.memory.load())


def test_care_rotates_greetings_and_prioritizes_followup(tmp_path):
    care = Care(QSettings(str(tmp_path / "local.ini"), QSettings.IniFormat))
    now = datetime(2026, 12, 17, 8)
    for hour in (8, 21):
        start = now.replace(hour=hour)
        assert care.greeting(start, []) != care.greeting(start + timedelta(days=1), [])
    care.claim(now)
    assert not care.greeting(now.replace(hour=9), [])
    care.claim(now.replace(hour=11))
    care.claim(now.replace(hour=14))
    entry = {"layer": "topic", "text": "明天面试（2026-12-17）"}
    assert "面试" in care.greeting(now.replace(hour=18), [], [entry])
    care.claim(now.replace(hour=18))
    assert not care.due(now.replace(hour=21))


def test_automatic_event_memory_has_an_explicit_date_and_expires(tmp_path):
    chat = Conversation(tmp_path)
    care = Care(QSettings(str(tmp_path / "local.ini"), QSettings.IniFormat))
    assert memory_candidate("明天考试", datetime(2026, 12, 31, 23, 59)) == "明天考试（2027-01-01）"
    sent = datetime.now()
    due = (sent + timedelta(days=1)).replace(hour=18)
    later = due + timedelta(days=1)
    assert not memory_candidate("同事明天面试", sent)
    assert not memory_candidate("我明天可能有考试", sent)
    candidate = memory_candidate("我明天有一场面试", sent)
    ident = chat.save_suggestion(candidate, automatic=True)
    with pytest.raises(ValueError, match="已经存在"):
        chat.save_suggestion(memory_candidate("明天面试", sent), automatic=True)
    assert chat.store.flush()
    chat = Conversation(tmp_path)
    entries = chat.memory.load()
    assert entries[0]["layer"] == "topic" and entries[0]["source"] == "auto"
    assert "面试" not in care.greeting(due.replace(hour=16), [], entries)
    assert "面试" in care.greeting(due, [], entries)
    assert "面试" not in care.greeting(later, [], entries)
    assert f"{due.date()} 有面试" in chat.relevant_memories("面试", now=due)
    assert not chat.relevant_memories("面试", now=later)
    assert chat.memory.remove(ident)
    assert "面试" not in care.greeting(due, [], chat.memory.load())


def test_growth_tracks_active_days_without_penalizing_time_away(tmp_path):
    path = str(tmp_path / "local.ini")
    settings = QSettings(path, QSettings.IniFormat)
    growth = Growth(settings)
    start = datetime(2026, 12, 17, 9)
    first = growth.state(start)
    assert first.days == 0 and first.stage == "初识"
    growth.record(start, Emotion.HAPPY)
    after = growth.state(start)
    assert after.days == 1 and after.mood is Emotion.HAPPY
    assert after.idle_action() == "悠闲哼歌"
    assert growth.state(start + timedelta(hours=3)).mood is Emotion.NORMAL
    assert growth.state(start.replace(hour=22)).energy == "偏低"
    for day in range(7):
        for minute in range(3):
            growth.record(start + timedelta(days=day, minutes=minute), Emotion.SHY)
        if day == 1:
            assert growth.state(start + timedelta(days=1)).stage == "熟悉"
    settings.sync()
    later = Growth(QSettings(path, QSettings.IniFormat)).state(start + timedelta(days=60))
    assert later.days == 7 and later.stage == "默契"
    assert later.tone() != first.tone()
    assert later.closeness == growth.state(start + timedelta(days=6)).closeness


def test_supportive_or_technical_answers_stay_calm():
    assert reply_emotion("我陪你，好不好？", "我不开心") is Emotion.NORMAL
    assert reply_emotion("好开心这段代码跑通了：```print(1)```") is Emotion.NORMAL
    assert reply_emotion("别担心，明天再庆祝也很好呀。", "太好啦") is Emotion.NORMAL


def test_streaming_and_cancellation(monkeypatch):
    import json
    from io import BytesIO

    def open_request(request, **kwargs):
        payload = json.loads(request.data)
        assert request.full_url == "https://api.deepseek.com/chat/completions"
        assert payload["thinking"] == {"type": "disabled"}
        assert payload["stream"] and payload["model"] == "deepseek-flash"
        return BytesIO('data: {"choices":[{"delta":{"content":"你好"}}]}\n\n'
                       'data: {"choices":[{"delta":{"content":"呀"}}]}\n\ndata: [DONE]\n\n'.encode())

    monkeypatch.setattr("urllib.request.urlopen", open_request)
    stop = Event()
    parts = stream_reply([], "", stop)
    assert next(parts) == "你好"
    stop.set()
    assert list(parts) == []
    assert "".join(stream_reply([], "", Event())) == "你好呀"


def test_incomplete_stream_is_not_committed(monkeypatch):
    from io import BytesIO

    sample = BytesIO('data: {"choices":[{"delta":{"content":"半截"}}]}\n\n'.encode())
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: sample)
    parts = stream_reply([], "", Event())
    assert next(parts) == "半截"
    with pytest.raises(RuntimeError, match="中断"):
        next(parts)
    assert sample.closed


@pytest.mark.parametrize("code, hint", [(401, "Key"), (402, "余额"), (429, "频繁")])
def test_friendly_errors(monkeypatch, code, hint):
    def fail(*args, **kwargs):
        raise HTTPError("", code, "private detail", {}, None)

    monkeypatch.setattr("urllib.request.urlopen", fail)
    with pytest.raises(RuntimeError, match=hint) as exc:
        list(stream_reply([], "", Event()))
    assert "private detail" not in str(exc.value)

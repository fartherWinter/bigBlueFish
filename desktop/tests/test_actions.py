import random
from datetime import datetime

import pytest

from bluefish.actions import (
    ALL_ACTIONS,
    FESTIVALS,
    HOP,
    IDLE,
    MOON,
    ORIGINALS,
    POUT,
    SHOWS,
    SHY,
    SPIN,
    STAR,
    TICKLE,
    WAVE,
    Choreography,
    idle_choices,
)
from bluefish.emotion import Emotion


def test_animation_selection_matches_the_pinned_character():
    shows = [name for group in SHOWS.values() for name in group]
    assert len(ALL_ACTIONS.difference(ORIGINALS, FESTIVALS)) == 100
    assert len(ALL_ACTIONS) == 110
    assert len(FESTIVALS) == 6 and SHOWS["节日奇遇"] == FESTIVALS
    assert len(ORIGINALS) == 4 and SHOWS["深深原创"] == ORIGINALS
    assert len(shows) == len(set(shows)) == 104
    assert not any(name.startswith("余额-") for name in shows)
    for month in range(1, 13):
        for hour in range(24):
            assert set(idle_choices(datetime(2026, month, 1, hour), IDLE)) <= ALL_ACTIONS


def test_idle_follows_the_day_season_and_energy():
    morning = datetime(2026, 12, 17, 9)
    pool = idle_choices(morning, IDLE)
    assert "晨间刷牙" in pool and "吃早餐" in pool and "堆雪人" in pool
    assert "吃午餐" in idle_choices(morning.replace(hour=12), IDLE)
    assert "吃晚餐" in idle_choices(morning.replace(hour=18), IDLE)
    assert "堆雪人" in idle_choices(morning.replace(month=2), IDLE)
    assert "放风筝" in idle_choices(morning.replace(month=3), IDLE)
    assert "被落叶淹没" in idle_choices(morning.replace(month=9), IDLE)
    summer = idle_choices(morning.replace(month=7), IDLE)
    assert "吃西瓜" in summer and "堆雪人" not in summer
    night = idle_choices(morning.replace(hour=23), Emotion.RELAXED.action)
    assert "哈欠连天" in night and "轻快摇摆舞" not in night
    assert set(night).intersection(ORIGINALS) == {"月牙摇篮"}
    assert set(pool).intersection(ORIGINALS) == {"深海跃迁", "接住流星", "心动纸飞机"}
    assert "可爱宅舞" in idle_choices(morning, Emotion.RELAXED.action)
    assert "哈欠连天" in idle_choices(morning, Emotion.SLEEPY.action)


@pytest.mark.parametrize("prompt,answer,action", [
    ("今天吃火锅吧", "好呀！", "涮火锅"),
    ("要不要一起吃火锅", "走吧！", "涮火锅"),
    ("给我变个魔术", "看好啦。", "扑克魔术"),
    ("深深，转个圈", "来啦。", SPIN),
    ("表演三球抛接", "接住啦。", "三球抛接"),
    ("来点音乐吧", "让我拉一段小提琴。", "小提琴演奏"),
    ("深深去潜水吧", "好呀！", "深海跃迁"),
    ("一起许个愿吧", "闭上眼睛。", "接住流星"),
    ("月牙上打个盹吧", "好梦。", "月牙摇篮"),
    ("给我折一架纸飞机", "接好啦。", "心动纸飞机"),
    ("给你拜个年", "谢谢你呀！", "收红包"),
    ("七夕做什么呀", "一起试试看。", "穿针乞巧"),
    ("帮我贴春联吧", "来啦。", "春联贴歪啦"),
    ("提鱼灯给我看看", "走吧！", "年年有鱼"),
    ("一起划龙舟", "好呀！", "龙舟小鼓手"),
    ("玉兔捣药", "看好啦。", "月宫捣药师"),
    ("陪我包饺子", "好啊。", "鱼尾小饺子"),
    ("吃饺子", "好啊。", "吃饺子"),
    ("圣诞袜里有什么", "礼物。", "圣诞袜大冒险"),
    ("不要提鱼灯", "好。", IDLE),
    ("别包饺子", "知道了。", IDLE),
    ("跳起来试试", "看我的！", "原地跳跃抓碎头顶物品"),
    ("我今天好累，游戏输了", "歇一会儿吧。", IDLE),
    ("不要跳起来", "知道啦。", IDLE),
    ("我不想看流星", "那陪你说说话。", IDLE),
    ("今天好累", "给你折一架纸飞机。", IDLE),
    ("我不想吃火锅", "那先不吃火锅啦。", IDLE),
    ("有点委屈", "要我给你跳个舞吗？", IDLE),
    ("一起写代码", "```print('ok')```", IDLE),
])
def test_short_replies_pick_a_relevant_action(prompt, answer, action):
    assert Choreography(ALL_ACTIONS).reply(answer, Emotion.NORMAL, prompt) == action


def test_old_cache_falls_back_to_original_animations():
    previous = Choreography(ALL_ACTIONS.difference(FESTIVALS))
    assert previous.reply("好呀", Emotion.HAPPY, "包饺子") == Emotion.HAPPY.action
    original = {IDLE, Emotion.HAPPY.action, Emotion.THINKING.action, "东张西望"}
    actions = Choreography(original)
    assert actions.reply("好呀", Emotion.HAPPY, "吃火锅") == Emotion.HAPPY.action
    assert actions.reply("好呀", Emotion.HAPPY, "接住流星") == Emotion.HAPPY.action
    assert actions.choose(ORIGINALS) == IDLE
    actions.recent.append(Emotion.THINKING.action)
    assert actions.reply("…", Emotion.THINKING, "") == Emotion.THINKING.action
    assert actions.choose(("扑克魔术", "东张西望")) == "东张西望"


def test_small_pool_uses_least_recently_played_after_repeated_requests():
    actions = Choreography(ALL_ACTIONS)
    actions.recent.extend(["吹笛子", "小提琴演奏", "吹笛子"])
    assert actions.choose(("吹笛子", "小提琴演奏")) == "小提琴演奏"


def test_idle_cooldown_survives_interactions_and_recovers_gradually(monkeypatch):
    monkeypatch.setattr("bluefish.actions.random", random.Random(42))
    monkeypatch.setattr("bluefish.actions.monotonic", lambda: now)
    pool = ("小提琴演奏", "小提琴演奏", "吹笛子")
    for age, low, high in ((119, 0, 0), (180, 180, 320), (300, 420, 580)):
        repeats = 0
        for _ in range(1000):
            now = 0
            actions = Choreography(ALL_ACTIONS)
            assert actions.choose_idle(("小提琴演奏",)) == "小提琴演奏"
            actions.recent.extend((WAVE, SHY, HOP, TICKLE, POUT))
            now += age
            repeats += actions.choose_idle(pool) == "小提琴演奏"
        assert low <= repeats <= high


def test_idle_exhaustion_waits_for_available_clip(monkeypatch):
    now = 0
    monkeypatch.setattr("bluefish.actions.monotonic", lambda: now)
    actions = Choreography({IDLE, "东张西望"})
    night = idle_choices(datetime(2026, 12, 18, 23), IDLE)
    assert actions.choose_idle(night) == "东张西望"
    now += 60
    assert actions.choose_idle(night) == IDLE
    now += 70
    assert actions.choose_idle(night) == "东张西望"


def test_touch_changes_with_region_timing_and_reassurance(monkeypatch):
    now = 0.0
    monkeypatch.setattr("bluefish.actions.monotonic", lambda: now)
    actions = Choreography(ALL_ACTIONS)
    assert actions.touch(True) == WAVE
    now += 10.5
    assert actions.touch(True) == SHY
    assert actions.touch(True) == "凭空生花"
    assert actions.touch(False) == TICKLE
    assert actions.touch(True) == WAVE
    assert [actions.touch(False) for _ in range(3)] == [TICKLE, SPIN, POUT]
    assert actions.touch(True) == SHY
    now += 12.1
    assert actions.touch(True) == WAVE


@pytest.mark.parametrize("mood,action", [
    (Emotion.HAPPY, STAR), (Emotion.SHY, "凭空生花"), (Emotion.SLEEPY, MOON),
    (Emotion.POUT, SHY), (Emotion.RELAXED, "悠闲哼歌"),
])
def test_first_pat_picks_up_recent_tone(mood, action):
    actions = Choreography(ALL_ACTIONS)
    actions.reset_touch(mood)
    assert actions.touch(True) == action
    actions.reset_touch()
    assert actions.touch(True) == WAVE


def test_low_energy_and_partial_cache():
    actions = Choreography(ALL_ACTIONS)
    assert [actions.touch(True, Emotion.SLEEPY.action) for _ in range(3)] == ["超大伸懒腰", SHY, MOON]
    old = Choreography({IDLE, HOP})
    assert [old.touch(head) for head in (True, True, True, False, False, False)] == [HOP] * 6
    assert Choreography({IDLE}).touch(True) == IDLE


def test_idle_distinguishes_work_play_and_holidays():
    work = datetime(2026, 12, 18, 10)
    assert "写代码" in idle_choices(work, IDLE)
    weekend = idle_choices(work.replace(day=19), IDLE)
    assert "写代码" not in weekend and "蓝鲸现世" in weekend
    assert "装点圣诞树" not in weekend
    assert "装点圣诞树" in idle_choices(work.replace(day=24), IDLE)
    for day in (23, 24, 25, 26):
        expected = {"圣诞袜大冒险"} if day in (24, 25) else set()
        assert set(idle_choices(work.replace(day=day), IDLE)).intersection(FESTIVALS) == expected
        assert not set(idle_choices(work.replace(day=day, hour=23), IDLE)).intersection(FESTIVALS)
    assert "放烟花" not in idle_choices(work.replace(day=31, hour=23), IDLE)

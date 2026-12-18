"""Choreography for the pinned Shenshen animation pack."""

import random
from collections import deque
from datetime import datetime
from time import monotonic

from .emotion import Emotion, stay_calm

IDLE = Emotion.NORMAL.action
THINK = Emotion.THINKING.action
SLEEP = "原地小憩沉眠"
DRAG = "被鼠标拖拽悬空反馈"
LAND = "原地重力下蹲压缩"
MOVES = ("漂浮踏步", "左转奔跑", "螃蟹走路")
_IDLE_COOLDOWN = 120
_IDLE_RECOVERY = 180
SPIN = "小幅度原地360度旋转展示"
CLICKS = ("点击回应-元气挥手", "点击回应-开心跃动", "点击回应-挠痒咯咯笑", "点击回应-害羞惊讶", "点击回应-傲娇生气")
WAVE, HOP, TICKLE, SHY, POUT = CLICKS
DIVE = "深海跃迁"
STAR = "接住流星"
MOON = "月牙摇篮"
PLANE = "心动纸飞机"
ORIGINALS = (DIVE, STAR, MOON, PLANE)
COUPLETS = "春联贴歪啦"
LANTERN = "年年有鱼"
DRAGON = "龙舟小鼓手"
RABBIT = "月宫捣药师"
DUMPLING = "鱼尾小饺子"
STOCKING = "圣诞袜大冒险"
FESTIVALS = (COUPLETS, LANTERN, DRAGON, RABBIT, DUMPLING, STOCKING)
LOOK = "东张西望"
SNACK = "大口吃零食"
CAUGHT = "偷吃零食被抓住"
STILL = (LOOK, "原地专心玩魔方", "照镜子")

# Zero-based lead-ins for gestures only. Menu and dialogue clips play in full.
GESTURE_START = {
    DRAG: 23, LAND: 57, WAVE: 51, HOP: 55, TICKLE: 57, SHY: 18, POUT: 26,
    "被吓一跳": 32, SPIN: 24, "女仆屈膝礼仪": 48, "凭空生花": 29,
    "鲸鱼吐泡泡特效": 33, "原地敲击桌面互动": 11, "超大伸懒腰": 17,
}

SHOWS = {
    "深深原创": ORIGINALS,
    "节日奇遇": FESTIVALS,
    "打个招呼": (*CLICKS, "女仆屈膝礼仪", "原地敲击桌面互动", "用鲸鱼尾巴拍打地面", "被吓一跳"),
    "音乐与舞蹈": ("悠闲哼歌", "小提琴演奏", "吹笛子", "轻快摇摆舞", "可爱宅舞", "优雅女仆舞", SPIN),
    "魔术与惊喜": ("扑克魔术", "凭空生花", "鲸鱼吐泡泡特效", "蓝鲸现世", "变鸽子", "动物环绕",
                  "蝴蝶蜜蜂环绕头顶开花", "整体换装试色", "原地跳跃抓碎头顶物品"),
    "日常小事": ("东张西望", "超大伸懒腰", "哈欠连天", "打瞌睡被惊醒", "晨间刷牙", "照镜子", "撸猫",
                LAND, "碎碎念-发呆碎碎念", "碎碎念-对屏碎碎念", "碎碎念-擦桌碎碎念"),
    "一起玩": ("原地专心玩魔方", "下五子棋", "三球抛接", "吹气球", "抽陀螺", "骑木马", "荡秋千",
              "踢毽子", "原地蹲下玩玩具汽车", "玩游戏气急败坏", "玩水枪"),
    "陪你工作": ("写代码", "轻快记录", THINK, "深度思考碎碎念", "工作状态-忙碌点按", "工作状态-清点归档",
                "工作状态-原地踱步张望", "工作状态-垂头叹气冒汗", "工作状态-雀跃庆祝", "吃Token"),
    "开饭啦": ("吃早餐", "吃午餐", "吃晚餐", "是啊，吃什么", "涮火锅", "吃饺子", "吃白饭",
              "吃大闸蟹", "吃长寿面", "大口吃零食", "偷吃零食被抓住"),
    "甜点与小吃": ("吃冰淇淋融化", "吃西瓜", "吃糖葫芦", "吃汤圆", "吃粽子", "吃年糕", "吃青团",
                  "吃腊八粥", "吃重阳糕", "中秋赏月吃月饼"),
    "四季时光": ("放风筝", "摇扇纳凉", "被落叶淹没", "堆雪人", "放河灯", "放孔明灯", "穿针乞巧", "插茱萸赏菊"),
    "节日庆典": ("拆礼物", "装点圣诞树", "萌化小幽灵", "讨糖南瓜灯", "放烟花", "收红包", "写福字", "舞狮头"),
}
ALL_ACTIONS = {IDLE, SLEEP, DRAG, *MOVES, *(name for group in SHOWS.values() for name in group)}
STAGE_SHOWS = {*ORIGINALS, *FESTIVALS, *SHOWS["音乐与舞蹈"], *SHOWS["魔术与惊喜"]}

_QUIET = ("东张西望", "照镜子", "悠闲哼歌", "原地专心玩魔方", "撸猫", "碎碎念-发呆碎碎念")
_DAY = ("三球抛接", "下五子棋", "吹气球", "轻快记录", "小提琴演奏", "吹笛子", "骑木马", "荡秋千",
        "原地蹲下玩玩具汽车", "轻快摇摆舞", "鲸鱼吐泡泡特效", "扑克魔术", "女仆屈膝礼仪", SPIN,
        "抽陀螺", "踢毽子", "玩水枪", "碎碎念-擦桌碎碎念", DIVE, STAR, PLANE)
_SEASONS = (
    ("堆雪人", "吃糖葫芦", "涮火锅", "吃汤圆", "吃年糕", "吃腊八粥"),
    ("放风筝", "凭空生花", "蝴蝶蜜蜂环绕头顶开花", "吃青团"),
    ("摇扇纳凉", "吃西瓜", "吃冰淇淋融化", "吃粽子", "放河灯"),
    ("被落叶淹没", "插茱萸赏菊", "吃重阳糕", "吃大闸蟹", "中秋赏月吃月饼"),
)
_HOLIDAYS = {
    (1, 1): ("放烟花", "拆礼物"),
    (10, 31): ("萌化小幽灵", "讨糖南瓜灯"),
    (12, 24): ("装点圣诞树", "拆礼物", STOCKING),
    (12, 25): ("装点圣诞树", "拆礼物", STOCKING),
    (12, 31): ("放烟花", "放孔明灯"),
}


def idle_choices(now: datetime, preference: str) -> tuple[str, ...]:
    hour = now.hour
    if hour >= 22 or hour < 7 or preference == Emotion.SLEEPY.action:
        return (*_QUIET, "哈欠连天", "打瞌睡被惊醒", "超大伸懒腰", MOON)
    choices = _QUIET + _DAY + _SEASONS[(now.month % 12) // 3]
    choices += _HOLIDAYS.get((now.month, now.day), ())
    if now.weekday() < 5 and 9 <= hour < 18 and hour != 12:
        choices += ("写代码", "工作状态-忙碌点按", "工作状态-清点归档", "工作状态-原地踱步张望", "吃Token")
    elif hour >= 19 or now.weekday() >= 5:
        choices += ("变鸽子", "动物环绕", "整体换装试色", "蓝鲸现世", "可爱宅舞", "优雅女仆舞")
    if hour < 10:
        choices += ("晨间刷牙", "吃早餐", "超大伸懒腰")
    elif 11 <= hour < 14:
        choices += ("吃午餐", "吃饺子", "是啊，吃什么", "吃白饭")
    elif 15 <= hour < 17:
        choices += (SNACK,)
    elif 17 <= hour < 20:
        choices += ("吃晚餐", "是啊，吃什么")
    if preference == Emotion.RELAXED.action:
        choices += SHOWS["音乐与舞蹈"]
    return choices


_CUES = (
    (("贴春联", "贴对联"), COUPLETS), (("提鱼灯", "舞鱼灯"), LANTERN),
    (("划龙舟", "赛龙舟", "敲龙舟鼓"), DRAGON), (("玉兔捣药", "月宫捣药"), RABBIT),
    (("包饺子", "捏饺子"), DUMPLING), (("圣诞袜",), STOCKING),
    (("潜水", "跃出水面"), DIVE), (("流星", "许个愿", "许愿"), STAR),
    (("月牙", "摇篮"), MOON), (("纸飞机", "折飞机"), PLANE),
    (("小提琴",), "小提琴演奏"), (("吹笛", "笛子"), "吹笛子"), (("宅舞",), "可爱宅舞"),
    (("女仆舞",), "优雅女仆舞"), (("跳舞", "跳个舞", "摇摆舞"), "轻快摇摆舞"),
    (("转圈", "转个圈"), SPIN), (("魔术",), "扑克魔术"), (("吐泡泡", "吹泡泡"), "鲸鱼吐泡泡特效"),
    (("火锅",), "涮火锅"), (("饺子",), "吃饺子"), (("冰淇淋", "冰激凌"), "吃冰淇淋融化"),
    (("早餐", "早饭"), "吃早餐"), (("午餐", "午饭"), "吃午餐"), (("晚餐", "晚饭"), "吃晚餐"),
    (("堆雪人", "下雪"), "堆雪人"), (("风筝",), "放风筝"), (("魔方",), "原地专心玩魔方"),
    (("伸懒腰", "伸个懒腰"), "超大伸懒腰"), (("早安", "早上好"), "点击回应-元气挥手"),
    (("写代码", "敲代码", "调试代码"), "写代码"), (("庆祝", "成功啦", "完成啦"), "工作状态-雀跃庆祝"),
    (("送你花", "送你一朵花"), "凭空生花"), (("生日快乐", "拆礼物"), "拆礼物"),
    (("拜个年", "拜年", "领红包"), "收红包"), (("写个福字", "写一个福字"), "写福字"),
    (("舞狮", "醒狮"), "舞狮头"), (("七夕", "乞巧"), "穿针乞巧"),
    (("长寿面", "生日面"), "吃长寿面"), (("跳起来", "往上跳"), "原地跳跃抓碎头顶物品"),
    (("游戏输了", "玩游戏输啦"), "玩游戏气急败坏"), (("叹口气", "叹气吧"), "工作状态-垂头叹气冒汗"),
)
_VARIANTS = {
    Emotion.NORMAL: ("东张西望", "轻快记录", "碎碎念-对屏碎碎念"),
    Emotion.HAPPY: ("工作状态-雀跃庆祝", "点击回应-元气挥手", "凭空生花", "点击回应-挠痒咯咯笑", STAR),
    Emotion.SHY: ("女仆屈膝礼仪", "凭空生花", PLANE),
    Emotion.POUT: ("用鲸鱼尾巴拍打地面", "原地敲击桌面互动"),
    Emotion.SLEEPY: ("哈欠连天", "超大伸懒腰", MOON),
    Emotion.RELAXED: ("荡秋千", "吹笛子", "小提琴演奏", DIVE),
    Emotion.THINKING: ("深度思考碎碎念", "工作状态-忙碌点按", "工作状态-原地踱步张望"),
}

_HEAD_GIFTS = ("凭空生花", STAR, "鲸鱼吐泡泡特效", "蝴蝶蜜蜂环绕头顶开花", HOP)
_QUIET_GIFTS = (MOON, "悠闲哼歌", "凭空生花", "鲸鱼吐泡泡特效", "撸猫", "照镜子")
_TEASING = (POUT, "用鲸鱼尾巴拍打地面", "原地敲击桌面互动", "玩水枪", DIVE)
_GREETING_BY_MOOD = {
    Emotion.HAPPY: (STAR, PLANE, HOP),
    Emotion.SHY: ("凭空生花", PLANE),
    Emotion.POUT: (SHY, "女仆屈膝礼仪", "凭空生花"),
    Emotion.SLEEPY: (MOON, "哈欠连天", "超大伸懒腰"),
    Emotion.RELAXED: ("悠闲哼歌", "鲸鱼吐泡泡特效", "荡秋千"),
}


class Choreography:
    def __init__(self, available):
        self.available = available
        self.recent = deque(maxlen=5)
        self.last_idle: dict[str, float] = {}
        self.likes_music = False
        self.reset_touch()

    def reset_touch(self, mood: Emotion = Emotion.NORMAL):
        self.last_head = None
        self.streak = 0
        self.mood = mood
        self.touched_at = monotonic()

    def touch(self, head: bool, preference: str = IDLE) -> str:
        now = monotonic()
        # The longest original clips take about ten seconds to finish.
        if now - self.touched_at > 12:
            self.reset_touch()
        self.streak = self.streak + 1 if head == self.last_head else 1
        self.last_head, self.touched_at = head, now
        mood, self.mood = self.mood, Emotion.NORMAL
        if not head:
            if self.streak == 1:
                pool = (TICKLE, "被吓一跳")
            elif self.streak == 2:
                pool = (SPIN, "被吓一跳", HOP)
            else:
                self.mood = Emotion.POUT
                pool = _TEASING[:2] if self.streak == 3 else _TEASING
        elif self.streak == 1:
            greeting = ("超大伸懒腰", "悠闲哼歌") if preference == Emotion.SLEEPY.action else (WAVE, "女仆屈膝礼仪")
            pool = _GREETING_BY_MOOD.get(mood, greeting)
        elif self.streak == 2:
            pool = (SHY, "凭空生花")
        elif self.streak == 4 and PLANE in self.available and PLANE not in self.recent:
            return PLANE
        else:
            pool = _QUIET_GIFTS if preference == Emotion.SLEEPY.action else _HEAD_GIFTS
        # Keep the signature gesture recognizable, then vary it on repeats.
        if pool[0] in self.available and pool[0] not in self.recent:
            return pool[0]
        name = self.choose(pool)
        if name == IDLE:
            return self.choose((WAVE, SHY, HOP) if head else (TICKLE, HOP, POUT))
        return name

    def choose(self, choices, fallback=IDLE):
        # A V1 cache may only have the original 17 clips.
        pool = [name for name in choices if name in self.available]
        if not pool:
            return fallback
        fresh = [name for name in pool if name not in self.recent]
        if fresh:
            return random.choice(fresh)
        last_played = {name: i for i, name in enumerate(self.recent)}
        return min(pool, key=last_played.get)

    def choose_idle(self, choices, preference: str = IDLE) -> str:
        now = monotonic()
        weights = {}
        for name in dict.fromkeys(choices):
            if name not in self.available:
                continue
            weight = 1.0
            if name in self.last_idle:
                elapsed = now - self.last_idle[name]
                if elapsed <= _IDLE_COOLDOWN:
                    continue
                weight = min(1.0, (elapsed - _IDLE_COOLDOWN) / _IDLE_RECOVERY)
            if preference == Emotion.RELAXED.action and name in SHOWS["音乐与舞蹈"]:
                weight *= 1.5
            if self.likes_music and name in ("小提琴演奏", "吹笛子"):
                weight *= 2.5
            weights[name] = weight
        if not weights:
            return IDLE

        # Touches and dialogue can fill recent without shortening an idle cooldown.
        fresh = [name for name in weights if name not in self.recent]
        if fresh:
            name = random.choices(fresh, weights=[weights[item] for item in fresh])[0]
        else:
            name = self.choose(weights)
        self.last_idle[name] = now
        return name

    def reply(self, text: str, emotion: Emotion, prompt: str) -> str:
        if emotion is not Emotion.THINKING:
            if stay_calm(text, prompt):
                return IDLE
            for line in (prompt, text):
                if len(line) > 60:
                    continue
                line = line.replace("要不要", "").replace("想不想", "")
                if any(word in line for word in ("不要", "不想", "不喜欢", "别再", "别跳", "别吃",
                                                 "别包", "别贴", "别提", "别划", "别捣")):
                    return IDLE
                for group in SHOWS.values():
                    for name in group:
                        if name in line and name in self.available:
                            return name
                for cues, name in _CUES:
                    if any(cue in line for cue in cues):
                        if name in self.available:
                            return name
                        if name in FESTIVALS:
                            break
        if emotion.action not in self.recent:
            return emotion.action
        return self.choose(_VARIANTS[emotion], emotion.action)

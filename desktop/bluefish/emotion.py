from enum import Enum


class Emotion(Enum):
    NORMAL = ("平静", "待机呼吸休闲", "#edf7ff", "#94bde7", "#589de4", 1.0)
    HAPPY = ("开心", "点击回应-开心跃动", "#d9f5ff", "#5db8ee", "#238fdf", 1.06)
    SHY = ("害羞", "点击回应-害羞惊讶", "#ffe7ee", "#eb9db7", "#ed6895", 0.95)
    THINKING = ("思考", "工作状态-思考冒泡", "#edf2ff", "#9aaee3", "#728ed0", 1.0)
    POUT = ("傲娇", "点击回应-傲娇生气", "#ffebe5", "#f3a18b", "#ee7256", 1.02)
    SLEEPY = ("困倦", "打瞌睡被惊醒", "#eee8ff", "#b1a0df", "#8974c4", 0.9)
    RELAXED = ("悠闲", "悠闲哼歌", "#dcf9ef", "#79cdb9", "#229b88", 0.96)

    def __init__(self, label, action, tint, rim, accent, rate):
        self.label = label
        self.action = action
        self.tint = tint
        self.rim = rim
        self.accent = accent
        self.rate = rate


def feeling_tired(prompt: str) -> bool:
    return any(cue in prompt for cue in (
        "今天很累", "今天有点累", "我很累", "好累", "太累了", "累坏了", "累死了", "累瘫了", "精疲力尽",
    )) and not any(cue in prompt for cue in ("不累", "不是很累", "别记", "你累", "你今天", "```"))


def stay_calm(answer: str, prompt: str) -> bool:
    return len(answer) > 120 or "```" in answer or feeling_tired(prompt) or any(word in prompt or word in answer for word in (
        "不开心", "不太开心", "开心不起来", "不高兴", "难过", "好累", "伤心", "委屈",
        "心疼", "焦虑", "辛苦了", "别担心",
    ))


def reply_emotion(answer: str, prompt: str = "") -> Emotion:
    """Read the tone of a short reply locally; factual answers stay neutral."""
    if stay_calm(answer, prompt):
        return Emotion.NORMAL
    if answer.startswith(("哼，", "哼！", "哼～", "哼哼，", "才没有呢")):
        return Emotion.POUT
    for emotion, cues in (
        (Emotion.SHY, ("脸红", "害羞", "别夸", "不好意思啦", "心跳加速")),
        (Emotion.SLEEPY, ("晚安", "好梦", "哈欠", "好困", "困啦", "困了", "呼噜")),
        (Emotion.HAPPY, ("太好啦", "太好了", "太棒", "开心", "哈哈", "恭喜", "好耶", "好厉害", "棒极了")),
        (Emotion.RELAXED, ("哼歌", "哼着歌", "慢悠悠", "悠闲", "放松", "晒太阳", "发会儿呆", "歇一会")),
    ):
        if any(word in answer for word in cues):
            return emotion
    return Emotion.NORMAL

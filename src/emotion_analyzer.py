from __future__ import annotations


ANGER_KEYWORDS = (
    "太差",
    "生气",
    "愤怒",
    "投诉",
    "赔偿",
    " unacceptable",
    "怒っています",
    "最悪",
    "ひどい",
    "クレーム",
    "返金しろ",
    "納得できません",
)

ANXIOUS_KEYWORDS = (
    "催",
    "着急",
    "急ぎ",
    "まだですか",
    "いつ届きますか",
    "早く",
    "間に合いますか",
)

DISAPPOINTED_KEYWORDS = (
    "失望",
    "难过",
    "がっかり",
    "残念",
    "楽しみにしていた",
)


def analyze_emotion(text: str) -> str:
    lowered = text.lower()
    if any(keyword in lowered or keyword in text for keyword in ANGER_KEYWORDS):
        return "愤怒"
    if any(keyword in text for keyword in DISAPPOINTED_KEYWORDS):
        return "失望"
    if any(keyword in text for keyword in ANXIOUS_KEYWORDS):
        return "焦急"
    return "普通"


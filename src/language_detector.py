from __future__ import annotations

import re


HIRAGANA_KATAKANA = re.compile(r"[\u3040-\u30ff]")
COMMON_JA = ("です", "ます", "ください", "いつ", "発送", "注文", "商品", "お願い", "でしょうか")
COMMON_ZH = ("请问", "什么时候", "发货", "物流", "退款", "退货", "怎么", "吗", "我的", "订单")


def detect_language(text: str) -> str:
    if not text.strip():
        return "other"

    ja_score = len(HIRAGANA_KATAKANA.findall(text)) * 2 + sum(2 for token in COMMON_JA if token in text)
    zh_score = sum(2 for token in COMMON_ZH if token in text)

    # CJK text without kana is usually Chinese in this EC support demo unless Japanese markers appear.
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    if cjk_count and ja_score == 0:
        zh_score += cjk_count * 0.2

    if ja_score >= 2 and ja_score >= zh_score:
        return "ja"
    if zh_score > 0:
        return "zh"
    return "other"


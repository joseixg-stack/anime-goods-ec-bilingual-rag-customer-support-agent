from __future__ import annotations


INTENT_KEYWORDS = {
    "预售": ("预售", "预约", "予約", "発売前", "入荷", "什么时候发货", "いつ発送"),
    "物流": ("物流", "国际物流", "配送", "国際配送", "追跡", "届き", "延迟", "遅延"),
    "退换货": ("退货", "换货", "返品", "交換", "损坏", "破损", "不良品", "壊れ", " повреж"),
    "抽赏": ("抽赏", "一番赏", "くじ", "賞", "随机", "ランダム"),
    "特典": ("特典", "赠品", "ノベルティ", "購入特典", "一定赠送"),
    "取消": ("取消", "キャンセル", "cancel", "取り消し"),
    "投诉": ("投诉", "クレーム", "生气", "怒", "最悪", "赔偿"),
}


def classify_intent(text: str) -> str:
    for intent, keywords in INTENT_KEYWORDS.items():
        if any(keyword.lower() in text.lower() for keyword in keywords):
            return intent
    return "其他"


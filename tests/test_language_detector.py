from src.language_detector import detect_language


def test_language_detection() -> None:
    assert detect_language("我的订单什么时候发货？") == "zh"
    assert detect_language("予約商品はいつ発送されますか？") == "ja"
    assert detect_language("Where is my order?") == "other"


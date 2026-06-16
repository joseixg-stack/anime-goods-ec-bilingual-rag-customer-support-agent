from src.emotion_analyzer import analyze_emotion


def test_emotion_detection() -> None:
    assert analyze_emotion("届いた商品が壊れていました。最悪です。") == "愤怒"
    assert analyze_emotion("已经等很久了，麻烦催一下") == "焦急"
    assert analyze_emotion("请问什么时候发货？") == "普通"


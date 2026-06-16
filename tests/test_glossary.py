from src.glossary import Glossary


def test_glossary_mapping() -> None:
    glossary = Glossary()

    assert glossary.map_term("崩坏：星穹铁道") == "崩壊：スターレイル"
    assert "ブローニャ" in glossary.standardize_text("布洛妮娅 特典", target_language="ja")


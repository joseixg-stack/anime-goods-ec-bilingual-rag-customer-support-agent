from pathlib import Path

from src.config import RagConfig
from src.document_loader import load_documents
from src.response_generator import generate_support_response
from src.vector_store import LocalJsonVectorStore, build_vector_index


def _prepare_test_index(tmp_path: Path) -> RagConfig:
    config = RagConfig(min_relevance_score=0.08, top_k=4)
    store = LocalJsonVectorStore(tmp_path / "index", config)
    build_vector_index(Path("sample_knowledge_base"), config=config, store=store)
    return config


def test_knowledge_retrieval_returns_related_chunks(tmp_path: Path) -> None:
    config = _prepare_test_index(tmp_path)
    store = LocalJsonVectorStore(tmp_path / "index", config)
    results = store.search("予約商品はいつ発送されますか？", top_k=3)

    assert results
    assert any("予約" in item.chunk.content or "预售" in item.chunk.content for item in results)


def test_no_grounding_marks_human_review(tmp_path: Path, monkeypatch) -> None:
    config = _prepare_test_index(tmp_path)
    monkeypatch.setattr("src.vector_store.get_vector_store", lambda config=config: LocalJsonVectorStore(tmp_path / "index", config))
    monkeypatch.setattr("src.retriever.get_vector_store", lambda config=config: LocalJsonVectorStore(tmp_path / "index", config))

    result = generate_support_response("会员积分等级怎么升级？", tone_mode="auto", config=config)

    assert result.needs_human_review is True


def test_angry_complaint_switches_to_apology(tmp_path: Path, monkeypatch) -> None:
    config = _prepare_test_index(tmp_path)
    monkeypatch.setattr("src.vector_store.get_vector_store", lambda config=config: LocalJsonVectorStore(tmp_path / "index", config))
    monkeypatch.setattr("src.retriever.get_vector_store", lambda config=config: LocalJsonVectorStore(tmp_path / "index", config))

    result = generate_support_response("商品が壊れていました。最悪です。", tone_mode="auto", config=config)

    assert result.analysis.tone_mode == "apology"
    assert "お詫び申し上げます" in result.final_reply
    assert any(chunk.chunk.source == "return_policy_ja.md" for chunk in result.retrieved_chunks)


def test_bilingual_reply_mode(tmp_path: Path, monkeypatch) -> None:
    config = _prepare_test_index(tmp_path)
    monkeypatch.setattr("src.vector_store.get_vector_store", lambda config=config: LocalJsonVectorStore(tmp_path / "index", config))
    monkeypatch.setattr("src.retriever.get_vector_store", lambda config=config: LocalJsonVectorStore(tmp_path / "index", config))

    result = generate_support_response("请问国际物流多久到？", tone_mode="bilingual", config=config)

    assert result.analysis.tone_mode == "bilingual"
    assert "【中文】" in result.final_reply
    assert "【日本語】" in result.final_reply


def test_documents_are_loaded() -> None:
    chunks = load_documents("sample_knowledge_base")

    assert len(chunks) >= 7
    assert any(chunk.source == "terms_glossary.json" for chunk in chunks)

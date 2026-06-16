from __future__ import annotations

from pathlib import Path

from src.config import DEFAULT_CONFIG, KNOWLEDGE_BASE_DIR, RagConfig
from src.glossary import Glossary
from src.schemas import RetrievedChunk
from src.vector_store import build_vector_index, get_vector_store


def ensure_index(knowledge_dir: str | Path = KNOWLEDGE_BASE_DIR, config: RagConfig = DEFAULT_CONFIG) -> tuple[int, str]:
    store = get_vector_store(config)
    if store.count() == 0:
        return build_vector_index(knowledge_dir, config, store)
    return store.count(), store.backend_name


def retrieve_context(query: str, top_k: int = DEFAULT_CONFIG.top_k, config: RagConfig = DEFAULT_CONFIG) -> list[RetrievedChunk]:
    glossary = Glossary()
    expanded_query = glossary.expand_query(query)
    store = get_vector_store(config)
    return store.search(expanded_query, top_k=top_k)


from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
KNOWLEDGE_BASE_DIR = ROOT_DIR / "sample_knowledge_base"
STORAGE_DIR = ROOT_DIR / "storage"
VECTOR_STORE_DIR = STORAGE_DIR / "vector_store"
CHROMA_DIR = STORAGE_DIR / "chroma"
GLOSSARY_PATH = KNOWLEDGE_BASE_DIR / "terms_glossary.json"


@dataclass(frozen=True)
class RagConfig:
    chunk_size: int = 700
    chunk_overlap: int = 120
    embedding_dim: int = 384
    top_k: int = 4
    min_relevance_score: float = 0.12
    collection_name: str = "anime_goods_support_kb"


DEFAULT_CONFIG = RagConfig()


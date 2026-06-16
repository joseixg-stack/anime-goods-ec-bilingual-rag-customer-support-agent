from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path
from typing import Protocol

from src.config import CHROMA_DIR, DEFAULT_CONFIG, VECTOR_STORE_DIR, RagConfig
from src.document_loader import load_documents
from src.glossary import Glossary
from src.schemas import DocumentChunk, RetrievedChunk


class VectorStore(Protocol):
    backend_name: str

    def reset(self) -> None: ...

    def add_chunks(self, chunks: list[DocumentChunk]) -> None: ...

    def search(self, query: str, top_k: int = 4) -> list[RetrievedChunk]: ...

    def count(self) -> int: ...


class HashingEmbedder:
    """Deterministic multilingual hashing embeddings for a no-download demo."""

    def __init__(self, dim: int = DEFAULT_CONFIG.embedding_dim) -> None:
        self.dim = dim

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        for token in self._tokens(text):
            digest = hashlib.md5(token.encode("utf-8")).hexdigest()
            index = int(digest[:8], 16) % self.dim
            sign = 1.0 if int(digest[8:10], 16) % 2 == 0 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]

    def _tokens(self, text: str) -> list[str]:
        lowered = text.lower()
        tokens: list[str] = []
        words = [word for word in lowered.replace("\n", " ").split(" ") if word]
        tokens.extend(words)
        compact = "".join(char for char in lowered if not char.isspace())
        for ngram_size in (2, 3, 4):
            tokens.extend(compact[index : index + ngram_size] for index in range(max(0, len(compact) - ngram_size + 1)))
        return tokens or [lowered]


class LocalJsonVectorStore:
    backend_name = "local-json"

    def __init__(self, persist_dir: str | Path = VECTOR_STORE_DIR, config: RagConfig = DEFAULT_CONFIG) -> None:
        self.persist_dir = Path(persist_dir)
        self.index_path = self.persist_dir / "index.json"
        self.config = config
        self.embedder = HashingEmbedder(config.embedding_dim)

    def reset(self) -> None:
        if self.persist_dir.exists():
            shutil.rmtree(self.persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        records = []
        for chunk in chunks:
            records.append(
                {
                    "chunk": chunk.__dict__,
                    "embedding": self.embedder.embed(_searchable_text(chunk)),
                }
            )
        self.index_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")

    def search(self, query: str, top_k: int = 4) -> list[RetrievedChunk]:
        if not self.index_path.exists():
            return []
        records = json.loads(self.index_path.read_text(encoding="utf-8"))
        query_embedding = self.embedder.embed(query)
        scored = []
        for record in records:
            score = _cosine(query_embedding, record["embedding"])
            chunk_payload = record["chunk"]
            scored.append(
                RetrievedChunk(
                    chunk=DocumentChunk(
                        chunk_id=chunk_payload["chunk_id"],
                        source=chunk_payload["source"],
                        title=chunk_payload["title"],
                        content=chunk_payload["content"],
                        language=chunk_payload.get("language", "unknown"),
                        metadata=chunk_payload.get("metadata", {}),
                    ),
                    score=score,
                )
            )
        return sorted(scored, key=lambda item: item.score, reverse=True)[:top_k]

    def count(self) -> int:
        if not self.index_path.exists():
            return 0
        return len(json.loads(self.index_path.read_text(encoding="utf-8")))


class ChromaVectorStore:
    backend_name = "chromadb"

    def __init__(self, persist_dir: str | Path = CHROMA_DIR, config: RagConfig = DEFAULT_CONFIG) -> None:
        import chromadb

        self.persist_dir = Path(persist_dir)
        self.config = config
        self.embedder = HashingEmbedder(config.embedding_dim)
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        self.collection = self.client.get_or_create_collection(name=config.collection_name)

    def reset(self) -> None:
        self.client.delete_collection(self.config.collection_name)
        self.collection = self.client.get_or_create_collection(name=self.config.collection_name)

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        if not chunks:
            return
        self.collection.add(
            ids=[chunk.chunk_id for chunk in chunks],
            documents=[chunk.content for chunk in chunks],
            metadatas=[
                {"source": chunk.source, "title": chunk.title, "language": chunk.language, **chunk.metadata}
                for chunk in chunks
            ],
            embeddings=[self.embedder.embed(_searchable_text(chunk)) for chunk in chunks],
        )

    def search(self, query: str, top_k: int = 4) -> list[RetrievedChunk]:
        if self.count() == 0:
            return []
        result = self.collection.query(query_embeddings=[self.embedder.embed(query)], n_results=top_k)
        chunks: list[RetrievedChunk] = []
        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        for chunk_id, document, metadata, distance in zip(ids, documents, metadatas, distances):
            score = 1.0 / (1.0 + float(distance))
            chunks.append(
                RetrievedChunk(
                    chunk=DocumentChunk(
                        chunk_id=chunk_id,
                        source=metadata.get("source", ""),
                        title=metadata.get("title", ""),
                        content=document,
                        language=metadata.get("language", "unknown"),
                        metadata={key: str(value) for key, value in metadata.items()},
                    ),
                    score=score,
                )
            )
        return chunks

    def count(self) -> int:
        return self.collection.count()


def get_vector_store(config: RagConfig = DEFAULT_CONFIG) -> VectorStore:
    try:
        return ChromaVectorStore(config=config)
    except Exception:
        return LocalJsonVectorStore(config=config)


def build_vector_index(
    knowledge_dir: str | Path,
    config: RagConfig = DEFAULT_CONFIG,
    store: VectorStore | None = None,
) -> tuple[int, str]:
    chunks = load_documents(knowledge_dir, config)
    vector_store = store or get_vector_store(config)
    vector_store.reset()
    vector_store.add_chunks(chunks)
    return len(chunks), vector_store.backend_name


def _searchable_text(chunk: DocumentChunk) -> str:
    glossary = Glossary()
    return glossary.expand_query(f"{chunk.title}\n{chunk.content}")


def _cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class DocumentChunk:
    chunk_id: str
    source: str
    title: str
    content: str
    language: str = "unknown"
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass
class RetrievedChunk:
    chunk: DocumentChunk
    score: float


@dataclass
class QueryAnalysis:
    language: str
    intent: str
    emotion: str
    tone_mode: str


@dataclass
class SupportResponse:
    analysis: QueryAnalysis
    retrieved_chunks: list[RetrievedChunk]
    reply_draft: str
    final_reply: str
    needs_human_review: bool
    review_reason: str = ""


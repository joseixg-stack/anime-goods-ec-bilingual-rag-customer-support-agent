from __future__ import annotations

import json
import re
from pathlib import Path

from src.config import DEFAULT_CONFIG, KNOWLEDGE_BASE_DIR, RagConfig
from src.language_detector import detect_language
from src.schemas import DocumentChunk


SUPPORTED_EXTENSIONS = {".md", ".txt", ".json"}


def load_documents(knowledge_dir: str | Path = KNOWLEDGE_BASE_DIR, config: RagConfig = DEFAULT_CONFIG) -> list[DocumentChunk]:
    directory = Path(knowledge_dir)
    chunks: list[DocumentChunk] = []
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        text = _read_file(path)
        for index, content in enumerate(chunk_text(text, config.chunk_size, config.chunk_overlap)):
            title = _extract_title(content, fallback=path.stem)
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{path.name}:{index}",
                    source=path.name,
                    title=title,
                    content=content.strip(),
                    language=detect_language(content),
                    metadata={"path": str(path)},
                )
            )
    return chunks


def chunk_text(text: str, chunk_size: int = 700, chunk_overlap: int = 120) -> list[str]:
    sections = _split_markdown_sections(text)
    chunks: list[str] = []
    for section in sections:
        normalized = section.strip()
        if not normalized:
            continue
        if len(normalized) <= chunk_size:
            chunks.append(normalized)
            continue
        start = 0
        while start < len(normalized):
            end = start + chunk_size
            chunks.append(normalized[start:end].strip())
            if end >= len(normalized):
                break
            start = max(0, end - chunk_overlap)
    return chunks


def _read_file(path: Path) -> str:
    if path.suffix.lower() == ".json":
        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
        if "terms" in payload:
            lines = ["# 术语表 / 用語集"]
            for source, target in payload["terms"].items():
                lines.append(f"- {source} => {target}")
            return "\n".join(lines)
        return json.dumps(payload, ensure_ascii=False, indent=2)
    return path.read_text(encoding="utf-8")


def _split_markdown_sections(text: str) -> list[str]:
    parts = re.split(r"(?=^#{1,3}\s+)", text, flags=re.MULTILINE)
    return [part.strip() for part in parts if part.strip()]


def _extract_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("#"):
            return line.strip("# ").strip()
    return fallback


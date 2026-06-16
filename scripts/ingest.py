from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from src.config import DEFAULT_CONFIG, KNOWLEDGE_BASE_DIR
from src.vector_store import build_vector_index


def main() -> None:
    count, backend = build_vector_index(KNOWLEDGE_BASE_DIR, DEFAULT_CONFIG)
    print(f"Rebuilt knowledge index: {count} chunks stored via {backend}.")


if __name__ == "__main__":
    main()


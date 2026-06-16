from __future__ import annotations

import json
from pathlib import Path

from src.config import GLOSSARY_PATH


class Glossary:
    def __init__(self, path: str | Path = GLOSSARY_PATH) -> None:
        self.path = Path(path)
        self.terms = self._load_terms()
        self.reverse_terms = {value: key for key, value in self.terms.items()}

    def _load_terms(self) -> dict[str, str]:
        with self.path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
        if "terms" in payload and isinstance(payload["terms"], dict):
            return {str(key): str(value) for key, value in payload["terms"].items()}
        return {str(key): str(value) for key, value in payload.items()}

    def map_term(self, term: str) -> str:
        return self.terms.get(term, term)

    def standardize_text(self, text: str, target_language: str = "ja") -> str:
        standardized = text
        if target_language == "ja":
            for source, target in sorted(self.terms.items(), key=lambda item: len(item[0]), reverse=True):
                standardized = standardized.replace(source, target)
        elif target_language == "zh":
            for source, target in sorted(self.terms.items(), key=lambda item: len(item[1]), reverse=True):
                if source != target:
                    standardized = standardized.replace(target, source)
        return standardized

    def expand_query(self, text: str) -> str:
        expansions: list[str] = [text]
        for source, target in self.terms.items():
            if source in text and target not in text:
                expansions.append(target)
            if target in text and source not in text:
                expansions.append(source)
        return " ".join(expansions)


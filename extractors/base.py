from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class BaseExtractor(ABC):
    """Abstract base class for PDF extractors."""

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def extract_text(self, pdf_path: Path) -> str:
        """Return full text as Markdown."""
        ...

    @abstractmethod
    def extract_tables(self, pdf_path: Path) -> list[dict]:
        """Return structured tables.

        Each dict: {
            "page": int,
            "headers": list[str],
            "rows": list[list[str]],
        }
        """
        ...

from __future__ import annotations

from pathlib import Path
import re
from .base import BaseExtractor


class MarkerExtractor(BaseExtractor):
    _models = None

    @property
    def name(self) -> str:
        return "Marker"

    def _ensure_models(self):
        if MarkerExtractor._models is None:
            from marker.models import load_all_models
            MarkerExtractor._models = load_all_models()

    def _convert(self, pdf_path: Path) -> str:
        self._ensure_models()
        from marker.convert import convert_single_pdf
        text, _, _ = convert_single_pdf(str(pdf_path), MarkerExtractor._models)
        return text

    def extract_text(self, pdf_path: Path) -> str:
        return self._convert(pdf_path)

    def extract_tables(self, pdf_path: Path) -> list[dict]:
        md = self._convert(pdf_path)
        return self._parse_md_tables(md)

    @staticmethod
    def _parse_md_tables(md: str) -> list[dict]:
        """Parse Markdown tables from text."""
        tables = []
        table_pattern = re.compile(
            r"((?:\|.+\|(?:\n|\r\n?))+)", re.MULTILINE
        )
        for match in table_pattern.finditer(md):
            lines = [l.strip() for l in match.group(1).strip().split("\n") if l.strip()]
            if len(lines) < 3:
                continue
            header_line = lines[0]
            data_lines = [l for l in lines[1:] if not re.match(r"^\|[\s\-:|]+\|$", l)]
            headers = [c.strip() for c in header_line.split("|")[1:-1]]
            rows = []
            for dl in data_lines:
                cells = [c.strip() for c in dl.split("|")[1:-1]]
                rows.append(cells)
            if headers and rows:
                tables.append({"page": 0, "headers": headers, "rows": rows})
        return tables

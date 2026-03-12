from __future__ import annotations

from pathlib import Path
import pdfplumber
from .base import BaseExtractor


class PdfPlumberExtractor(BaseExtractor):
    @property
    def name(self) -> str:
        return "pdfplumber"

    def extract_text(self, pdf_path: Path) -> str:
        parts = []
        with pdfplumber.open(str(pdf_path)) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    parts.append(text)
        return "\n\n".join(parts)

    def extract_tables(self, pdf_path: Path) -> list[dict]:
        tables = []
        with pdfplumber.open(str(pdf_path)) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                for raw in page.extract_tables():
                    if not raw or len(raw) < 2:
                        continue
                    headers = [str(c or "") for c in raw[0]]
                    rows = [[str(v or "") for v in row] for row in raw[1:]]
                    tables.append({"page": page_num, "headers": headers, "rows": rows})
        return tables

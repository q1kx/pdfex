from __future__ import annotations

from pathlib import Path
import pymupdf4llm
import pymupdf
from .base import BaseExtractor


class PyMuPDFExtractor(BaseExtractor):
    @property
    def name(self) -> str:
        return "PyMuPDF"

    def extract_text(self, pdf_path: Path) -> str:
        return pymupdf4llm.to_markdown(str(pdf_path), table_strategy="lines")

    def extract_tables(self, pdf_path: Path) -> list[dict]:
        tables = []
        doc = pymupdf.open(str(pdf_path))
        for page_num, page in enumerate(doc, 1):
            for tab in page.find_tables(strategy="lines"):
                df = tab.to_pandas()
                if df.empty:
                    continue
                headers = [str(c) for c in df.columns.tolist()]
                rows = [[str(v) for v in row] for row in df.values.tolist()]
                tables.append({"page": page_num, "headers": headers, "rows": rows})
        doc.close()
        return tables

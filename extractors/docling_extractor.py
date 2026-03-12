from __future__ import annotations

from pathlib import Path
from .base import BaseExtractor


class DoclingExtractor(BaseExtractor):
    def __init__(self):
        self._last_path = None
        self._last_result = None

    @property
    def name(self) -> str:
        return "Docling"

    def _convert(self, pdf_path: Path):
        # Cache result to avoid double conversion when extract_text + extract_tables called on same file
        if self._last_path == str(pdf_path) and self._last_result is not None:
            return self._last_result
        from docling.document_converter import DocumentConverter
        converter = DocumentConverter()
        result = converter.convert(str(pdf_path))
        self._last_path = str(pdf_path)
        self._last_result = result
        return result

    def extract_text(self, pdf_path: Path) -> str:
        result = self._convert(pdf_path)
        return result.document.export_to_markdown()

    def extract_tables(self, pdf_path: Path) -> list[dict]:
        result = self._convert(pdf_path)
        tables = []
        for table in result.document.tables:
            df = table.export_to_dataframe()
            if df.empty:
                continue
            headers = [str(c) for c in df.columns.tolist()]
            rows = [[str(v) for v in row] for row in df.values.tolist()]
            page = table.prov[0].page_no if table.prov else 0
            tables.append({"page": page, "headers": headers, "rows": rows})
        return tables

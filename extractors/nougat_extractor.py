from __future__ import annotations

from pathlib import Path
import re
import subprocess
import tempfile
from .base import BaseExtractor


class NougatExtractor(BaseExtractor):
    @property
    def name(self) -> str:
        return "Nougat"

    def _run_nougat(self, pdf_path: Path) -> str:
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(
                ["nougat", str(pdf_path), "-o", tmpdir, "--no-skipping"],
                check=True,
                capture_output=True,
                timeout=600,
            )
            mmd_files = list(Path(tmpdir).glob("*.mmd"))
            if not mmd_files:
                return ""
            return mmd_files[0].read_text(encoding="utf-8")

    def extract_text(self, pdf_path: Path) -> str:
        return self._run_nougat(pdf_path)

    def extract_tables(self, pdf_path: Path) -> list[dict]:
        mmd = self._run_nougat(pdf_path)
        return self._parse_latex_tables(mmd)

    @staticmethod
    def _parse_latex_tables(text: str) -> list[dict]:
        """Parse LaTeX tabular environments from Nougat's Mathpix Markdown."""
        tables = []
        # Match \begin{tabular}...\end{tabular}
        pattern = re.compile(
            r"\\begin\{tabular\}\{[^}]*\}(.*?)\\end\{tabular\}",
            re.DOTALL,
        )
        for match in pattern.finditer(text):
            body = match.group(1).strip()
            raw_rows = [r.strip() for r in body.split("\\\\") if r.strip()]
            parsed_rows = []
            for row in raw_rows:
                if "\\hline" in row:
                    row = row.replace("\\hline", "").strip()
                if not row:
                    continue
                cells = [c.strip() for c in row.split("&")]
                parsed_rows.append(cells)
            if len(parsed_rows) >= 2:
                tables.append({
                    "page": 0,
                    "headers": parsed_rows[0],
                    "rows": parsed_rows[1:],
                })
        # Also try Markdown tables that Nougat sometimes outputs
        md_pattern = re.compile(r"((?:\|.+\|(?:\n|\r\n?))+)", re.MULTILINE)
        for match in md_pattern.finditer(text):
            lines = [l.strip() for l in match.group(1).strip().split("\n") if l.strip()]
            if len(lines) < 3:
                continue
            header_line = lines[0]
            data_lines = [l for l in lines[1:] if not re.match(r"^\|[\s\-:|]+\|$", l)]
            headers = [c.strip() for c in header_line.split("|")[1:-1]]
            rows = [[c.strip() for c in dl.split("|")[1:-1]] for dl in data_lines]
            if headers and rows:
                tables.append({"page": 0, "headers": headers, "rows": rows})
        return tables

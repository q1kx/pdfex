"""Final PDF extraction tool — processes single PDF or entire directory.

Outputs per PDF:
  - content.md   — full Markdown text with inline tables
  - tables.json  — structured table data
  - metadata.json — title, authors, sections, etc.

Usage:
  python extract.py                          # process all PDFs in default dir
  python extract.py /path/to/file.pdf        # single file
  python extract.py /path/to/dir/            # directory
  python extract.py --extractor PyMuPDF      # force specific extractor
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

from tqdm import tqdm

from config import OUTPUT_DIR, PDF_DIR


def get_extractor(name: str | None = None):
    """Load the best available extractor, or a specific one by name."""
    if name:
        name_lower = name.lower()
        loaders = {
            "pymupdf": lambda: __import__("extractors.pymupdf_extractor", fromlist=["PyMuPDFExtractor"]).PyMuPDFExtractor(),
            "pdfplumber": lambda: __import__("extractors.pdfplumber_extractor", fromlist=["PdfPlumberExtractor"]).PdfPlumberExtractor(),
            "marker": lambda: __import__("extractors.marker_extractor", fromlist=["MarkerExtractor"]).MarkerExtractor(),
            "docling": lambda: __import__("extractors.docling_extractor", fromlist=["DoclingExtractor"]).DoclingExtractor(),
            "nougat": lambda: __import__("extractors.nougat_extractor", fromlist=["NougatExtractor"]).NougatExtractor(),
        }
        if name_lower not in loaders:
            print(f"Unknown extractor: {name}. Available: {list(loaders.keys())}")
            sys.exit(1)
        return loaders[name_lower]()

    # Try best-to-worst order (adjust after benchmark)
    for loader_name, loader_fn in [
        ("Docling", lambda: __import__("extractors.docling_extractor", fromlist=["DoclingExtractor"]).DoclingExtractor()),
        ("Marker", lambda: __import__("extractors.marker_extractor", fromlist=["MarkerExtractor"]).MarkerExtractor()),
        ("PyMuPDF", lambda: __import__("extractors.pymupdf_extractor", fromlist=["PyMuPDFExtractor"]).PyMuPDFExtractor()),
        ("pdfplumber", lambda: __import__("extractors.pdfplumber_extractor", fromlist=["PdfPlumberExtractor"]).PdfPlumberExtractor()),
    ]:
        try:
            ext = loader_fn()
            print(f"Using extractor: {ext.name}")
            return ext
        except ImportError:
            continue

    print("No extractor available. Install at least pymupdf4llm.")
    sys.exit(1)


def extract_metadata(text: str, pdf_path: Path) -> dict:
    """Extract basic metadata from text content."""
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    # Title: first heading or first non-empty line
    title = pdf_path.stem
    for line in lines[:20]:
        if line.startswith("#"):
            title = re.sub(r"^#+\s*", "", line)
            break
        elif len(line) > 20 and not line.startswith("|"):
            title = line
            break

    # Sections: collect headings
    sections = []
    for line in lines:
        m = re.match(r"^(#{1,6})\s+(.+)", line)
        if m:
            sections.append({"level": len(m.group(1)), "title": m.group(2).strip()})

    # Authors: look for lines near the top with commas and common patterns
    authors = []
    for line in lines[1:15]:
        if re.search(r"(MD|PhD|FACS|MS|BSc|,\s*(Jr|Sr|III|IV))", line):
            authors.append(line)
        elif "," in line and len(line) < 200 and not line.startswith("#") and not line.startswith("|"):
            # Heuristic: short comma-separated line near top might be author list
            if any(c.isupper() for c in line[:5]):
                authors.append(line)
            if len(authors) >= 3:
                break

    return {
        "file": pdf_path.name,
        "title": title[:300],
        "authors": authors[:10],
        "sections": sections,
        "text_length": len(text),
    }


def format_tables_json(tables: list[dict]) -> dict:
    """Format tables into the output JSON schema."""
    formatted = []
    for i, t in enumerate(tables, 1):
        formatted.append({
            "id": i,
            "page": t.get("page", 0),
            "caption": "",
            "headers": t.get("headers", []),
            "rows": t.get("rows", []),
        })
    return {"tables": formatted}


def process_pdf(pdf_path: Path, extractor, output_dir: Path) -> bool:
    """Process a single PDF. Returns True on success."""
    safe_name = re.sub(r"[^\w\-.]", "_", pdf_path.stem)[:80]
    out_dir = output_dir / safe_name
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        text = extractor.extract_text(pdf_path)
        tables = extractor.extract_tables(pdf_path)

        # content.md
        (out_dir / "content.md").write_text(text, encoding="utf-8")

        # tables.json
        tables_data = format_tables_json(tables)
        (out_dir / "tables.json").write_text(
            json.dumps(tables_data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        # metadata.json
        meta = extract_metadata(text, pdf_path)
        meta["n_tables"] = len(tables)
        meta["extractor"] = extractor.name
        (out_dir / "metadata.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        return True
    except Exception as e:
        print(f"\n  WARNING: Failed to process {pdf_path.name}: {e}")
        traceback.print_exc()
        # Write error metadata
        (out_dir / "metadata.json").write_text(
            json.dumps({"file": pdf_path.name, "error": str(e)}, indent=2),
            encoding="utf-8",
        )
        return False


def main():
    parser = argparse.ArgumentParser(description="Extract text and tables from PDF files")
    parser.add_argument("input", nargs="?", default=None, help="PDF file or directory (default: config PDF_DIR)")
    parser.add_argument("--extractor", "-e", default=None, help="Extractor name: PyMuPDF, pdfplumber, Marker, Docling, Nougat")
    parser.add_argument("--output", "-o", default=None, help="Output directory (default: config OUTPUT_DIR)")
    args = parser.parse_args()

    # Resolve input
    if args.input:
        input_path = Path(args.input)
    else:
        input_path = PDF_DIR

    if input_path.is_file():
        pdfs = [input_path]
    elif input_path.is_dir():
        pdfs = sorted(input_path.rglob("*.pdf"))
    else:
        print(f"Input not found: {input_path}")
        sys.exit(1)

    if not pdfs:
        print(f"No PDF files found in {input_path}")
        sys.exit(1)

    output_dir = Path(args.output) if args.output else OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    extractor = get_extractor(args.extractor)

    print(f"\nProcessing {len(pdfs)} PDFs -> {output_dir}/")
    print(f"Extractor: {extractor.name}\n")

    success = 0
    failed = 0
    for pdf in tqdm(pdfs, desc="Extracting"):
        if process_pdf(pdf, extractor, output_dir):
            success += 1
        else:
            failed += 1

    print(f"\nDone: {success} succeeded, {failed} failed out of {len(pdfs)} total.")
    if failed:
        print("Check output directories for error details in metadata.json.")


if __name__ == "__main__":
    main()

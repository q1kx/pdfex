"""Benchmark runner — tests all extractors on sample PDFs and generates comparison report."""

from __future__ import annotations

import json
import sys
import time
import traceback
from pathlib import Path

from config import PDF_DIR, RESULTS_DIR
from scoring import (
    compute_weighted_score,
    score_output_quality,
    score_speed,
    score_table_accuracy,
    score_text_completeness,
)


def select_sample_pdfs(pdf_dir: Path, n: int = 5) -> list[Path]:
    """Select representative PDFs: shortest, longest, and 3 random from middle."""
    pdfs = sorted(pdf_dir.glob("*.pdf"), key=lambda p: p.stat().st_size)
    if len(pdfs) <= n:
        return pdfs
    # shortest, longest, and 3 evenly spaced from middle
    indices = [0, len(pdfs) - 1]
    step = (len(pdfs) - 2) / (n - 2 + 1)
    for i in range(1, n - 1):
        indices.append(int(1 + i * step))
    indices = sorted(set(indices))[:n]
    return [pdfs[i] for i in indices]


def load_extractors():
    """Load available extractors, skipping those with missing dependencies."""
    available = []

    try:
        from extractors.pymupdf_extractor import PyMuPDFExtractor
        available.append(PyMuPDFExtractor())
    except ImportError as e:
        print(f"  [skip] PyMuPDF: {e}")

    try:
        from extractors.pdfplumber_extractor import PdfPlumberExtractor
        available.append(PdfPlumberExtractor())
    except ImportError as e:
        print(f"  [skip] pdfplumber: {e}")

    try:
        from extractors.marker_extractor import MarkerExtractor
        available.append(MarkerExtractor())
    except ImportError as e:
        print(f"  [skip] Marker: {e}")

    try:
        from extractors.docling_extractor import DoclingExtractor
        available.append(DoclingExtractor())
    except ImportError as e:
        print(f"  [skip] Docling: {e}")

    try:
        from extractors.nougat_extractor import NougatExtractor
        available.append(NougatExtractor())
    except ImportError as e:
        print(f"  [skip] Nougat: {e}")

    return available


def run_benchmark():
    print("=" * 60)
    print("PDF Extractor Benchmark")
    print("=" * 60)

    sample_pdfs = select_sample_pdfs(PDF_DIR)
    print(f"\nSelected {len(sample_pdfs)} sample PDFs:")
    for p in sample_pdfs:
        size_kb = p.stat().st_size / 1024
        print(f"  - {p.name} ({size_kb:.0f} KB)")

    extractors = load_extractors()
    if not extractors:
        print("\nNo extractors available. Install dependencies first.")
        sys.exit(1)
    print(f"\nLoaded {len(extractors)} extractors: {[e.name for e in extractors]}")

    # Collect results: {extractor_name: {pdf_name: {...}}}
    results = {}
    all_times = []

    for ext in extractors:
        results[ext.name] = {}
        print(f"\n--- {ext.name} ---")

        for pdf in sample_pdfs:
            pdf_name = pdf.stem[:60]
            print(f"  Processing: {pdf_name}...", end=" ", flush=True)

            entry = {"pdf": pdf.name, "error": None, "text_len": 0, "n_tables": 0, "elapsed": 0}

            try:
                t0 = time.time()
                text = ext.extract_text(pdf)
                tables = ext.extract_tables(pdf)
                elapsed = time.time() - t0

                entry["text"] = text
                entry["tables"] = tables
                entry["text_len"] = len(text)
                entry["n_tables"] = len(tables)
                entry["elapsed"] = elapsed
                all_times.append(elapsed)

                print(f"OK ({elapsed:.1f}s, {len(text)} chars, {len(tables)} tables)")
            except Exception as e:
                entry["error"] = str(e)
                entry["text"] = ""
                entry["tables"] = []
                print(f"FAIL: {e}")
                traceback.print_exc()

            results[ext.name][pdf.name] = entry

    # --- Scoring ---
    print("\n" + "=" * 60)
    print("Scoring")
    print("=" * 60)

    # Use PyMuPDF as text baseline (fastest traditional extractor)
    baseline_name = "PyMuPDF"
    fastest_times = {}
    for pdf in sample_pdfs:
        times = []
        for ext_name, pdf_results in results.items():
            e = pdf_results.get(pdf.name, {})
            if e.get("elapsed", 0) > 0 and not e.get("error"):
                times.append(e["elapsed"])
        fastest_times[pdf.name] = min(times) if times else 1.0

    # Use cross-extractor consensus for table reference
    table_references = {}
    for pdf in sample_pdfs:
        all_tables = []
        for ext_name, pdf_results in results.items():
            e = pdf_results.get(pdf.name, {})
            if e.get("tables") and not e.get("error"):
                all_tables.append(e["tables"])
        # Use the table set with the most tables as reference (heuristic)
        if all_tables:
            table_references[pdf.name] = max(all_tables, key=len)
        else:
            table_references[pdf.name] = []

    scores = {}  # {extractor: {pdf: {text, table, speed, quality, total}}}
    for ext_name, pdf_results in results.items():
        scores[ext_name] = {}
        for pdf in sample_pdfs:
            e = pdf_results.get(pdf.name, {})
            if e.get("error"):
                scores[ext_name][pdf.name] = {
                    "text": 0, "table": 0, "speed": 0, "quality": 0, "total": 0
                }
                continue

            baseline_text = ""
            if baseline_name in results and pdf.name in results[baseline_name]:
                baseline_text = results[baseline_name][pdf.name].get("text", "")

            text_s = score_text_completeness(e.get("text", ""), baseline_text)
            table_s = score_table_accuracy(e.get("tables", []), table_references[pdf.name])
            speed_s = score_speed(e.get("elapsed", 999), fastest_times[pdf.name])
            quality_s = score_output_quality(e.get("text", ""))
            total = compute_weighted_score(text_s, table_s, speed_s, quality_s)

            scores[ext_name][pdf.name] = {
                "text": round(text_s, 1),
                "table": round(table_s, 1),
                "speed": round(speed_s, 1),
                "quality": round(quality_s, 1),
                "total": round(total, 1),
            }

    # Aggregate scores
    summary = {}
    for ext_name, pdf_scores in scores.items():
        vals = list(pdf_scores.values())
        if not vals:
            continue
        summary[ext_name] = {
            dim: round(sum(v[dim] for v in vals) / len(vals), 1)
            for dim in ["text", "table", "speed", "quality", "total"]
        }

    # --- Output ---
    RESULTS_DIR.mkdir(exist_ok=True)

    # JSON report
    report = {
        "sample_pdfs": [p.name for p in sample_pdfs],
        "extractors": list(results.keys()),
        "per_pdf_scores": scores,
        "summary": summary,
        "details": {
            ext_name: {
                pdf_name: {
                    "text_len": e.get("text_len", 0),
                    "n_tables": e.get("n_tables", 0),
                    "elapsed": round(e.get("elapsed", 0), 2),
                    "error": e.get("error"),
                }
                for pdf_name, e in pdf_results.items()
            }
            for ext_name, pdf_results in results.items()
        },
    }
    json_path = RESULTS_DIR / "benchmark_report.json"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Markdown report
    md = _generate_markdown_report(summary, scores, report["details"], sample_pdfs)
    md_path = RESULTS_DIR / "benchmark_report.md"
    md_path.write_text(md, encoding="utf-8")

    print(f"\nReports saved to:")
    print(f"  {json_path}")
    print(f"  {md_path}")

    # Print summary table
    print("\n" + md)

    # Return winner
    if summary:
        winner = max(summary, key=lambda k: summary[k]["total"])
        print(f"\n{'='*60}")
        print(f"WINNER: {winner} (score: {summary[winner]['total']})")
        print(f"{'='*60}")
        return winner
    return None


def _generate_markdown_report(summary, scores, details, sample_pdfs):
    lines = ["# PDF Extractor Benchmark Report\n"]

    # Summary table
    lines.append("## Overall Scores\n")
    lines.append("| Extractor | Text (25%) | Table (35%) | Speed (20%) | Quality (20%) | **Total** |")
    lines.append("|-----------|-----------|------------|------------|--------------|-----------|")
    for ext_name in sorted(summary, key=lambda k: summary[k]["total"], reverse=True):
        s = summary[ext_name]
        lines.append(
            f"| {ext_name} | {s['text']} | {s['table']} | {s['speed']} | {s['quality']} | **{s['total']}** |"
        )

    # Per-PDF details
    lines.append("\n## Per-PDF Details\n")
    for pdf in sample_pdfs:
        lines.append(f"### {pdf.name}\n")
        lines.append("| Extractor | Text Len | Tables | Time (s) | Score | Error |")
        lines.append("|-----------|----------|--------|----------|-------|-------|")
        for ext_name in sorted(details):
            d = details[ext_name].get(pdf.name, {})
            sc = scores.get(ext_name, {}).get(pdf.name, {})
            total = sc.get("total", "-")
            err = d.get("error", "") or ""
            lines.append(
                f"| {ext_name} | {d.get('text_len', 0)} | {d.get('n_tables', 0)} | "
                f"{d.get('elapsed', 0)} | {total} | {err[:50]} |"
            )
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    run_benchmark()

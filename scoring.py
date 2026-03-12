"""Scoring logic for benchmark comparison.

Four dimensions, weighted total 0-100:
  - Text completeness (25%): length ratio vs baseline + garbled text check
  - Table extraction accuracy (35%): detection count + cell fuzzy match + structure
  - Speed (20%): 100 * (fastest / current)
  - Output quality (20%): heading hierarchy, markdown format, section structure, no duplication
"""

import difflib
import re
import unicodedata


def score_text_completeness(text: str, baseline_text: str) -> float:
    """Score 0-100 based on text length ratio and garbled character ratio."""
    if not baseline_text:
        return 50.0 if text else 0.0

    # Length ratio (0-70 points)
    ratio = len(text) / len(baseline_text) if baseline_text else 0
    # Penalize both too short and too long (over-extraction / duplication)
    if ratio >= 0.8 and ratio <= 1.2:
        length_score = 70.0
    elif ratio < 0.8:
        length_score = 70.0 * (ratio / 0.8)
    else:
        # Penalize over-extraction
        length_score = max(0, 70.0 * (1 - (ratio - 1.2) / 2))

    # Garbled text check (0-30 points)
    garbled = _garbled_ratio(text)
    garble_score = 30.0 * (1 - garbled)

    return min(100, length_score + garble_score)


def _garbled_ratio(text: str) -> float:
    """Estimate ratio of garbled/unreadable characters."""
    if not text:
        return 0.0
    total = len(text)
    garbled = 0
    for ch in text:
        cat = unicodedata.category(ch)
        # Count replacement chars, private use, unassigned, surrogates
        if cat.startswith("C") and ch not in ("\n", "\r", "\t"):
            garbled += 1
    return garbled / total


def score_table_accuracy(tables: list[dict], reference_tables: list[dict]) -> float:
    """Score 0-100 based on table detection and cell content matching.

    - Detection count match: 30 points
    - Cell content fuzzy match: 50 points
    - Row/column structure: 20 points
    """
    if not reference_tables:
        return 80.0 if not tables else 60.0

    # Detection count (0-30)
    n_ref = len(reference_tables)
    n_ext = len(tables)
    if n_ref == 0:
        count_score = 30.0
    else:
        count_ratio = min(n_ext, n_ref) / max(n_ext, n_ref)
        count_score = 30.0 * count_ratio

    # Match tables by best cell overlap
    cell_scores = []
    struct_scores = []
    matched = set()

    for ref in reference_tables:
        ref_cells = _flatten_cells(ref)
        best_score = 0
        best_idx = -1
        best_struct = 0
        for i, ext in enumerate(tables):
            if i in matched:
                continue
            ext_cells = _flatten_cells(ext)
            sim = _cell_similarity(ref_cells, ext_cells)
            if sim > best_score:
                best_score = sim
                best_idx = i
                best_struct = _structure_score(ref, ext)
        if best_idx >= 0:
            matched.add(best_idx)
            cell_scores.append(best_score)
            struct_scores.append(best_struct)
        else:
            cell_scores.append(0)
            struct_scores.append(0)

    cell_avg = sum(cell_scores) / len(cell_scores) if cell_scores else 0
    struct_avg = sum(struct_scores) / len(struct_scores) if struct_scores else 0

    return count_score + 50.0 * cell_avg + 20.0 * struct_avg


def _flatten_cells(table: dict) -> list[str]:
    cells = list(table.get("headers", []))
    for row in table.get("rows", []):
        cells.extend(row)
    return [str(c).strip() for c in cells if str(c).strip()]


def _cell_similarity(ref_cells: list[str], ext_cells: list[str]) -> float:
    """Fuzzy match ratio between two cell lists."""
    if not ref_cells:
        return 1.0 if not ext_cells else 0.0
    if not ext_cells:
        return 0.0

    matched = 0
    ext_remaining = list(ext_cells)
    for rc in ref_cells:
        best_ratio = 0
        best_idx = -1
        for i, ec in enumerate(ext_remaining):
            r = difflib.SequenceMatcher(None, rc.lower(), ec.lower()).ratio()
            if r > best_ratio:
                best_ratio = r
                best_idx = i
        if best_ratio >= 0.6:
            matched += best_ratio
            if best_idx >= 0:
                ext_remaining.pop(best_idx)
        # Penalize extra cells lightly
    return matched / len(ref_cells)


def _structure_score(ref: dict, ext: dict) -> float:
    """Score row/column structure match."""
    ref_cols = len(ref.get("headers", []))
    ext_cols = len(ext.get("headers", []))
    ref_rows = len(ref.get("rows", []))
    ext_rows = len(ext.get("rows", []))

    col_match = min(ref_cols, ext_cols) / max(ref_cols, ext_cols) if max(ref_cols, ext_cols) > 0 else 1
    row_match = min(ref_rows, ext_rows) / max(ref_rows, ext_rows) if max(ref_rows, ext_rows) > 0 else 1

    return (col_match + row_match) / 2


def score_speed(elapsed: float, fastest: float) -> float:
    """Score 0-100: 100 * (fastest / current)."""
    if elapsed <= 0:
        return 100.0
    return min(100.0, 100.0 * fastest / elapsed)


def score_output_quality(text: str) -> float:
    """Score 0-100 based on markdown structure quality.

    - Heading hierarchy (0-30)
    - Section structure (0-30)
    - No excessive duplication (0-20)
    - Clean formatting (0-20)
    """
    if not text:
        return 0.0

    # Heading hierarchy (0-30)
    headings = re.findall(r"^(#{1,6})\s+.+", text, re.MULTILINE)
    if headings:
        heading_score = min(30, len(headings) * 5)
    else:
        heading_score = 5  # plain text, no structure

    # Section structure (0-30)
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if len(paragraphs) > 5:
        section_score = 30
    elif len(paragraphs) > 2:
        section_score = 20
    else:
        section_score = 10

    # Duplication check (0-20)
    lines = text.split("\n")
    if len(lines) > 10:
        unique_lines = set(l.strip() for l in lines if l.strip())
        dup_ratio = 1 - (len(unique_lines) / len([l for l in lines if l.strip()]))
        dup_score = 20 * (1 - min(1, dup_ratio * 2))
    else:
        dup_score = 20

    # Clean formatting (0-20)
    # Check for broken words, excessive whitespace
    broken = len(re.findall(r"\w-\n\w", text))
    format_score = max(0, 20 - broken * 0.5)

    return min(100, heading_score + section_score + dup_score + format_score)


def compute_weighted_score(
    text_score: float,
    table_score: float,
    speed_score: float,
    quality_score: float,
) -> float:
    """Weighted total: text 25%, table 35%, speed 20%, quality 20%."""
    return (
        text_score * 0.25
        + table_score * 0.35
        + speed_score * 0.20
        + quality_score * 0.20
    )

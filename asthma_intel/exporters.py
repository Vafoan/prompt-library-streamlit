"""Export the current view to CSV or PDF (PDF via optional fpdf2)."""

from __future__ import annotations

import csv
import io
from datetime import datetime

from . import DISCLAIMER
from .models import IntelItem

CSV_COLUMNS = [
    "category", "source", "signal_score", "sentiment", "timestamp",
    "author", "title", "snippet", "engagement", "keywords_matched", "url",
]


def to_csv(items: list[IntelItem], tz_name: str = "US/Eastern") -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_COLUMNS)
    for item in items:
        writer.writerow([
            item.category,
            item.source,
            item.signal_score,
            item.sentiment,
            item.local_time(tz_name),
            item.author,
            item.title,
            item.snippet(300),
            item.engagement,
            "; ".join(item.keywords_matched),
            item.url,
        ])
    return buf.getvalue()


def write_csv(items: list[IntelItem], path: str, tz_name: str = "US/Eastern") -> str:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        fh.write(to_csv(items, tz_name))
    return path


def write_pdf(items: list[IntelItem], path: str, tz_name: str = "US/Eastern") -> str:
    """Render a simple briefing PDF. Requires `fpdf2` (pip install fpdf2)."""
    try:
        from fpdf import FPDF
    except BaseException as exc:  # pragma: no cover — fpdf2 missing or its
        # transitive deps (cryptography) broken; either way fall back cleanly
        raise RuntimeError(
            "PDF export requires a working 'fpdf2' install "
            f"(pip install fpdf2 cryptography cffi): {exc}"
        ) from exc

    def _latin(text: str) -> str:
        return text.encode("latin-1", "replace").decode("latin-1")

    def _block(pdf, height: float, text: str) -> None:
        # wrapmode="CHAR" lets long unbreakable tokens (URLs) wrap mid-word;
        # explicit new_x/new_y returns the cursor to the left margin so the
        # next full-width cell doesn't start at the right edge (fpdf2 >= 2.5)
        pdf.multi_cell(0, height, _latin(text), wrapmode="CHAR",
                       new_x="LMARGIN", new_y="NEXT")

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Severe Asthma Biologics - Intelligence Briefing",
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 6, f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}",
             new_x="LMARGIN", new_y="NEXT")
    _block(pdf, 5, DISCLAIMER)
    pdf.ln(4)

    for item in items:
        pdf.set_font("Helvetica", "B", 11)
        _block(pdf, 6,
               f"[{item.category.upper()} | {item.signal_score:.0f}] {item.title}")
        pdf.set_font("Helvetica", "", 9)
        meta = (
            f"{item.source} | {item.author} | {item.local_time(tz_name)} | "
            f"sentiment: {item.sentiment} | engagement: {item.engagement}"
        )
        _block(pdf, 5, meta)
        _block(pdf, 5, item.snippet(400))
        pdf.set_text_color(0, 0, 200)
        _block(pdf, 5, item.url)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(3)

    pdf.output(path)
    return path

# Opens messy concall PDFs using pymupdf (handling multi-column layouts, page numbers, and repeated headers/footers), and optionally reads company metadata from XBRL XML files. 
import re
from collections import Counter
from pathlib import Path
import pymupdf
from bs4 import BeautifulSoup


def _clean_page_lines(pages_lines: list[list[str]]) -> str:
    """Remove repeated headers/footers and standalone page numbers."""
    total_pages = len(pages_lines)
    repeated_lines: set[str] = set()

    # If a short line appears on 40%+ of pages, it is almost always a header/footer
    if total_pages >= 3:
        line_counts = Counter()
        for lines in pages_lines:
            unique_on_page = {line.strip() for line in lines if line.strip()}
            line_counts.update(unique_on_page)

        threshold = max(3, int(total_pages * 0.4))
        repeated_lines = {
            line for line, count in line_counts.items()
            if count >= threshold and len(line) < 120
        }

    cleaned_pages: list[str] = []
    page_num_pattern = re.compile(r"^(page\s*\d+(\s*of\s*\d+)?|\d+)$", re.IGNORECASE)

    for lines in pages_lines:
        kept: list[str] = []
        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            if line in repeated_lines:
                continue
            if page_num_pattern.match(line):
                continue
            kept.append(line)
        cleaned_pages.append("\n".join(kept))

    text = "\n\n".join(cleaned_pages)
    # Collapse 3+ blank lines down to 2
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def extract_pdf_text(pdf_path: str | Path) -> str:
    """Extract clean, readable text from a concall transcript PDF."""
    pages_lines: list[list[str]] = []

    with pymupdf.open(pdf_path) as doc:
        for page in doc:
            # sort=True keeps multi-column layouts in natural reading order
            raw_text = page.get_text("text", sort=True)
            pages_lines.append(raw_text.splitlines())

    text = _clean_page_lines(pages_lines)
    if not text:
        raise ValueError(
            f"No selectable text found in {pdf_path} (it may be a scanned/image PDF)."
        )
    return text


def parse_xbrl_metadata(xml_path: str | Path) -> dict[str, str]:
    """Optionally extract company, scrip code, date, and event type from XBRL XML."""
    xml_content = Path(xml_path).read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(xml_content, "xml")

    def find_tag(keywords: list[str]) -> str:
        for tag in soup.find_all():
            name = (tag.name or "").lower()
            if any(kw in name for kw in keywords):
                value = tag.get_text(strip=True)
                if value:
                    return value
        return ""

    return {
        "company": find_tag(["nameofcompany", "companyname"]),
        "scrip_code": find_tag(["scripcode", "bsescrip"]),
        "nse_symbol": find_tag(["symbol", "nsesymbol"]),
        "call_date": find_tag(["dateofmeeting", "eventdate", "dateofintimation"]),
        "event_type": find_tag(["natureofevent", "subject", "category"]),
    }
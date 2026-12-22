"""Cắt PDF dài: Read của Claude Code đọc trọn file ngắn, không đọc được theo khoảng trang trên máy này."""

from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError

PAGES = 10


def split(pdf: Path) -> list[str]:
    """Cắt thành pages_001-010.pdf... cạnh file gốc. PDF ngắn hoặc không đọc được thì trả rỗng."""
    for old in pdf.parent.glob("pages_*.pdf"):
        old.unlink()
    names = []
    try:
        pages = PdfReader(pdf).pages
        total = len(pages)
        if total <= PAGES:
            return []
        for first in range(0, total, PAGES):
            last = min(first + PAGES, total)
            writer = PdfWriter()
            for i in range(first, last):
                writer.add_page(pages[i])
            name = f"pages_{first + 1:03d}-{last:03d}.pdf"
            writer.write(pdf.parent / name)
            names.append(name)
    except (PyPdfError, ValueError, KeyError, NotImplementedError):
        return []
    return names

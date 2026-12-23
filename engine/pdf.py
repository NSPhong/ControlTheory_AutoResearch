"""Cắt PDF dài: Read của Claude Code đọc trọn file ngắn, không đọc được theo khoảng trang trên máy này."""

from pathlib import Path

from pypdf import PdfReader, PdfWriter

PAGES = 10


class SplitError(Exception):
    pass


def split(pdf: Path) -> list[str]:
    """Cắt thành pages_001-010.pdf... cạnh file gốc. PDF ngắn hoặc không đọc được thì trả rỗng."""
    for old in pdf.parent.glob("pages_*.pdf"):
        old.unlink()
    try:
        pages = PdfReader(pdf).pages
        total = len(pages)
    except Exception:  # pypdf ném nhiều loại lỗi khác nhau; Read vẫn có thể đọc được file này
        return []
    if total <= PAGES:
        return []
    names = []
    try:
        for first in range(0, total, PAGES):
            last = min(first + PAGES, total)
            writer = PdfWriter()
            for i in range(first, last):
                writer.add_page(pages[i])
            name = f"pages_{first + 1:03d}-{last:03d}.pdf"
            writer.write(pdf.parent / name)
            names.append(name)
    except Exception as error:
        for part in pdf.parent.glob("pages_*.pdf"):
            part.unlink()
        raise SplitError(f"PDF có {total} trang nhưng không cắt nhỏ được, thường do file bị khóa. "
                         f"Hãy in lại thành PDF không khóa. Chi tiết: {error}") from error
    return names

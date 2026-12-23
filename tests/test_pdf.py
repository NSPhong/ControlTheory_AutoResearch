import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.errors import DependencyError

from engine import pdf
from engine.pdf import split


def make(path, pages):
    w = PdfWriter()
    for i in range(pages):
        w.add_blank_page(100 + i, 100)
    w.write(path)


def test_long_pdf_is_split_with_page_numbers_in_names(tmp_path):
    make(tmp_path / "paper.pdf", 23)
    assert split(tmp_path / "paper.pdf") == ["pages_001-010.pdf", "pages_011-020.pdf", "pages_021-023.pdf"]
    last = PdfReader(tmp_path / "pages_021-023.pdf")
    assert len(last.pages) == 3 and last.pages[0].mediabox.width == 120


def test_short_pdf_is_left_alone(tmp_path):
    make(tmp_path / "paper.pdf", 10)
    assert split(tmp_path / "paper.pdf") == []


def test_old_parts_removed(tmp_path):
    make(tmp_path / "paper.pdf", 12)
    split(tmp_path / "paper.pdf")
    make(tmp_path / "paper.pdf", 2)
    split(tmp_path / "paper.pdf")
    assert not list(tmp_path.glob("pages_*.pdf"))


def test_unreadable_pdf_is_not_fatal(tmp_path):
    (tmp_path / "paper.pdf").write_bytes(b"%PDF-1.4 hong")
    assert split(tmp_path / "paper.pdf") == []


def test_long_pdf_that_cannot_be_split_is_reported(tmp_path, monkeypatch):
    make(tmp_path / "paper.pdf", 12)

    def refuse(*_):
        raise DependencyError("cryptography is required")
    monkeypatch.setattr(pdf.PdfWriter, "add_page", refuse)
    with pytest.raises(pdf.SplitError, match="12 trang"):
        split(tmp_path / "paper.pdf")
    assert not list(tmp_path.glob("pages_*.pdf"))

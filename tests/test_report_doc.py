import re
import struct
import zipfile
import zlib
from xml.etree import ElementTree

import pytest

from engine.report_doc import Doc, frac, integral, row, sub, t


def png(width, height):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    pixels = b"".join(b"\0" + b"\xff" * (3 * width) for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))


@pytest.fixture
def saved(tmp_path):
    (tmp_path / "a.png").write_bytes(png(200, 100))
    doc = Doc("Báo cáo <thử> & nghiệm")
    doc.title_page("Phụ đề")
    doc.h1("1. Kết luận")
    doc.para("Điện áp **đạt 100 V** & ổn")
    doc.bullets(["một", "hai"])
    doc.steps(["mở", "chạy"])
    doc.equation(row(sub(t("K"), t("i", True)), integral(t("0", True), t("t"), t("e dτ")), frac(t("a"), t("b"))), "1")
    doc.table(["Tên", "Giá trị"], [["J", "0,01"], ["K", "**1**"]], [3, 1], right=(1,))
    doc.image(tmp_path / "a.png", "Hình 1. Thử", "ảnh thử", cm=10)
    doc.save(tmp_path / "report.docx", tmp_path / "report.html")
    return tmp_path


def test_every_part_is_wellformed_and_referenced(saved):
    with zipfile.ZipFile(saved / "report.docx") as z:
        names = set(z.namelist())
        assert not [n for n in names if n.endswith("/")]
        for name in names:
            if name.endswith((".xml", ".rels")):
                ElementTree.fromstring(z.read(name))
        rels = z.read("word/_rels/document.xml.rels").decode()
        document = z.read("word/document.xml").decode()
    assert {"word/" + target for target in re.findall(r'Target="([^"]+)"', rels)} <= names
    assert set(re.findall(r'r:(?:embed|id)="([^"]+)"', document)) <= set(re.findall(r'Id="([^"]+)"', rels))


def test_text_bold_equation_and_image_size(saved):
    with zipfile.ZipFile(saved / "report.docx") as z:
        document = z.read("word/document.xml").decode()
    assert "Báo cáo &lt;thử&gt; &amp; nghiệm" in document
    assert "**" not in document
    assert re.search(r"<w:b/></w:rPr><w:t[^>]*>đạt 100 V<", document)
    assert "<m:nary>" in document and "<m:f>" in document
    assert 'cx="3600000" cy="1800000"' in document


def test_column_widths_add_up_to_the_table(saved):
    with zipfile.ZipFile(saved / "report.docx") as z:
        document = z.read("word/document.xml").decode()
    total = int(re.search(r'<w:tblW w:w="(\d+)"', document)[1])
    assert sum(map(int, re.findall(r'<w:gridCol w:w="(\d+)"', document))) == total


def test_html_copy_is_self_contained(saved):
    html = (saved / "report.html").read_text(encoding="utf-8")
    assert "Báo cáo &lt;thử&gt; &amp; nghiệm" in html and "<b>đạt 100 V</b>" in html
    assert "data:image/png;base64," in html and "<math" in html

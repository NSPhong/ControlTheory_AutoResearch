import sample_data as sd
from engine.specdoc import render_md, render_params


def spec_with_assumption():
    spec = sd.fresh(sd.SPEC)
    spec["parameters"][0]["source"] = {"type": "assumption", "reason": "bài không ghi J"}
    return spec


def test_assumptions_come_first():
    md = render_md(spec_with_assumption())
    assert md.index("## Giả định cần duyệt") < md.index("## Tham số")
    assert "bài không ghi J" in md


def test_no_assumption_is_stated():
    assert "Không có giả định" in render_md(sd.SPEC)


def test_page_numbers_and_tolerances_shown():
    md = render_md(sd.SPEC)
    assert "trang 3" in md and "5%" in md and "30.49" in md


def test_unvalidated_domain_and_conflicts_flagged():
    issues = {"missing": [], "conflicts": [{"symbol": "L", "first": "0.5 H", "second": "0.05 H"}]}
    md = render_md(sd.SPEC, issues, {"title": "Điện tử công suất", "validated": False})
    assert "chưa kiểm chứng" in md and "0.05 H" in md


def test_figure_read_values_flagged():
    spec = sd.fresh(sd.SPEC)
    spec["criteria"][0]["read_from_figure"] = True
    assert "## Giá trị đọc bằng mắt từ hình" in render_md(spec)


def test_params_file():
    spec = sd.fresh(sd.SPEC)
    spec["parameters"][0]["value"] = [[1, 2], [3, 4]]
    text = render_params(spec)
    assert "J = [1 2; 3 4];" in text and "R = 1;" in text


def test_params_vector():
    spec = sd.fresh(sd.SPEC)
    spec["parameters"][0]["value"] = [1, 2.5]
    assert "J = [1 2.5];" in render_params(spec)

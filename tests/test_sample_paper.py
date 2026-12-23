import json
import sys

import pytest
from pypdf import PdfReader

from engine.metrics import compute
from helpers import ROOT

sys.path.insert(0, str(ROOT / "tests" / "sample"))
import make_paper  # noqa: E402

EXPECTED = json.loads((ROOT / "tests/sample/expected.json").read_text(encoding="utf-8"))


def test_printed_numbers_match_the_analytic_solution():
    (to, yo), (tc, yc) = make_paper.responses()
    r = EXPECTED["results"]
    assert compute("final", to, yo) == pytest.approx(r["open_final"], rel=1e-3)
    assert compute("settling_time_2pct", to, yo) == pytest.approx(r["open_settling"], rel=1e-3)
    assert compute("final", tc, yc) == pytest.approx(r["closed_final"], rel=2e-3)
    assert compute("overshoot_pct", tc, yc) == pytest.approx(r["closed_overshoot"], rel=5e-3)
    assert compute("settling_time_2pct", tc, yc) == pytest.approx(r["closed_settling"], rel=5e-3)


def test_table_matches_expected():
    assert {p[0]: float(p[2]) for p in make_paper.PARAMETERS} == {k: v[0] for k, v in EXPECTED["parameters"].items()}


@pytest.mark.parametrize("omit,rows", [(None, 1), ("J", 0)])
def test_pdf(tmp_path, omit, rows):
    make_paper.build(tmp_path / "a.pdf", omit)
    pages = [p.extract_text() for p in PdfReader(tmp_path / "a.pdf").pages]
    assert len(pages) == 3 and "Synthetic test document" in pages[0]
    assert pages[1].count("Moment of inertia") == rows

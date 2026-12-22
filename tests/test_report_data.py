import json
import re

import numpy as np
import pytest

import sample_data as sd
from driver import FAIL, PASS, Driver
from engine.report_data import StaleResults, build
from helpers import write
from test_compare import write_csv

ROW = {"id": "c1", "type": "curve", "required": True, "read_from_figure": True, "expected": None, "actual": None,
       "error": 0.02, "tolerance": 0.1, "passed": True, "reason": ""}
ISSUES = [{"severity": s, "description": s, "evidence": "x"} for s in ("minor", "critical", "major")]


def spec():
    s = sd.fresh(sd.SPEC)
    s["parameters"][0]["source"] = {"type": "assumption", "reason": "bài không ghi"}
    s["parameters"][1]["source"] = {"type": "derived", "formula": "0.1*1"}
    s["criteria"].append({"id": "c1", "target": "t1", "type": "curve", "required": True, "read_from_figure": True,
                          "scenario": "ol", "signal": "omega", "points": [[0, 0], [5, 0.1]], "tolerance": 0.1})
    return s


@pytest.fixture
def d(tmp_path, monkeypatch):
    d = Driver(tmp_path, monkeypatch)
    monkeypatch.setitem(sd.__dict__, "SPEC", spec())
    monkeypatch.setitem(sd.__dict__, "EVALUATION", {**sd.EVALUATION, "issues": ISSUES})
    return d


@pytest.fixture
def finished(d):
    d.at("N8", verify=[{**PASS, "c3": {"passed": True, "criteria": [ROW]}}])
    t = np.linspace(0, 5, 50)
    for sc in ("ol", "cl"):
        write_csv(d.run.run_dir / "results" / "1" / sc / "omega.csv", t, omega=t / 50)
    return d.run


def test_every_parameter_has_provenance(finished):
    for p in build(finished)["parameters"]:
        assert re.search(r"trang \d+|Giả định|Suy ra", p["source_text"])


def test_verdict_and_issue_order(finished):
    data = build(finished)
    assert data["verdict"] == "Tái hiện được"
    assert [i["severity"] for i in data["issues"]] == ["critical", "major", "minor"]
    assert [a["symbol"] for a in data["assumptions"]] == ["J"]


def test_figure_read_values_flagged(finished):
    assert any(c["read_from_figure"] for c in build(finished)["criteria"])


def test_evaluation_edited_after_approval_goes_back_to_g4(finished):
    from engine import graph
    write(finished, "evaluation.json", sd.fresh({**sd.EVALUATION, "issues": []}))
    assert graph.advance(finished).state == "G4"


def test_figures_exist(finished):
    figures = build(finished)["figures"]
    assert {f["id"] for f in figures} == {"scenario_ol", "scenario_cl", "criterion_c1"}
    for f in figures:
        assert (finished.run_dir / "report" / f["file"]).read_bytes().startswith(b"\x89PNG")


def test_deliverables(finished):
    folder = finished.run_dir / "deliverables"
    build(finished)
    assert {p.name for p in folder.iterdir()} >= {"dc_open.slx", "dc_closed.slx", "spec.json", "run_spec.json", "run_all.m", "ge_run.m"}
    script = (folder / "run_all.m").read_text(encoding="utf-8")
    assert "mfilename" in script and ":" + "\\" not in script and str(finished.run_dir) not in script
    (finished.run_dir / "report" / "report.docx").write_bytes(b"x")
    (finished.run_dir / "report" / "report.pdf").write_bytes(b"x")
    assert build(finished)["not_stated"] == sd.CARD["not_stated"]
    assert (folder / "report.docx").exists() and (folder / "report.pdf").exists()


def test_failed_before_any_simulation(d):
    d.at("G3", verify=[FAIL] * 4).say("G3 DỪNG")
    d.at("N8")
    data = build(d.run)
    assert data["verdict"] == "Không tái hiện được"
    assert data["criteria"] == [] and data["figures"] == [] and data["c2_errors"]


def test_unapproved_is_labelled(d):
    d.at("G4").say("G4 DỪNG")
    assert "chưa được duyệt" in build(d.run)["status_text"]


@pytest.mark.parametrize("what", ["model", "spec"])
def test_stale_results_refused(finished, what):
    if what == "model":
        (finished.run_dir / "model" / "dc_open.slx").write_bytes(b"khac")
    else:
        write(finished, "spec.json", sd.CARD)
    with pytest.raises(StaleResults):
        build(finished)


def test_cli_only_at_n8(d):
    from test_graph_cli import cli
    root = d.root
    assert cli(root, "report-data").returncode != 0
    d.at("N8")
    r = cli(root, "report-data")
    assert r.returncode == 0, r.stderr
    saved = json.loads((d.run.run_dir / "report" / "report_data.json").read_text(encoding="utf-8"))
    assert saved["topic"] == "Chủ đề thử"

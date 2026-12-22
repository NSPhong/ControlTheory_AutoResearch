import json

import pytest

import sample_data as sd
from driver import FAIL, PASS, PDF, Driver
from engine import graph, state
from engine.matlab_runner import InfraError
from helpers import write


@pytest.fixture
def d(tmp_path, monkeypatch):
    return Driver(tmp_path, monkeypatch)


def visited(run):
    return [h["to"] for h in run.history]


def test_success(d, tmp_path):
    d.at("DONE")
    assert d.run.outcome == "reproduced"
    assert state.active_run(tmp_path) is None
    assert visited(d.run) == ["N1", "G1", "WAIT_PDF", "N2", "N3", "N4", "G2", "N5", "N7", "G4", "N8", "DONE"]


def test_provided_pdf_skips_search(tmp_path, monkeypatch):
    pdf = tmp_path / "Bài báo 1.pdf"
    pdf.write_bytes(PDF)
    d = Driver(tmp_path, monkeypatch)
    write(d.run, "brief.json", {**sd.BRIEF, "provided_pdfs": [str(pdf)]})
    assert d.advance().state == "G1"
    candidates = json.loads((d.run.run_dir / "candidates.json").read_text(encoding="utf-8"))
    assert candidates["main"] == "Bai_bao_1"
    assert (d.run.run_dir / "papers/Bai_bao_1/paper.pdf").read_bytes() == PDF
    d.say("DUYỆT G1")
    assert d.advance().state == "N2"


def test_provided_pdf_not_found(d):
    write(d.run, "brief.json", {**sd.BRIEF, "provided_pdfs": ["khong/co.pdf"]})
    r = d.advance()
    assert not r.moved and "khong/co.pdf" in r.message


def test_missing_or_bad_output_does_not_move(d):
    assert not d.advance().moved
    write(d.run, "brief.json", {"topic": "x"})
    r = d.advance()
    assert not r.moved and "domain" in r.message


def test_g1_choose_other_paper(d):
    d.at("N1")
    second = {**sd.CANDIDATES["papers"][0], "id": "khac", "read": False}
    write(d.run, "candidates.json", {**sd.CANDIDATES, "papers": [*sd.CANDIDATES["papers"], second]})
    d.advance()
    r = d.say("DUYỆT G1 khong_co")
    assert not r.moved and "khong_co" in r.message
    assert d.say("DUYỆT G1 khac").state == "WAIT_PDF"
    assert d.run.main_paper == "khac"


def test_waits_for_pdf_then_takes_it_from_inbox(d, tmp_path):
    d.at("WAIT_PDF")
    r = d.advance()
    assert not r.moved and "inbox" in r.message
    inbox = tmp_path / "inbox" / "dcmotor.pdf"
    inbox.parent.mkdir(exist_ok=True)
    inbox.write_bytes(b"<html>login</html>")
    r = d.advance()
    assert not r.moved and "không phải PDF" in r.message
    inbox.write_bytes(PDF)
    assert d.advance().state == "N2" and not inbox.exists()


def test_change_paper(d):
    assert d.at("WAIT_PDF").say("ĐỔI BÀI").state == "G1"


def test_c1_reread_needs_a_new_reading(d):
    d.at("N2")
    card = sd.fresh(sd.CARD)
    card["parameters"] = [p for p in card["parameters"] if p["symbol"] != "J"]
    card["not_stated"] = ["solver"]
    write(d.run, "papers/dcmotor/card.json", card)
    d.advance()
    d.work()
    r = d.advance()
    assert r.state == "N2" and "J" in r.message
    assert not d.advance().moved
    write(d.run, "papers/dcmotor/card.json", card)
    d.advance()
    assert not d.advance().moved
    check = sd.fresh(sd.CHECK)
    check["parameters"] = [p for p in check["parameters"] if p["symbol"] != "J"]
    write(d.run, "papers/dcmotor/check.json", check)
    assert d.advance().state == "N4"
    issues = json.loads((d.run.run_dir / "open_issues.json").read_text(encoding="utf-8"))
    assert issues["missing"] == ["J"] and issues["not_stated"] == card["not_stated"] == ["solver"]
    d.work()
    r = d.advance()
    assert not r.moved and "J" in r.message


def test_card_of_another_paper_refused(d):
    d.at("N2")
    write(d.run, "papers/dcmotor/card.json", {**sd.CARD, "paper_id": "khac"})
    assert not d.advance().moved


def test_n4_writes_documents_for_the_user(d):
    d.at("G2")
    assert "## Tham số" in (d.run.run_dir / "spec.md").read_text(encoding="utf-8")
    assert "J = 0.01" in (d.run.run_dir / "model" / "params.m").read_text(encoding="utf-8")


def test_reject_g2_and_reread(d):
    r = d.at("G2").say("TỪ CHỐI G2: sai đơn vị")
    assert r.state == "N4" and "sai đơn vị" in r.message
    assert not d.advance().moved
    assert d.at("G2").say("G2 ĐỌC LẠI: trang 3").state == "N2"


def test_g2_refuses_spec_the_user_has_not_seen(d):
    d.at("G2")
    spec = sd.fresh(sd.SPEC)
    spec["parameters"][0].update(value=0.77, source={"type": "assumption", "reason": "x"})
    write(d.run, "spec.json", spec)
    r = d.say("DUYỆT G2")
    assert not r.moved and "spec.md" in r.message
    assert "0.77" in (d.run.run_dir / "spec.md").read_text(encoding="utf-8")
    assert d.say("DUYỆT G2").state == "N5"


def test_three_repairs_then_g3(d):
    d.at("G3", verify=[FAIL] * 4)
    assert d.verify_calls == 4


def test_same_model_does_not_burn_a_repair(d):
    d.at("N5")
    d.queue = [FAIL]
    d.work().advance()
    r = d.advance()
    assert not r.moved and d.run.repairs_used == 1 and d.verify_calls == 1


@pytest.mark.parametrize("command,after", [
    ("G3 SỬA TIẾP", "N5"), ("G3 ĐỔI GIẢ ĐỊNH", "N4"), ("G3 DỪNG", "N7")])
def test_g3_choices(d, command, after):
    assert d.at("G3", verify=[FAIL] * 4).say(command).state == after


def test_continue_then_pass(d):
    d.at("G3", verify=[FAIL] * 4).say("G3 SỬA TIẾP")
    assert d.work().advance().state == "N7"


def test_change_assumption_requires_g2_again(d):
    d.at("G3", verify=[FAIL] * 4).say("G3 ĐỔI GIẢ ĐỊNH")
    assert d.work().advance().state == "G2"


def test_stop_still_evaluated_and_reported(d):
    d.at("G3", verify=[FAIL] * 4).say("G3 DỪNG")
    d.at("DONE")
    assert d.run.outcome == "not_reproduced"


def test_old_evaluation_is_not_reused(d):
    d.at("G4").say("TỪ CHỐI G4: thiếu nhiễu tải")
    d.at("N7")
    assert not d.advance().moved


def test_missing_model(d):
    r = d.at("N5").advance()
    assert not r.moved and "dc_open.slx" in r.message and d.verify_calls == 0


@pytest.mark.parametrize("where", ["N5", "N7", "G4", "N8"])
def test_spec_edit_returns_to_g2(d, where):
    d.at(where)
    spec = sd.fresh(sd.SPEC)
    spec["parameters"][0].update(value=0.02, source={"type": "assumption", "reason": "x"})
    write(d.run, "spec.json", spec)
    r = d.advance()
    assert r.state == "G2" and "0.02" in (d.run.run_dir / "spec.md").read_text(encoding="utf-8")


def test_infra_error_keeps_state_and_budget(d):
    d.at("N5").work()
    d.queue = [InfraError("hết license", d.run.run_dir / "matlab.log")]
    r = d.advance()
    assert not r.moved and "hết license" in r.message and "matlab.log" in r.message
    assert (d.state, d.run.repairs_used) == ("N5", 0)


def test_advance_at_gate_without_approval(d):
    r = d.at("G2").advance()
    assert not r.moved and "DUYỆT G2" in r.message


def test_report_must_be_a_word_file(d):
    d.at("N8")
    (d.run.run_dir / "report").mkdir()
    (d.run.run_dir / "report" / "report.docx").write_text("x")
    assert not d.advance().moved


def test_revise_spec(d):
    d.at("N5")
    assert graph.revise_spec(d.run, "thiếu ma sát").state == "N4"


def test_pass_message_reports_criteria(d):
    d.at("N5").work()
    assert "đạt" in d.advance().message.lower()
    assert PASS["passed"]


@pytest.mark.parametrize("where", ["N7", "G4", "N8"])
def test_model_edit_after_verification_returns_to_n5(d, where):
    d.at(where).change_model()
    assert d.advance().state == "N5" and d.run.outcome is None
    calls = d.verify_calls
    d.advance()
    assert d.verify_calls == calls + 1 and d.state == "N7"


def test_passing_result_is_reused_when_nothing_changed(d):
    d.at("G4").say("TỪ CHỐI G4: viết thêm hạn chế")
    d.at("N5")
    calls = d.verify_calls
    r = d.advance()
    assert r.state == "N7" and d.verify_calls == calls and d.run.outcome == "reproduced"


def test_old_decision_is_void_after_the_state_changes(d):
    from engine import approvals
    d.at("G3", verify=[FAIL] * 4)
    approvals.record(d.run, approvals.parse("G3 DỪNG"))
    spec = sd.fresh(sd.SPEC)
    spec["scenarios"][0]["stop_time"] = 11
    write(d.run, "spec.json", spec)
    assert d.advance().state == "G2"
    d.say("DUYỆT G2")
    d.queue = [FAIL] * 4
    while d.run.state == "N5":
        d.work().advance()
    assert d.run.state == "G3" and not d.advance().moved


def test_doubtful_equation_and_low_confidence_reach_the_user(d):
    d.at("N2")
    card, check = sd.fresh(sd.CARD), sd.fresh(sd.CHECK)
    card["parameters"][3]["confidence"] = "low"
    check["equations"][1].update(latex_correct=False, comment="dấu phải là cộng")
    for _ in range(2):
        write(d.run, "papers/dcmotor/card.json", card)
        d.advance()
        write(d.run, "papers/dcmotor/check.json", check)
        d.advance()
    d.at("G2")
    md = (d.run.run_dir / "spec.md").read_text(encoding="utf-8")
    assert "dấu phải là cộng" in md and "- R" in md


def test_invented_value_is_stopped_at_n4(d):
    d.at("N4")
    spec = sd.fresh(sd.SPEC)
    spec["parameters"][0]["value"] = 0.02
    write(d.run, "spec.json", spec)
    r = d.advance()
    assert not r.moved and "J" in r.message


def test_locked_pdf_is_explained(d, monkeypatch):
    from engine import pdf
    d.at("WAIT_PDF").work()

    def locked(_):
        raise pdf.SplitError("có khóa")
    monkeypatch.setattr(pdf, "split", locked)
    r = d.advance()
    assert not r.moved and "có khóa" in r.message

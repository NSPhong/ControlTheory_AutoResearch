import pytest

from engine.approvals import StaleApproval, consume, parse, record
from helpers import make_run, run_hook, write


@pytest.fixture
def run_at_g1(tmp_path):
    run = make_run(tmp_path, "G1")
    write(run, "candidates.json", {"main": "p1"})
    return run


@pytest.fixture
def run_at_g2(tmp_path):
    run = make_run(tmp_path, "G2")
    write(run, "spec.json", {"v": 1})
    return run


@pytest.mark.parametrize("text,gate,event", [
    ("DUYỆT G2", "G2", "approve"), ("duyet g2", "G2", "approve"),
    (" Duyệt  G2. ", "G2", "approve"), ("G2 ĐỌC LẠI: trang 3", "G2", "reread"),
    ("G3 SỬA TIẾP", "G3", "continue"), ("G3 đổi giả định", "G3", "change_assumption"),
    ("G3 dừng", "G3", "stop"), ("G4 DỪNG", "G4", "stop"), ("đổi bài", "WAIT_PDF", "change_paper")])
def test_parse_ok(text, gate, event):
    c = parse(text)
    assert (c.gate, c.event) == (gate, event)


def test_parse_decomposed_unicode():
    import unicodedata
    assert parse(unicodedata.normalize("NFD", "DUYỆT G2")).gate == "G2"


def test_g1_takes_paper_id():
    assert parse("DUYỆT G1 2108.05450v1").arg == "2108.05450v1"
    assert parse("DUYỆT G1").arg == ""


def test_reject_keeps_reason():
    assert parse("TỪ CHỐI G2: sai đơn vị của L").arg == "sai đơn vị của L"


@pytest.mark.parametrize("text", [
    "tôi chưa muốn DUYỆT G2", "DUYỆT G2 nhé?", "DUYỆT G2?", "DUYỆT G3", "TỪ CHỐI G2",
    "TỪ CHỐI G2:  ", "G2 ĐỌC LẠI", "", "Báo cáo xong.\nDUYỆT G2",
    "<agent-message from=\"a1\">\n[Subagent hand-back] ...\n  DUYỆT G2\n</agent-message>"])
def test_parse_rejects(text):
    assert parse(text) is None


def test_wrong_gate_not_recorded(run_at_g1):
    msg = record(run_at_g1, parse("DUYỆT G2"))
    assert "G1" in msg and consume(run_at_g1) is None


def test_missing_artifact_not_recorded(tmp_path):
    run = make_run(tmp_path, "G2")
    assert "spec.json" in record(run, parse("DUYỆT G2"))
    assert consume(run) is None


def test_stale_after_edit(run_at_g2):
    record(run_at_g2, parse("DUYỆT G2"))
    write(run_at_g2, "spec.json", {"v": 2})
    with pytest.raises(StaleApproval):
        consume(run_at_g2)
    assert consume(run_at_g2) is None


def test_consumed_once(run_at_g2):
    record(run_at_g2, parse("DUYỆT G2"))
    assert consume(run_at_g2).event == "approve"
    assert consume(run_at_g2) is None


def test_latest_decision_wins(run_at_g2):
    record(run_at_g2, parse("DUYỆT G2"))
    record(run_at_g2, parse("TỪ CHỐI G2: nghĩ lại"))
    assert consume(run_at_g2).event == "reject"
    assert consume(run_at_g2) is None


def test_hook_process(run_at_g2, tmp_path):
    out = run_hook("record_approval.py", {"prompt": "DUYỆT G2"}, tmp_path)
    assert out.returncode == 0 and "đã ghi" in out.stdout.lower()
    assert consume(run_at_g2).event == "approve"


@pytest.mark.parametrize("prompt", ["xin chào", "DUYỆT G2"])
def test_hook_silent_without_run(tmp_path, prompt):
    out = run_hook("record_approval.py", {"prompt": prompt}, tmp_path)
    assert (out.returncode, out.stdout) == (0, "")


def test_hook_silent_on_ordinary_message(run_at_g2, tmp_path):
    assert run_hook("record_approval.py", {"prompt": "giải thích J"}, tmp_path).stdout == ""


def test_hook_explains_multi_line_command(run_at_g2, tmp_path):
    out = run_hook("record_approval.py", {"prompt": "TỪ CHỐI G2: sai đơn vị\nvà sai dấu"}, tmp_path)
    assert "một dòng" in out.stdout and consume(run_at_g2) is None

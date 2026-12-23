import pytest

from engine import state
from engine.state import RunState
from helpers import make_run


def test_g2_approve_resets_repairs(tmp_path):
    r = make_run(tmp_path, "G2", repairs_used=2, repairs_max=6)
    r.apply("approve")
    assert (r.state, r.repairs_used, r.repairs_max) == ("N5", 0, 3)


def test_continue_adds_three(tmp_path):
    r = make_run(tmp_path, "G3", repairs_used=3)
    r.apply("continue")
    assert (r.state, r.repairs_max) == ("N5", 6)


def test_reread_counters(tmp_path):
    r = make_run(tmp_path, "N3")
    r.apply("c1_reread")
    assert (r.state, r.c1_reread_done) == ("N2", True)
    r = make_run(tmp_path, "G2", c1_reread_done=True)
    r.apply("reread")
    assert (r.state, r.c1_reread_done) == ("N2", False)


def test_new_paper_gets_its_own_reread(tmp_path):
    r = make_run(tmp_path, "G1", c1_reread_done=True)
    r.apply("approve")
    assert r.c1_reread_done is False


def test_verify_fail_uses_one_repair(tmp_path):
    r = make_run(tmp_path, "N5")
    r.apply("verify_fail")
    assert (r.state, r.repairs_used) == ("N5", 1)


@pytest.mark.parametrize("start,event,outcome", [
    ("N5", "verify_pass", "reproduced"), ("G3", "stop", "not_reproduced")])
def test_outcome(tmp_path, start, event, outcome):
    r = make_run(tmp_path, start)
    r.apply(event)
    assert r.outcome == outcome


def test_g4_stop_marks_unapproved(tmp_path):
    r = make_run(tmp_path, "G4", outcome="reproduced")
    r.apply("stop")
    assert r.outcome == "reproduced_unapproved"


def test_returning_to_spec_clears_outcome(tmp_path):
    r = make_run(tmp_path, "G4", outcome="reproduced")
    r.apply("reject")
    assert r.outcome is None


def test_reload_after_crash(tmp_path):
    r = make_run(tmp_path, "N5")
    r.apply("verify_fail", "lệch 12%")
    loaded = RunState.load(r.run_dir)
    assert loaded == r
    assert loaded.history[-1]["note"] == "lệch 12%"


def test_active_run(tmp_path):
    assert state.active_run(tmp_path) is None
    r = make_run(tmp_path)
    assert state.active_run(tmp_path) == r


def test_same_topic_same_day_gets_new_folder(tmp_path):
    a, b = make_run(tmp_path), make_run(tmp_path)
    assert a.run_dir != b.run_dir
    assert a.run_dir.name.isascii() and "chu_de_thu" in a.run_dir.name

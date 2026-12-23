import pytest

from engine.transitions import EDGES, InvalidTransition, mermaid, next_state


def test_happy_path():
    s = "N0"
    for e in ["need_search", "done", "approve", "pdf_ready", "done", "c1_pass",
              "done", "approve", "verify_pass", "done", "approve", "done"]:
        s = next_state(s, e)
    assert s == "DONE"


def test_cannot_skip_g2():
    with pytest.raises(InvalidTransition):
        next_state("N4", "approve")


def test_no_path_reaches_n5_without_g2():
    into_n5 = {src for (src, _), dst in EDGES.items() if dst == "N5"}
    assert into_n5 == {"G2", "N5", "G3", "N7", "G4", "N8"}


def test_nothing_before_g2_reaches_n5_without_g2():
    reach, stack = set(), ["N0"]
    while stack:
        s = stack.pop()
        for (src, _), dst in EDGES.items():
            if src == s and src != "G2" and dst not in reach:
                reach.add(dst)
                stack.append(dst)
    assert reach.isdisjoint({"N5", "G3", "N7", "G4", "N8", "DONE"})


def test_every_state_reaches_done():
    good, grew = {"DONE"}, True
    while grew:
        new = {src for (src, _), dst in EDGES.items() if dst in good} - good
        good, grew = good | new, bool(new)
    assert {s for s, _ in EDGES} - good == set()


def test_mermaid_shows_edges():
    assert "G2 -->|approve| N5" in mermaid()

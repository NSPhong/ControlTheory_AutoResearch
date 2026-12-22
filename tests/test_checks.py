import json

import pytest

import sample_data as sd
from engine import checks
from engine.checks import check_c1, make_check_request

NO_ISSUES = {"missing": [], "conflicts": []}
READINGS = {"dcmotor": [sd.CARD, sd.CHECK]}


def check_spec(spec, issues, readings=READINGS):
    return checks.check_spec(spec, issues, readings)


@pytest.fixture
def card():
    return sd.fresh(sd.CARD)


@pytest.fixture
def check():
    return sd.fresh(sd.CHECK)


@pytest.fixture
def spec():
    return sd.fresh(sd.SPEC)


def param(data, symbol):
    return next(p for p in data["parameters"] if p["symbol"] == symbol)


def drop(data, symbol):
    data["parameters"].remove(param(data, symbol))


def test_clean_reading_passes(card, check):
    assert check_c1(card, check, False) == {"event": "c1_pass", "missing": [], "conflicts": [], "bad_equations": []}


@pytest.mark.parametrize("reread,event", [(False, "c1_reread"), (True, "c1_pass")])
def test_missing_symbol(card, check, reread, event):
    drop(card, "J")
    drop(check, "J")
    r = check_c1(card, check, reread)
    assert r["event"] == event and r["missing"] == ["J"]


def test_disagreement_detected(card, check):
    param(check, "L")["value"] = 0.05
    r = check_c1(card, check, False)
    assert r["event"] == "c1_reread"
    assert r["conflicts"] == [{"symbol": "L", "first": "0.5 H", "second": "0.05 H"}]


def test_unit_disagreement_detected(card, check):
    param(check, "L")["unit"] = "mH"
    assert check_c1(card, check, False)["conflicts"]


@pytest.mark.parametrize("symbol,unit", [("R", "Ω"), ("J", "kg·m^2"), ("b", "N m s")])
def test_same_unit_written_differently(card, check, symbol, unit):
    param(check, symbol)["unit"] = unit
    assert not check_c1(card, check, False)["conflicts"]


def test_second_reader_cannot_find_value(card, check):
    param(check, "K").update(value=None, page=None)
    assert "không thấy" in check_c1(card, check, False)["conflicts"][0]["second"]


def test_second_reader_finds_missing_value(card, check):
    drop(card, "J")
    r = check_c1(card, check, False)
    assert r["conflicts"][0]["symbol"] == "J"


def test_matrix_values_compared(card, check):
    param(card, "K")["value"] = [[1, 2], [3, 4]]
    param(check, "K")["value"] = [[1, 2], [3, 5]]
    assert check_c1(card, check, False)["conflicts"]
    param(check, "K")["value"] = [1, 2]
    assert check_c1(card, check, False)["conflicts"]


def test_wrong_equation(card, check):
    check["equations"][1]["latex_correct"] = False
    r = check_c1(card, check, False)
    assert r["event"] == "c1_reread" and r["bad_equations"] == ["e2"]


def test_unchecked_equation_is_not_accepted(card, check):
    del check["equations"][0]
    assert check_c1(card, check, False)["bad_equations"] == ["e1"]


def test_no_reference_result(card, check):
    card["reference_results"] = []
    assert check_c1(card, check, False)["event"] == "c1_no_reference"


def test_request_keeps_description(card):
    param(card, "K")["description"] = "hằng số mô-men"
    assert "hằng số mô-men" in str(make_check_request(card))


def test_request_hides_values(card):
    drop(card, "J")
    request = make_check_request(card)
    assert all("value" not in p and "unit" not in p for p in request["parameters"])
    assert "J" in {p["symbol"] for p in request["parameters"]}
    assert "0.0999" not in json.dumps(request)


def test_good_spec(spec):
    assert check_spec(spec, NO_ISSUES) == []


def test_missing_must_not_be_blamed_on_paper(spec):
    card, check = sd.fresh(sd.CARD), sd.fresh(sd.CHECK)
    drop(card, "J")
    drop(check, "J")
    issues, readings = {"missing": ["J"], "conflicts": []}, {"dcmotor": [card, check]}
    assert any("J" in e for e in check_spec(spec, issues, readings))
    param(spec, "J")["source"] = {"type": "assumption", "reason": "x"}
    assert check_spec(spec, issues, readings) == []


def test_missing_symbol_cannot_be_dropped_silently(spec):
    issues = {"missing": ["Tl"], "conflicts": []}
    assert any("Tl" in e for e in check_spec(spec, issues))
    spec["unused_symbols"] = [{"symbol": "Tl", "reason": "không tải"}]
    assert check_spec(spec, issues) == []


def test_value_found_only_by_second_reader_is_accepted(spec):
    card = sd.fresh(sd.CARD)
    drop(card, "J")
    issues = {"missing": ["J"], "conflicts": [{"symbol": "J", "first": "không thấy", "second": "0.01 kg.m^2"}]}
    assert check_spec(spec, issues, {"dcmotor": [card, sd.CHECK]}) == []


@pytest.mark.parametrize("field,value", [("value", 0.02), ("unit", "g.m^2")])
def test_paper_value_must_match_what_was_read(spec, field, value):
    param(spec, "J")[field] = value
    assert any("J" in e and "0.01" in e for e in check_spec(spec, NO_ISSUES))


def test_paper_page_and_paper_must_exist(spec):
    param(spec, "J")["source"]["page"] = 99
    param(spec, "R")["source"]["paper_id"] = "khong_ton_tai"
    errors = check_spec(spec, NO_ISSUES)
    assert len(errors) == 2 and "99" in errors[0] and "khong_ton_tai" in errors[1]


@pytest.mark.parametrize("value", [[1, [2, 3]], [[1, 2], [3]]])
def test_ragged_matrix(spec, value):
    param(spec, "J").update(value=value, source={"type": "assumption", "reason": "x"})
    assert any("ma trận" in e for e in check_spec(spec, NO_ISSUES))


@pytest.mark.parametrize("outputs", [["omega", "2x"], ["omega", "Omega"]])
def test_signal_names_must_be_safe_file_names(spec, outputs):
    spec["scenarios"][0]["outputs"] = outputs
    assert len(check_spec(spec, NO_ISSUES)) == 1


def test_conflict_needs_alternatives(spec):
    issues = {"missing": [], "conflicts": [{"symbol": "L", "first": "0.5 H", "second": "0.05 H"}]}
    assert any("L" in e for e in check_spec(spec, issues))
    param(spec, "L")["alternatives"] = [0.05]
    assert check_spec(spec, issues) == []


def test_names_and_references(spec):
    param(spec, "J")["matlab_name"] = "2J"
    spec["criteria"][0]["scenario"] = "khong_co"
    assert len(check_spec(spec, NO_ISSUES)) == 2


@pytest.mark.parametrize("name", ["b", "end", "ge_seed"])
def test_duplicate_or_reserved_name(spec, name):
    param(spec, "J")["matlab_name"] = name
    assert len(check_spec(spec, NO_ISSUES)) == 1


def test_other_broken_references(spec):
    spec["scenarios"][0]["overrides"] = {"Vref": 1}
    spec["criteria"][0]["signal"] = "theta"
    spec["criteria"][1]["target"] = "t9"
    spec["scenarios"][1]["model"] = "dc closed"
    assert len(check_spec(spec, NO_ISSUES)) == 4


def test_duplicate_scenario_folder(spec):
    spec["scenarios"][1]["id"] = "OL"
    for c in spec["criteria"]:
        c["scenario"] = "OL"
    assert any("trùng" in e for e in check_spec(spec, NO_ISSUES))


def test_needs_a_required_criterion(spec):
    for c in spec["criteria"]:
        c["required"] = False
    assert any("bắt buộc" in e for e in check_spec(spec, NO_ISSUES))

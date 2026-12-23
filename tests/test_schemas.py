import json

import pytest

import sample_data as sd
from engine.schemas import SchemaError, validate

VALID = {"brief": sd.BRIEF, "candidates": sd.CANDIDATES, "card": sd.CARD, "check": sd.CHECK,
         "spec": sd.SPEC, "evaluation": sd.EVALUATION}


def save(tmp_path, data):
    path = tmp_path / "x.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.mark.parametrize("kind", VALID)
def test_samples_are_valid(kind, tmp_path):
    assert validate(kind, save(tmp_path, VALID[kind])) == VALID[kind]


def test_missing_file(tmp_path):
    with pytest.raises(SchemaError, match="spec.json"):
        validate("spec", tmp_path / "spec.json")


def test_broken_json(tmp_path):
    path = tmp_path / "x.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(SchemaError):
        validate("brief", path)


def papers(n, read):
    base = sd.CANDIDATES["papers"][0]
    return {"main": "p0", "papers": [{**base, "id": f"p{i}", "read": i < read} for i in range(n)]}


@pytest.mark.parametrize("n,read,ok", [(10, 5, True), (11, 5, False), (10, 6, False)])
def test_paper_limits(tmp_path, n, read, ok):
    path = save(tmp_path, papers(n, read))
    if ok:
        validate("candidates", path)
    else:
        with pytest.raises(SchemaError):
            validate("candidates", path)


def test_main_must_be_listed_and_read(tmp_path):
    with pytest.raises(SchemaError, match="main"):
        validate("candidates", save(tmp_path, {**papers(2, 1), "main": "khac"}))
    with pytest.raises(SchemaError, match="main"):
        validate("candidates", save(tmp_path, {**papers(2, 1), "main": "p1"}))


@pytest.mark.parametrize("bad", ["../x", "a/b", "a b", ""])
def test_paper_id_is_a_safe_folder_name(tmp_path, bad):
    data = papers(1, 1)
    data["main"] = data["papers"][0]["id"] = bad
    with pytest.raises(SchemaError):
        validate("candidates", save(tmp_path, data))


def test_near_zero_needs_absolute_tolerance(tmp_path):
    spec = sd.fresh(sd.SPEC)
    spec["criteria"][0]["expected"] = 0
    with pytest.raises(SchemaError, match="abs_tolerance"):
        validate("spec", save(tmp_path, spec))


def test_source_type_is_checked(tmp_path):
    spec = sd.fresh(sd.SPEC)
    spec["parameters"][0]["source"] = {"type": "guess"}
    with pytest.raises(SchemaError):
        validate("spec", save(tmp_path, spec))


def test_nan_is_not_a_number(tmp_path):
    spec = sd.fresh(sd.SPEC)
    spec["parameters"][0]["value"] = float("nan")
    with pytest.raises(SchemaError):
        validate("spec", save(tmp_path, spec))


def test_tolerance_is_a_fraction(tmp_path):
    spec = sd.fresh(sd.SPEC)
    spec["criteria"][0]["tolerance"] = 5
    with pytest.raises(SchemaError):
        validate("spec", save(tmp_path, spec))

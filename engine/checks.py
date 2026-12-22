"""Cổng C1, kiểm tra đặc tả, và cổng C2."""

import re

import numpy as np


def check_c2(report: dict) -> dict:
    """Mô hình có đúng đặc tả và chạy được không."""
    errors = [f"Lỗi biên dịch: {e}" for e in report["errors"]]
    if not report["compile_ok"] and not errors:
        errors.append("Mô hình không biên dịch được")
    errors += [f"Cổng vào chưa nối: {b}" for b in report["unconnected"]]
    errors += [f"Tham số {p} có trong đặc tả nhưng không khối nào dùng; có thể đã viết thẳng số vào khối"
               for p in report["unused_params"]]
    errors += [f"Tham số {p} bị giá trị trong model workspace che mất" for p in report["shadowed_params"]]
    for s in report["scenarios"]:
        if s["timed_out"]:
            errors.append(f"Kịch bản {s['id']} chạy quá thời gian cho phép")
        elif not s["ok"]:
            errors.append(f"Kịch bản {s['id']} lỗi: {s['error']}")
    warnings = [f"Số viết thẳng trong khối: {x}" for x in report["literals"]]
    return {"passed": not errors, "errors": errors, "warnings": warnings}


NOT_FOUND = "không thấy"
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,62}")
_RESERVED = {"ge_seed", "break", "case", "catch", "classdef", "continue", "else", "elseif", "end", "for",
             "function", "global", "if", "otherwise", "parfor", "persistent", "return", "spmd", "switch",
             "try", "while"}


def _unknown_symbols(card: dict) -> list[str]:
    known = {p["symbol"] for p in card["parameters"]} | set(card["variables"])
    used = [s for e in card["equations"] for s in e["symbols"]]
    return [s for s in dict.fromkeys(used) if s not in known]


def make_check_request(card: dict) -> dict:
    """Việc cho người đọc thứ hai. Không chứa giá trị của người đọc thứ nhất."""
    symbols = [{"symbol": p["symbol"], "page_hint": p["page"]} for p in card["parameters"]]
    symbols += [{"symbol": s, "page_hint": None} for s in _unknown_symbols(card)]
    return {"paper_id": card["paper_id"], "parameters": symbols,
            "equations": [{k: e[k] for k in ("id", "latex", "page")} for e in card["equations"]]}


def _unit(text: str) -> str:
    text = re.sub(r"[·⋅*\s]+", ".", text.strip()).replace("Ω", "ohm").replace("Ω", "ohm").replace("µ", "μ")
    return text.replace("²", "^2").replace("³", "^3")


def _same_value(a, b) -> bool:
    try:
        a, b = np.asarray(a, float), np.asarray(b, float)
    except ValueError:
        return a == b
    return a.shape == b.shape and bool(np.allclose(a, b, rtol=1e-6, atol=0))


def _show(p: dict | None) -> str:
    return NOT_FOUND if p is None or p["value"] is None else f"{p['value']} {p['unit']}".strip()


def check_c1(card: dict, check: dict, reread_done: bool) -> dict:
    first = {p["symbol"]: p for p in card["parameters"]}
    second = {p["symbol"]: p for p in check["parameters"]}
    conflicts = []
    for symbol in dict.fromkeys([*first, *second]):
        a, b = first.get(symbol), second.get(symbol)
        shown = _show(a), _show(b)
        if shown == (NOT_FOUND, NOT_FOUND):
            continue
        agree = NOT_FOUND not in shown and _same_value(a["value"], b["value"]) and _unit(a["unit"]) == _unit(b["unit"])
        if not agree:
            conflicts.append({"symbol": symbol, "first": shown[0], "second": shown[1]})
    confirmed = {e["id"] for e in check["equations"] if e["latex_correct"]}
    bad = [e["id"] for e in card["equations"] if e["id"] not in confirmed]
    missing = _unknown_symbols(card)
    if not card["reference_results"]:
        event = "c1_no_reference"
    elif (missing or conflicts or bad) and not reread_done:
        event = "c1_reread"
    else:
        event = "c1_pass"
    return {"event": event, "missing": missing, "conflicts": conflicts, "bad_equations": bad}


def _duplicates(names: list[str]) -> list[str]:
    return sorted({n for n in names if names.count(n) > 1})


def check_spec(spec: dict, open_issues: dict) -> list[str]:
    errors = []
    params = {p["symbol"]: p for p in spec["parameters"]}
    names = [p["matlab_name"] for p in spec["parameters"]]
    scenarios = {s["id"]: s for s in spec["scenarios"]}
    targets = {t["id"] for t in spec["targets"]}

    for symbol in open_issues["missing"]:
        if symbol in params and params[symbol]["source"]["type"] == "paper":
            errors.append(f"Tham số {symbol}: bài báo không nêu giá trị, nên nguồn phải là assumption hoặc derived")
    for c in open_issues["conflicts"]:
        p = params.get(c["symbol"])
        if p and not p["alternatives"] and NOT_FOUND not in (c["first"], c["second"]):
            errors.append(f"Tham số {c['symbol']}: hai lần đọc ra {c['first']} và {c['second']}, "
                          "phải ghi giá trị còn lại vào alternatives")
    for name in names:
        if not _NAME.fullmatch(name) or name in _RESERVED:
            errors.append(f"Tên biến MATLAB không hợp lệ: {name}")
    errors += [f"Tên biến MATLAB bị trùng: {n}" for n in _duplicates(names)]
    errors += [f"Mã kịch bản bị trùng: {n}" for n in _duplicates([s["id"].lower() for s in spec["scenarios"]])]
    errors += [f"Mã tiêu chí bị trùng: {n}" for n in _duplicates([c["id"] for c in spec["criteria"]])]
    for s in spec["scenarios"]:
        if not _NAME.fullmatch(s["model"]) or s["model"] in _RESERVED:
            errors.append(f"Kịch bản {s['id']}: tên mô hình không hợp lệ: {s['model']}")
        errors += [f"Kịch bản {s['id']}: overrides có {n} không nằm trong parameters"
                   for n in s["overrides"] if n not in names]
    for c in spec["criteria"]:
        if c["target"] not in targets:
            errors.append(f"Tiêu chí {c['id']}: không có mục tiêu {c['target']}")
        for use in ([c["lower"], c["higher"]] if c["type"] == "ordering" else [c]):
            if use["scenario"] not in scenarios:
                errors.append(f"Tiêu chí {c['id']}: không có kịch bản {use['scenario']}")
            elif use["signal"] not in scenarios[use["scenario"]]["outputs"]:
                errors.append(f"Tiêu chí {c['id']}: kịch bản {use['scenario']} không xuất tín hiệu {use['signal']}")
    if not any(c["required"] for c in spec["criteria"]):
        errors.append("Phải có ít nhất một tiêu chí bắt buộc")
    return errors

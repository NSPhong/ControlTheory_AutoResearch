"""Dữ liệu mẫu động cơ DC, dùng chung cho mọi test."""
import copy

_PARAMS = [("J", 0.01, "kg.m^2"), ("b", 0.1, "N.m.s"), ("K", 0.01, "N.m/A"),
           ("R", 1, "ohm"), ("L", 0.5, "H"), ("Kp", 100, ""), ("Ki", 200, "")]

BRIEF = {"topic": "Điều khiển PI động cơ DC", "advisor_requirements": ["Tái hiện đáp ứng tốc độ"],
         "deliverables": ["report.docx"], "domain": "control", "provided_pdfs": []}

CANDIDATES = {"main": "dcmotor", "papers": [
    {"id": "dcmotor", "title": "DC motor", "authors": ["A"], "year": 2026, "doi_or_url": "local",
     "reason": "đủ tham số", "fulltext": True, "read": True}]}

CARD = {
    "paper_id": "dcmotor",
    "equations": [
        {"id": "e1", "latex": r"J\dot\omega + b\omega = K i", "symbols": ["J", "omega", "b", "K", "i"],
         "meaning": "cơ", "page": 2},
        {"id": "e2", "latex": r"L\dot i + R i = V - K\omega", "symbols": ["L", "i", "R", "V", "K", "omega"],
         "meaning": "điện", "page": 2},
        {"id": "e3", "latex": r"V = K_p e + K_i\int e", "symbols": ["V", "Kp", "Ki", "e"],
         "meaning": "PI", "page": 2}],
    "variables": ["omega", "i", "V", "e"],
    "parameters": [{"symbol": s, "value": v, "unit": u, "page": 3, "confidence": "high"} for s, v, u in _PARAMS],
    "conditions": ["điều kiện đầu bằng 0"],
    "reference_results": [
        {"id": "r1", "kind": "scalar", "description": "tốc độ xác lập vòng hở", "page": 3, "figure": None,
         "value": 0.0999, "points": None, "read_from_figure": False}],
    "not_stated": []}

CHECK = {"paper_id": "dcmotor",
         "parameters": [{"symbol": s, "value": v, "unit": u, "page": 3} for s, v, u in _PARAMS],
         "equations": [{"id": e, "latex_correct": True, "comment": ""} for e in ("e1", "e2", "e3")]}


def _scalar(cid, scenario, metric, expected, required=True):
    return {"id": cid, "target": "t1", "type": "scalar", "required": required, "read_from_figure": False,
            "scenario": scenario, "signal": "omega", "metric": metric, "expected": expected, "tolerance": 0.05}


SPEC = {
    "domain": "control", "main_paper": "dcmotor",
    "targets": [{"id": "t1", "description": "Bảng 2: đáp ứng tốc độ", "page": 3}],
    "model_forms": ["equations"],
    "equations": [{"id": e["id"], "latex": e["latex"], "meaning": e["meaning"]} for e in CARD["equations"]],
    "parameters": [{"symbol": s, "matlab_name": s, "value": v, "unit": u, "alternatives": [],
                    "source": {"type": "paper", "paper_id": "dcmotor", "page": 3}} for s, v, u in _PARAMS],
    "scenarios": [
        {"id": "ol", "model": "dc_open", "stop_time": 10, "timeout_s": 600, "overrides": {},
         "outputs": ["omega"], "seeds": []},
        {"id": "cl", "model": "dc_closed", "stop_time": 5, "timeout_s": 600, "overrides": {},
         "outputs": ["omega"], "seeds": []}],
    "criteria": [_scalar("ol_final", "ol", "final", 0.0999001),
                 _scalar("ol_settle", "ol", "settling_time_2pct", 2.065),
                 _scalar("cl_final", "cl", "final", 1.0),
                 _scalar("cl_overshoot", "cl", "overshoot_pct", 30.49),
                 _scalar("cl_settle", "cl", "settling_time_2pct", 0.774)]}

EVALUATION = {"summary": "Khớp", "issues": [], "limitations": ["Chỉ một bài báo"]}


def fresh(data):
    return copy.deepcopy(data)

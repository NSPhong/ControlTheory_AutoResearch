"""Sinh spec.md cho người đọc và params.m cho phiên MATLAB, từ spec.json."""


def source_text(source: dict) -> str:
    match source["type"]:
        case "paper":
            return f"{source['paper_id']}, trang {source['page']}"
        case "derived":
            return f"Suy ra: {source['formula']}"
    return f"Giả định: {source['reason']}"


def _cell(value) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(header: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header),
            *("| " + " | ".join(map(_cell, r)) + " |" for r in rows), ""]


def _criterion(c: dict) -> list:
    required = "có" if c["required"] else "không"
    match c["type"]:
        case "scalar":
            near_zero = abs(c["expected"]) < 1e-9
            limit = f"±{c['abs_tolerance']:g}" if near_zero else f"{c['tolerance'] * 100:g}%"
            return [c["id"], f"{c['metric']} của {c['signal']} ({c['scenario']})", c["expected"], limit, required]
        case "curve":
            points = "; ".join(f"({t:g}, {y:g})" for t, y in c["points"])
            return [c["id"], f"đường cong {c['signal']} ({c['scenario']})", f"các điểm (t, y): {points}",
                    f"NRMSE {c['tolerance'] * 100:g}%", required]
    low, high = c["lower"], c["higher"]
    return [c["id"], f"{c['metric']}: {low['scenario']}/{low['signal']} < {high['scenario']}/{high['signal']}",
            "đúng thứ tự", "–", required]


def render_md(spec: dict, open_issues: dict | None = None, domain: dict | None = None) -> str:
    lines = [f"# Mô hình toán: {spec['main_paper']}", ""]
    if domain and not domain["validated"]:
        lines += [f"> **Lưu ý:** hồ sơ lĩnh vực \"{domain['title']}\" chưa kiểm chứng; hãy xem kỹ hơn bình thường.", ""]
    lines += ["## Giả định cần duyệt", ""]
    assumed = [p for p in spec["parameters"] if p["source"]["type"] == "assumption"]
    if assumed:
        lines += _table(["Ký hiệu", "Giá trị", "Đơn vị", "Lý do"],
                        [[p["symbol"], p["value"], p["unit"], p["source"]["reason"]] for p in assumed])
    else:
        lines += ["Không có tham số nào phải giả định.", ""]
    issues = open_issues or {}
    if silent := issues.get("not_stated"):
        lines += ["## Bài báo không ghi", "", *(f"- {s}" for s in silent), ""]
    if unused := spec.get("unused_symbols"):
        lines += ["## Ký hiệu bài báo không nêu giá trị, mô hình không dùng", "",
                  *(f"- {u['symbol']}: {u['reason']}" for u in unused), ""]
    if doubtful := issues.get("bad_equations"):
        lines += ["## Công thức người đọc thứ hai cho là chép sai", "",
                  *(f"- {e['id']}: `{e['latex']}` — {e['comment'] or 'không ghi chú'}" for e in doubtful), ""]
    if low := issues.get("low_confidence"):
        lines += ["## Giá trị khó đọc trong PDF, nên mở bài xem lại", "", *(f"- {s}" for s in low), ""]
    if conflicts := issues.get("conflicts"):
        lines += ["## Hai lần đọc cho giá trị khác nhau", ""]
        lines += _table(["Ký hiệu", "Lần 1", "Lần 2"], [[c["symbol"], c["first"], c["second"]] for c in conflicts])
    if by_eye := [c for c in spec["criteria"] if c["read_from_figure"]]:
        lines += ["## Giá trị đọc bằng mắt từ hình", "",
                  *(f"- {c['id']}: độ chính xác thấp hơn số in trong bài" for c in by_eye), ""]
    lines += ["## Tham số", ""]
    lines += _table(["Ký hiệu", "Biến MATLAB", "Giá trị", "Đơn vị", "Nguồn"],
                    [[p["symbol"], p["matlab_name"], p["value"], p["unit"], source_text(p["source"])]
                     for p in spec["parameters"]])
    lines += ["## Phương trình", "", *(f"- **{e['id']}** {e['meaning']}: `{e['latex']}`" for e in spec["equations"]), ""]
    lines += ["## Mục tiêu tái hiện", "", *(f"- **{t['id']}** {t['description']} (trang {t['page']})" for t in spec["targets"]), ""]
    lines += ["## Kịch bản", ""]
    lines += _table(["Mã", "Mô hình", "Thời gian (s)", "Thay đổi tham số", "Tín hiệu"],
                    [[s["id"], s["model"], s["stop_time"], s["overrides"] or "–", ", ".join(s["outputs"])]
                     for s in spec["scenarios"]])
    lines += ["## Tiêu chí đạt", ""]
    lines += _table(["Mã", "So sánh", "Kỳ vọng", "Ngưỡng", "Bắt buộc"], [_criterion(c) for c in spec["criteria"]])
    return "\n".join(lines)


def _matlab_value(value) -> str:
    if not isinstance(value, list):
        return repr(value)
    rows = value if isinstance(value[0], list) else [value]
    return "[" + "; ".join(" ".join(map(repr, r)) for r in rows) + "]"


def run_spec(spec: dict) -> dict:
    """Bản cho ge_run.m: giá trị là biểu thức MATLAB, vì jsondecode không phân biệt vectơ hàng với vectơ cột."""
    return {**spec,
            "parameters": [{**p, "value": _matlab_value(p["value"])} for p in spec["parameters"]],
            "scenarios": [{**s, "overrides": {k: _matlab_value(v) for k, v in s["overrides"].items()}}
                          for s in spec["scenarios"]]}


def render_params(spec: dict) -> str:
    lines = ["% Tự sinh từ spec.json đã duyệt. Không sửa tay: lần chạy chính thức không đọc file này."]
    lines += [f"{p['matlab_name']} = {_matlab_value(p['value'])}; % {p['unit']}" for p in spec["parameters"]]
    return "\n".join(lines) + "\n"

"""Điều khiển graph: kiểm tra đầu ra của từng bước rồi mới cho đi tiếp.

Dùng: uv run python -m engine.graph {start,status,advance,resume,revise-spec,mermaid,stats,abandon,report-data}
"""

import argparse
import os
import re
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from engine import approvals, matlab_runner, pdf, specdoc, state, transitions
from engine.checks import check_c1, check_spec, make_check_request
from engine.schemas import MAX_READ, SchemaError, validate
from engine.state import RunState, read_json, sha256, write_json

AFTER_G2 = {"N5", "G3", "N7", "G4", "N8"}
WORK = {
    "N0": "Làm rõ đề bài với người dùng, ghi brief.json",
    "N1": "Tìm bài báo, ghi candidates.json",
    "G1": "Chờ người dùng chọn bài báo",
    "WAIT_PDF": "Chờ file PDF của bài chính",
    "N2": "Đọc các bài đã chọn, ghi papers/<mã>/card.json",
    "N3": "Đọc lại độc lập từ check_request.json, ghi papers/<mã bài chính>/check.json",
    "N4": "Lập mô hình toán và tiêu chí, ghi spec.json",
    "G2": "Chờ người dùng duyệt mô hình toán (spec.md)",
    "N5": "Dựng hoặc sửa mô hình trong model/, lưu file rồi chạy advance",
    "G3": "Đã hết lượt sửa, chờ người dùng quyết định",
    "N7": "Đánh giá độc lập, ghi evaluation.json",
    "G4": "Chờ người dùng duyệt kết quả",
    "N8": "Viết báo cáo report/report.docx",
    "DONE": "Đã xong",
}


class Blocked(Exception):
    """Chưa đủ điều kiện đi tiếp."""


@dataclass
class AdvanceResult:
    moved: bool
    state: str
    message: str


# ---------- tiện ích ----------

def _root(run: RunState) -> Path:
    return run.run_dir.parent.parent


def _paper_dir(run: RunState) -> Path:
    return run.run_dir / "papers" / (run.main_paper or "_")


def _output(run: RunState) -> Path | None:
    """File mà bước hiện tại phải tạo mới."""
    match run.state:
        case "N1":
            return run.run_dir / "candidates.json"
        case "N2":
            return _paper_dir(run) / "card.json"
        case "N3":
            return _paper_dir(run) / "check.json"
        case "N4":
            return run.run_dir / "spec.json"
        case "N7":
            return run.run_dir / "evaluation.json"
        case "N8":
            return run.run_dir / "report" / "report.docx"
    return None


def _move(run: RunState, event: str, note: str = "") -> None:
    """Đổi bước, và cất bản cũ để bước quay lại không vô tình dùng lại đầu ra trước."""
    run.apply(event, note)
    approvals.void(run)
    old = _output(run)
    if old and old.exists():
        archive = run.run_dir / "archive"
        archive.mkdir(exist_ok=True)
        old.replace(archive / f"{len(run.history):03d}_{old.name}")


def _is_pdf(path: Path) -> bool:
    with path.open("rb") as f:
        return b"%PDF-" in f.read(1024)


def _domain(name: str) -> dict | None:
    path = Path(__file__).parent / "domains" / f"{name}.json"
    return read_json(path) if path.exists() else None


def _open_issues(run: RunState) -> dict:
    return read_json(run.run_dir / "open_issues.json")


def _readings(run: RunState) -> dict[str, list[dict]]:
    readings = {}
    for path in (run.run_dir / "papers").glob("*/card.json"):
        try:
            readings[path.parent.name] = [validate("card", path)]
        except SchemaError:
            continue
    if run.main_paper in readings:
        readings[run.main_paper].append(validate("check", _paper_dir(run) / "check.json"))
    return readings


def _checked_spec(run: RunState) -> dict:
    spec = validate("spec", run.run_dir / "spec.json")
    if errors := check_spec(spec, _open_issues(run), _readings(run)):
        raise Blocked("spec.json chưa đạt:\n- " + "\n- ".join(errors))
    if spec["main_paper"] != run.main_paper:
        raise Blocked(f"spec.json ghi bài chính là {spec['main_paper']}, graph đang dùng {run.main_paper}")
    return spec


def _present_spec(run: RunState) -> None:
    """Tạo bản cho người dùng đọc, và nhớ mã băm của đúng bản đó."""
    spec = _checked_spec(run)
    digest = sha256(run.run_dir / "spec.json")
    (run.run_dir / "spec.md").write_text(
        specdoc.render_md(spec, _open_issues(run), _domain(spec["domain"])), encoding="utf-8")
    params = run.run_dir / "model" / "params.m"
    params.parent.mkdir(exist_ok=True)
    params.write_text(specdoc.render_params(spec), encoding="utf-8")
    run.presented_spec = digest
    run.save()


def _drift(run: RunState) -> str | None:
    """File đã duyệt hoặc đã kiểm chứng bị sửa sau đó thì quay về đúng bước phải làm lại."""
    if message := _spec_changed(run):
        return message
    v = _last_verification(run)
    if run.state in ("N7", "G4", "N8") and v and v["model_sha256"] != matlab_runner.model_hashes(run.run_dir / "model"):
        _move(run, "model_changed", "mô hình khác bản đã kiểm chứng")
        return "Mô hình đã đổi sau lần kiểm chứng cuối, nên graph quay về N5. Chạy advance để kiểm chứng lại."
    if run.state == "N8" and run.approved_evaluation:
        path = run.run_dir / "evaluation.json"
        if not path.exists() or sha256(path) != run.approved_evaluation:
            _move(run, "evaluation_changed", "evaluation.json khác bản đã duyệt")
            return "evaluation.json khác bản người dùng đã duyệt, nên graph quay về G4."
    return None


def _spec_changed(run: RunState) -> str | None:
    if run.state not in AFTER_G2 or not run.approved_spec:
        return None
    path = run.run_dir / "spec.json"
    if path.exists() and sha256(path) == run.approved_spec:
        return None
    _move(run, "spec_changed", "spec.json khác bản đã duyệt")
    message = "spec.json khác bản người dùng đã duyệt, nên graph quay về G2."
    try:
        _present_spec(run)
        return message + " spec.md đã tạo lại; hãy trình bày chỗ khác và chờ duyệt."
    except (Blocked, SchemaError) as problem:
        return f"{message}\n{problem}"


def _last_verification(run: RunState) -> dict | None:
    path = run.run_dir / "results" / str(run.attempt) / "verification.json"
    return read_json(path) if path.exists() else None


def describe(v: dict) -> str:
    """Tóm tắt một lần kiểm chứng."""
    lines = [f"Lần chạy {v['attempt']}: C2 {'đạt' if v['c2']['passed'] else 'không đạt'}"]
    lines += [f"- {e}" for e in v["c2"]["errors"]]
    lines += [f"- Cảnh báo: {w}" for w in v["c2"]["warnings"]]
    if v["c3"]:
        lines.append(f"C3 {'đạt' if v['c3']['passed'] else 'không đạt'}")
        for c in v["c3"]["criteria"]:
            values = f"kỳ vọng {c['expected']}, được {c['actual']}, sai số {c['error']}, ngưỡng {c['tolerance']}"
            lines.append(f"- [{'đạt' if c['passed'] else 'không đạt'}] {c['id']}: {values} {c['reason']}".rstrip())
    return "\n".join(lines)


# ---------- từng bước ----------

def _paper_id(path: Path, taken: set[str]) -> str:
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", state.fold(path.stem)).strip("._-") or "paper"
    name, n = base, 2
    while name.lower() in taken:
        name, n = f"{base}_{n}", n + 1
    taken.add(name.lower())
    return name


def _n0(run: RunState) -> str:
    brief = validate("brief", run.run_dir / "brief.json")
    pdfs = list(dict.fromkeys(Path(os.path.abspath(_root(run) / p)) for p in [*run.pdfs, *brief["provided_pdfs"]]))
    if not pdfs:
        _move(run, "need_search")
        return "Đề bài đã rõ."
    if missing := [str(p) for p in pdfs if not p.is_file()]:
        raise Blocked("Không thấy file: " + ", ".join(m.replace("\\", "/") for m in missing))
    if bad := [p.name for p in pdfs if not _is_pdf(p)]:
        raise Blocked("Các file này không phải PDF: " + ", ".join(bad))
    if len(pdfs) > 10:
        raise Blocked("Tối đa 10 bài; hãy nhờ người dùng chọn bớt")
    taken, papers = set(), []
    for i, given in enumerate(pdfs):
        pid = _paper_id(given, taken)
        folder = run.run_dir / "papers" / pid
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy2(given, folder / "paper.pdf")
        papers.append({"id": pid, "title": given.stem, "authors": [], "year": None, "doi_or_url": f"file: {given.name}",
                       "reason": "Người dùng cung cấp", "fulltext": True, "read": i < MAX_READ})
    write_json(run.run_dir / "candidates.json", {"main": papers[0]["id"], "papers": papers})
    _move(run, "have_pdf")
    return f"Đã nhận {len(papers)} PDF. Bài chính đề xuất: {papers[0]['id']}."


def _n1(run: RunState) -> str:
    validate("candidates", run.run_dir / "candidates.json")
    _move(run, "done")
    return "Danh sách bài hợp lệ."


def _take_decision(run: RunState) -> approvals.Command:
    try:
        decision = approvals.consume(run)
    except approvals.StaleApproval as error:
        raise Blocked(str(error)) from None
    if decision is None:
        raise Blocked(f"Chưa có quyết định của người dùng tại {run.state}. Người dùng gõ một trong: "
                      + " | ".join(approvals.VALID_COMMANDS[run.state]))
    return decision


def _g1(run: RunState) -> str:
    decision = _take_decision(run)
    if decision.event == "approve":
        path = run.run_dir / "candidates.json"
        data = validate("candidates", path)
        chosen = decision.arg or data["main"]
        paper = next((p for p in data["papers"] if p["id"] == chosen), None)
        if paper is None:
            raise Blocked(f"Không có bài {chosen}. Các mã hợp lệ: " + ", ".join(p["id"] for p in data["papers"]))
        if chosen != data["main"]:
            if not paper["read"] and sum(p["read"] for p in data["papers"]) >= MAX_READ:
                next(p for p in data["papers"] if p["id"] == data["main"])["read"] = False
            paper["read"], data["main"] = True, chosen
            write_json(path, data)
        run.main_paper = chosen
    _move(run, decision.event, decision.arg)
    return f"Người dùng chọn bài {run.main_paper}." if decision.event == "approve" else f"Người dùng từ chối: {decision.arg}"


def _wait_pdf(run: RunState) -> str:
    try:
        decision = approvals.consume(run)
    except approvals.StaleApproval as error:
        raise Blocked(str(error)) from None
    if decision:
        _move(run, decision.event)
        return "Người dùng muốn đổi bài."
    problems, notes = [], []
    for paper in validate("candidates", run.run_dir / "candidates.json")["papers"]:
        if not paper["read"]:
            continue
        pid = paper["id"]
        target, inbox = run.run_dir / "papers" / pid / "paper.pdf", _root(run) / "inbox" / f"{pid}.pdf"
        source = next((p for p in (inbox, target) if p.exists()), None)
        out = problems if pid == run.main_paper else notes
        if source is None:
            out.append(f"Chưa có PDF của {pid}. Đặt file vào inbox/{pid}.pdf")
        elif not _is_pdf(source):
            out.append(f"{source.name} của {pid} không phải PDF (có thể là trang đăng nhập)")
        elif source is inbox:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(inbox, target)
    if problems:
        raise Blocked("\n".join(problems) + ", hoặc người dùng gõ ĐỔI BÀI")
    for paper in (run.run_dir / "papers").glob("*/paper.pdf"):
        try:
            pdf.split(paper)
        except pdf.SplitError as error:
            if paper.parent.name == run.main_paper:
                raise Blocked(f"{run.main_paper}: {error}") from None
            notes.append(f"{paper.parent.name}: {error}")
    _move(run, "pdf_ready")
    return "\n".join(["Đã có PDF bài chính.", *(f"Bài phụ bỏ qua: {n}" for n in notes)])


def _n2(run: RunState) -> str:
    card = validate("card", _paper_dir(run) / "card.json")
    if card["paper_id"] != run.main_paper:
        raise Blocked(f"card.json ghi paper_id {card['paper_id']}, đáng lẽ là {run.main_paper}")
    notes = []
    for paper in validate("candidates", run.run_dir / "candidates.json")["papers"]:
        if paper["read"] and paper["id"] != run.main_paper:
            try:
                validate("card", run.run_dir / "papers" / paper["id"] / "card.json")
            except SchemaError as error:
                notes.append(f"Bài phụ {paper['id']}: {error}")
    write_json(_paper_dir(run) / "check_request.json", make_check_request(card))
    _move(run, "done")
    return "\n".join(["Đã đọc bài chính.", *notes])


def _n3(run: RunState) -> str:
    card = validate("card", _paper_dir(run) / "card.json")
    check = validate("check", _paper_dir(run) / "check.json")
    if check["paper_id"] != run.main_paper:
        raise Blocked(f"check.json ghi paper_id {check['paper_id']}, đáng lẽ là {run.main_paper}")
    result = check_c1(card, check, run.c1_reread_done)
    comments = {e["id"]: e["comment"] for e in check["equations"]}
    write_json(run.run_dir / "open_issues.json", {
        "not_stated": card["not_stated"], "missing": result["missing"], "conflicts": result["conflicts"],
        "bad_equations": [{"id": e["id"], "latex": e["latex"], "comment": comments.get(e["id"], "")}
                          for e in card["equations"] if e["id"] in result["bad_equations"]],
        "low_confidence": [p["symbol"] for p in card["parameters"] if p["confidence"] == "low"]})
    parts = []
    if result["missing"]:
        parts.append("Ký hiệu chưa có giá trị: " + ", ".join(result["missing"]))
    parts += [f"Lệch {c['symbol']}: {c['first']} và {c['second']}" for c in result["conflicts"]]
    if result["bad_equations"]:
        parts.append("Công thức cần xem lại: " + ", ".join(result["bad_equations"]))
    head = {"c1_pass": "C1 đạt.", "c1_reread": "C1 yêu cầu đọc lại một lần:",
            "c1_no_reference": "Bài báo không có kết quả nào để đối chiếu, cần chọn bài khác."}[result["event"]]
    message = "\n- ".join([head, *parts])
    _move(run, result["event"], "; ".join(parts))
    return message


def _n4(run: RunState) -> str:
    _present_spec(run)
    _move(run, "done")
    return "Đặc tả hợp lệ. Đã tạo spec.md để người dùng duyệt."


def _g2(run: RunState) -> str:
    if sha256(run.run_dir / "spec.json") != run.presented_spec:
        _present_spec(run)
        try:
            approvals.consume(run)
        except approvals.StaleApproval:
            pass
        raise Blocked("spec.json đã đổi sau khi trình bày. spec.md vừa được tạo lại; "
                      "hãy cho người dùng xem chỗ khác rồi chờ duyệt lại.")
    decision = _take_decision(run)
    if decision.event == "approve":
        run.approved_spec = run.presented_spec
    _move(run, decision.event, decision.arg)
    return "Người dùng đã duyệt mô hình toán." if decision.event == "approve" else f"Người dùng yêu cầu: {decision.arg}"


def _n5(run: RunState) -> str:
    spec = validate("spec", run.run_dir / "spec.json")
    model_dir = run.run_dir / "model"
    models = sorted({s["model"] for s in spec["scenarios"]})
    if missing := [f"{m}.slx" for m in models if not (model_dir / f"{m}.slx").exists()]:
        raise Blocked("Chưa có trong model/: " + ", ".join(missing))
    last = _last_verification(run)
    if last and last["spec_sha256"] == run.approved_spec and last["model_sha256"] == matlab_runner.model_hashes(model_dir):
        if last["passed"]:
            _move(run, "verify_pass", "dùng lại kết quả cũ vì mô hình và đặc tả không đổi")
            return "Mô hình và đặc tả không đổi so với lần kiểm chứng đã đạt, nên dùng lại kết quả đó.\n" + describe(last)
        raise Blocked("Mô hình chưa thay đổi so với lần kiểm chứng trước. Sửa và lưu file trước khi advance.")
    try:
        result = matlab_runner.verify(run)
    except matlab_runner.InfraError as error:
        raise Blocked(f"Lỗi hạ tầng, không trừ lượt sửa: {error}. Nhật ký: {error.log_path}") from None
    if result["passed"]:
        _move(run, "verify_pass")
    else:
        failed = result["c2"]["errors"] or [c["id"] for c in result["c3"]["criteria"] if not c["passed"]]
        exhausted = run.repairs_used >= run.repairs_max
        _move(run, "verify_exhausted" if exhausted else "verify_fail", "; ".join(failed))
    return describe(result)


def _g3(run: RunState) -> str:
    decision = _take_decision(run)
    _move(run, decision.event)
    return {"continue": "Người dùng cho thêm 3 lượt sửa.", "change_assumption": "Người dùng muốn đổi giả định.",
            "stop": "Người dùng dừng sửa; vẫn đánh giá và viết báo cáo."}[decision.event]


def _n7(run: RunState) -> str:
    validate("evaluation", run.run_dir / "evaluation.json")
    _move(run, "done")
    return "Đã có đánh giá độc lập."


def _g4(run: RunState) -> str:
    decision = _take_decision(run)
    run.approved_evaluation = sha256(run.run_dir / "evaluation.json")
    _move(run, decision.event, decision.arg)
    return {"approve": "Người dùng đã duyệt kết quả.", "reject": f"Người dùng yêu cầu: {decision.arg}",
            "stop": "Người dùng dừng; báo cáo phải ghi rõ kết quả chưa được duyệt."}[decision.event]


def _n8(run: RunState) -> str:
    report = run.run_dir / "report" / "report.docx"
    if not report.exists():
        raise Blocked("Chưa có report/report.docx")
    if not zipfile.is_zipfile(report):
        raise Blocked("report/report.docx không phải file Word hợp lệ")
    _move(run, "done")
    state.set_active(_root(run), None)
    return f"Hoàn thành: {run.outcome}."


_STEPS = {"N0": _n0, "N1": _n1, "G1": _g1, "WAIT_PDF": _wait_pdf, "N2": _n2, "N3": _n3, "N4": _n4,
          "G2": _g2, "N5": _n5, "G3": _g3, "N7": _n7, "G4": _g4, "N8": _n8}


# ---------- lệnh ----------

def advance(run: RunState) -> AdvanceResult:
    if message := _drift(run):
        return AdvanceResult(True, run.state, message)
    if run.state == "DONE":
        return AdvanceResult(False, "DONE", "Lần chạy này đã xong.")
    before = run.state
    try:
        message = _STEPS[before](run)
        return AdvanceResult(run.state != before, run.state, message)
    except (Blocked, SchemaError) as problem:
        return AdvanceResult(False, run.state, str(problem))


def start(root: Path, topic: str, pdfs: list[str]) -> RunState:
    if active := state.active_run(root):
        raise Blocked(f"Đang có lần chạy {active.run_dir.name} ở {active.state}. Hoàn thành hoặc abandon trước.")
    paths = [Path(os.path.abspath(p)) for p in pdfs]
    if missing := [str(p) for p in paths if not p.is_file()]:
        raise Blocked("Không thấy file: " + ", ".join(missing))
    run = state.new_run(root, topic)
    run.pdfs = [str(p) for p in paths]
    run.save()
    return run


def resume(root: Path, name: str) -> RunState:
    active = state.active_run(root)
    if active and active.run_dir.name != name:
        raise Blocked(f"Đang có lần chạy khác: {active.run_dir.name}")
    known = {p.parent.name for p in (root / "runs").glob("*/state.json")}
    if name not in known:
        raise Blocked(f"Không có lần chạy {name}. Hiện có: {', '.join(sorted(known)) or 'không có'}")
    run = RunState.load(root / "runs" / name)
    if run.state == "DONE":
        raise Blocked("Lần chạy này đã xong")
    state.set_active(root, name)
    return run


def revise_spec(run: RunState, reason: str) -> AdvanceResult:
    try:
        _move(run, "revise_spec", reason)
    except transitions.InvalidTransition as error:
        raise Blocked(str(error)) from None
    return AdvanceResult(True, run.state, f"Quay lại N4 để sửa đặc tả: {reason}. Bản cũ nằm trong archive/.")


def status(run: RunState) -> str:
    changed = _drift(run)
    lines = [changed] if changed else []
    lines += [f"Lần chạy: runs/{run.run_dir.name}", f"Chủ đề: {run.topic}", f"Bước: {run.state} - {WORK[run.state]}"]
    if run.main_paper:
        lines.append(f"Bài chính: {run.main_paper}")
    if run.state == "N0" and run.pdfs:
        lines.append("PDF người dùng đưa: " + ", ".join(run.pdfs))
    if output := _output(run):
        lines.append(f"File cần tạo: {output.relative_to(run.run_dir).as_posix()}")
    if run.state == "N5":
        lines.append(f"Lượt sửa: đã dùng {run.repairs_used}, còn {run.repairs_max - run.repairs_used}")
    if run.outcome:
        lines.append(f"Kết quả: {run.outcome}")
    if commands := approvals.VALID_COMMANDS.get(run.state):
        lines.append("Người dùng có thể gõ: " + " | ".join(commands))
    if run.history and run.history[-1]["note"]:
        last = run.history[-1]
        lines.append(f"Lần chuyển gần nhất: {last['from']} -> {last['to']} ({last['event']}): {last['note']}")
    if run.state in ("N5", "G3", "N7", "G4", "N8") and (v := _last_verification(run)):
        lines.append(describe(v))
    return "\n".join(lines)


def stats(root: Path) -> str:
    blocks = []
    for path in sorted((root / "runs").glob("*/state.json")):
        run = RunState.load(path.parent)
        spent, events = defaultdict(timedelta), Counter()
        before = datetime.fromisoformat(run.created) if run.created else None
        for h in run.history:
            at = datetime.fromisoformat(h["at"])
            if before:
                spent[h["from"]] += at - before
            before = at
            events[h["event"]] += 1
        lines = [f"{run.run_dir.name}: {run.state}, kết quả {run.outcome or 'chưa có'}"]
        lines += [f"  {s}: {str(t)}" for s, t in spent.items()]
        failed = [f"{e}: {events[e]}" for e in ("c1_reread", "c1_no_reference", "verify_fail", "verify_exhausted",
                                                "revise_spec", "reject", "spec_changed") if events[e]]
        lines.append("  Không đạt hoặc quay lại: " + (", ".join(failed) or "không có"))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) or "Chưa có lần chạy nào."


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="engine.graph")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("start")
    p.add_argument("--topic", required=True)
    p.add_argument("--pdf", action="append", default=[])
    sub.add_parser("resume").add_argument("run")
    sub.add_parser("revise-spec").add_argument("--reason", required=True)
    for name in ("status", "advance", "mermaid", "stats", "abandon", "report-data"):
        sub.add_parser(name)
    args = parser.parse_args(argv)
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[1])
    try:
        match args.command:
            case "start":
                print(status(start(root, args.topic, args.pdf)))
                return 0
            case "resume":
                print(status(resume(root, args.run)))
                return 0
            case "mermaid":
                print(transitions.mermaid())
                return 0
            case "stats":
                print(stats(root))
                return 0
        run = state.active_run(root)
        if run is None:
            print("Chưa có lần chạy nào đang mở.")
            return 0 if args.command == "status" else 1
        match args.command:
            case "status":
                print(status(run))
            case "report-data":
                if message := _drift(run):
                    raise Blocked(message)
                if run.state != "N8":
                    raise Blocked(f"Chỉ tạo dữ liệu báo cáo ở N8; graph đang ở {run.state}")
                from engine import report_data
                try:
                    data = report_data.build(run)
                except (report_data.StaleResults, SchemaError) as problem:
                    raise Blocked(str(problem)) from None
                print(f"{data['verdict']}. Đã ghi report/report_data.json, {len(data['figures'])} hình và deliverables/.")
            case "abandon":
                state.set_active(root, None)
                print(f"Đã đóng {run.run_dir.name} ở {run.state}; dữ liệu còn nguyên, mở lại bằng resume.")
            case "advance" | "revise-spec":
                result = advance(run) if args.command == "advance" else revise_spec(run, args.reason)
                print(f"{'ĐÃ CHUYỂN' if result.moved else 'CHƯA QUA'}\n{result.message}\n\n{status(run)}")
        return 0
    except Blocked as problem:
        print(problem, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

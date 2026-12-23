"""Dữ liệu, hình và gói nộp cho báo cáo. Mọi con số trong báo cáo lấy từ đây."""

import shutil
from pathlib import Path

from engine.compare import SignalProblem, load_signal, signal_files
from engine.matlab_runner import GE_RUN_DIR, model_hashes
from engine.schemas import validate
from engine.specdoc import run_spec, source_text
from engine.state import RunState, read_json, sha256, write_json

_SEVERITY = ["critical", "major", "minor"]
_BLUE, _ORANGE, _INK, _MUTED, _GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"

RUN_ALL = """% Chạy lại toàn bộ mô phỏng của báo cáo. Kết quả ghi vào thư mục results_rerun.
here = fileparts(mfilename('fullpath'));
addpath(here);
out = fullfile(here, 'results_rerun');
if ~isfolder(out), mkdir(out); end
ge_run(fullfile(here, 'run_spec.json'), here, out);
disp(['Xong. Kết quả nằm trong ' out]);
"""


class StaleResults(Exception):
    pass


def _verification(run: RunState) -> dict | None:
    path = run.run_dir / "results" / str(run.attempt) / "verification.json"
    if not path.exists():
        return None
    v = read_json(path)
    if v["spec_sha256"] != sha256(run.run_dir / "spec.json"):
        raise StaleResults("spec.json đã đổi sau lần kiểm chứng cuối, kết quả hết hiệu lực")
    if v["model_sha256"] != model_hashes(run.run_dir / "model"):
        raise StaleResults("Mô hình đã đổi sau lần kiểm chứng cuối, kết quả hết hiệu lực")
    return v


def _status_text(run: RunState, critical: int) -> str:
    text = ("Kết quả chưa được duyệt: người dùng dừng ở điểm duyệt cuối."
            if (run.outcome or "").endswith("_unapproved") else "Kết quả đã được người dùng duyệt.")
    return text + (f" Bước đánh giá độc lập nêu {critical} vấn đề nghiêm trọng." if critical else "")


def _plot(path: Path, runs: list, signal: str, points=None) -> None:
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    figure = Figure(figsize=(6.3, 3.3), dpi=200, layout="constrained", facecolor="white")
    FigureCanvasAgg(figure)
    axes = figure.add_subplot()
    for i, (t, y) in enumerate(runs):
        axes.plot(t, y, color=_BLUE, linewidth=2 if len(runs) == 1 else 1, alpha=1 if len(runs) == 1 else 0.5,
                  label=("Mô phỏng" if len(runs) == 1 else f"Mô phỏng, {len(runs)} hạt giống") if i == 0 else None)
    if points:
        axes.plot(*zip(*points), linestyle="none", marker="o", markersize=8, color=_ORANGE,
                  markeredgecolor="white", markeredgewidth=1.5, label="Bài báo", zorder=3)
        axes.legend(frameon=False, labelcolor=_INK, fontsize=9)
    axes.set_xlabel("Thời gian (s)", color=_MUTED, fontsize=9)
    axes.set_ylabel(signal, color=_MUTED, fontsize=9)
    axes.grid(color=_GRID, linewidth=0.8)
    axes.set_axisbelow(True)
    axes.margins(x=0.02 if points else 0)
    axes.tick_params(colors=_MUTED, labelsize=9, length=0)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)
    axes.spines["bottom"].set_color(_GRID)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path)


def _figures(run: RunState, spec: dict, report: Path) -> list[dict]:
    results = run.run_dir / "results" / str(run.attempt)
    shutil.rmtree(report / "figures", ignore_errors=True)
    wanted = [(f"scenario_{s['id']}" + (f"_{name}" if len(s["outputs"]) > 1 else ""), s["id"], name, None,
               f"Kịch bản {s['id']}: {name}") for s in spec["scenarios"] for name in s["outputs"]]
    wanted += [(f"criterion_{c['id']}", c["scenario"], c["signal"], c["points"],
                f"Tiêu chí {c['id']}: {c['signal']} so với bài báo")
               for c in spec["criteria"] if c["type"] == "curve"]
    figures = []
    for fid, scenario, signal, points, caption in wanted:
        try:
            runs = [load_signal(p, signal) for p in signal_files(spec, results, scenario, signal)]
        except SignalProblem:
            continue
        _plot(report / "figures" / f"{fid}.png", runs, signal, points)
        figures.append({"id": fid, "file": f"figures/{fid}.png", "caption": caption})
    return figures


def _deliver(run: RunState, report: Path) -> None:
    folder = run.run_dir / "deliverables"
    folder.mkdir(exist_ok=True)
    model = run.run_dir / "model"
    for name in model_hashes(model):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(model / name, folder / name)
    shutil.copy2(run.run_dir / "spec.json", folder)
    write_json(folder / "run_spec.json", run_spec(read_json(run.run_dir / "spec.json")))
    shutil.copy2(GE_RUN_DIR / "ge_run.m", folder)
    (folder / "run_all.m").write_text(RUN_ALL, encoding="utf-8")
    for name in ("report.docx", "report.pdf"):
        if (report / name).exists():
            shutil.copy2(report / name, folder)


def build(run: RunState) -> dict:
    v = _verification(run)
    spec = validate("spec", run.run_dir / "spec.json")
    brief = validate("brief", run.run_dir / "brief.json")
    evaluation = validate("evaluation", run.run_dir / "evaluation.json")
    papers = validate("candidates", run.run_dir / "candidates.json")["papers"]
    issues = sorted(evaluation["issues"], key=lambda i: _SEVERITY.index(i["severity"]))
    parameters = [{**p, "source_text": source_text(p["source"])} for p in spec["parameters"]]
    report = run.run_dir / "report"
    card = validate("card", run.run_dir / "papers" / spec["main_paper"] / "card.json")
    data = {
        "not_stated": card["not_stated"],
        "topic": run.topic,
        "verdict": "Tái hiện được" if (run.outcome or "").startswith("reproduced") else "Không tái hiện được",
        "status_text": _status_text(run, sum(i["severity"] == "critical" for i in issues)),
        "advisor_requirements": brief["advisor_requirements"], "deliverables": brief["deliverables"],
        "main_paper": run.main_paper, "papers": [p for p in papers if p["read"]],
        "targets": spec["targets"], "equations": spec["equations"], "parameters": parameters,
        "assumptions": [p for p in parameters if p["source"]["type"] == "assumption"],
        "reading_conflicts": read_json(run.run_dir / "open_issues.json")["conflicts"],
        "scenarios": spec["scenarios"],
        "criteria": v["c3"]["criteria"] if v and v["c3"] else [],
        "c2_errors": v["c2"]["errors"] if v else ["Chưa có lần kiểm chứng nào"],
        "c2_warnings": v["c2"]["warnings"] if v else [],
        "issues": issues, "limitations": evaluation["limitations"], "evaluation_summary": evaluation["summary"],
        "attempts": run.attempt, "spec_sha256": v["spec_sha256"] if v else None,
        "model_sha256": v["model_sha256"] if v else {},
        "figures": _figures(run, spec, report),
    }
    write_json(report / "report_data.json", data)
    _deliver(run, report)
    return data

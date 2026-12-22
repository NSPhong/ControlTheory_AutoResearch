"""Lệnh duyệt do người dùng gõ. Hook ghi, graph đọc. Chỉ dùng thư viện chuẩn."""

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from engine.state import RunState, fold, read_json, sha256, write_json


@dataclass(frozen=True)
class Command:
    gate: str
    event: str
    arg: str = ""


class StaleApproval(Exception):
    pass


# So khớp trên bản bỏ dấu; vị trí ký tự trùng với bản NFC nên cắt được lý do có dấu.
_FLAGS = re.IGNORECASE
_PATTERNS = [
    (re.compile(r"DUYET (G1) (?P<arg>[\w./:-]+)", _FLAGS), "approve"),
    (re.compile(r"DUYET (G[124])[.!]?", _FLAGS), "approve"),
    (re.compile(r"TU CHOI (G[124]) ?: ?(?P<arg>\S.*)", _FLAGS), "reject"),
    (re.compile(r"(G2) DOC LAI ?: ?(?P<arg>\S.*)", _FLAGS), "reread"),
    (re.compile(r"(G3) SUA TIEP[.!]?", _FLAGS), "continue"),
    (re.compile(r"(G3) DOI GIA DINH[.!]?", _FLAGS), "change_assumption"),
    (re.compile(r"(G[34]) DUNG[.!]?", _FLAGS), "stop"),
]
_CHANGE_PAPER = re.compile(r"DOI BAI[.!]?", _FLAGS)

VALID_COMMANDS = {
    "G1": ["DUYỆT G1", "DUYỆT G1 <mã bài>", "TỪ CHỐI G1: <lý do>"],
    "WAIT_PDF": ["ĐỔI BÀI"],
    "G2": ["DUYỆT G2", "TỪ CHỐI G2: <lý do>", "G2 ĐỌC LẠI: <lý do>"],
    "G3": ["G3 SỬA TIẾP", "G3 ĐỔI GIẢ ĐỊNH", "G3 DỪNG"],
    "G4": ["DUYỆT G4", "TỪ CHỐI G4: <lý do>", "G4 DỪNG"],
}


def parse(text: str) -> Command | None:
    text = unicodedata.normalize("NFC", text).strip()
    if "\n" in text:
        return None
    text = re.sub(r"\s+", " ", text)
    plain = fold(text)
    if len(plain) != len(text):
        return None
    if _CHANGE_PAPER.fullmatch(plain):
        return Command("WAIT_PDF", "change_paper")
    for pattern, event in _PATTERNS:
        if m := pattern.fullmatch(plain):
            has_arg = "arg" in pattern.groupindex
            arg = text[m.start("arg"):m.end("arg")] if has_arg else ""
            return Command(m.group(1).upper(), event, arg)
    return None


def artifacts(run: RunState, gate: str) -> list[Path]:
    d = run.run_dir
    verification = d / "results" / str(run.attempt) / "verification.json"
    match gate:
        case "G1":
            return [d / "candidates.json"]
        case "G2":
            return [d / "spec.json"]
        case "G3":
            return [verification] if verification.exists() else []
        case "G4":
            return [d / "evaluation.json"] + ([verification] if verification.exists() else [])
    return []


def _load(run: RunState) -> list[dict]:
    path = run.run_dir / "approvals.json"
    return read_json(path) if path.exists() else []


def record(run: RunState, cmd: Command) -> str:
    if run.state != cmd.gate:
        valid = " | ".join(VALID_COMMANDS.get(run.state, []))
        hint = f" Lệnh hợp lệ lúc này: {valid}." if valid else ""
        return f"Chưa ghi: graph đang ở {run.state}, không phải {cmd.gate}.{hint}"
    files = artifacts(run, cmd.gate)
    missing = [f.name for f in files if not f.exists()]
    if missing:
        return f"Chưa ghi: thiếu {', '.join(missing)} nên chưa có gì để duyệt."
    log = _load(run)
    log.append({"at": datetime.now().isoformat(timespec="seconds"), "gate": cmd.gate,
                "event": cmd.event, "arg": cmd.arg, "used": False,
                "files": {str(f.relative_to(run.run_dir).as_posix()): sha256(f) for f in files}})
    write_json(run.run_dir / "approvals.json", log)
    return f"Đã ghi quyết định của người dùng tại {cmd.gate}: {cmd.event}. Chạy `advance` để đi tiếp."


def void(run: RunState) -> None:
    """Bỏ mọi quyết định chưa dùng, để lần sau tới cùng điểm duyệt phải hỏi lại."""
    log = _load(run)
    if any(not e["used"] for e in log):
        write_json(run.run_dir / "approvals.json", [{**e, "used": True} for e in log])


def consume(run: RunState) -> Command | None:
    log = _load(run)
    pending = [e for e in log if not e["used"] and e["gate"] == run.state]
    if not pending:
        return None
    for entry in pending:
        entry["used"] = True
    write_json(run.run_dir / "approvals.json", log)
    last = pending[-1]
    for name, digest in last["files"].items():
        path = run.run_dir / name
        if not path.exists() or sha256(path) != digest:
            raise StaleApproval(f"{name} đã đổi sau khi người dùng duyệt {run.state}; cần duyệt lại.")
    return Command(last["gate"], last["event"], last["arg"])

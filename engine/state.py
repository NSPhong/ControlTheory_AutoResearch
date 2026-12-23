"""Trạng thái một lần chạy, lưu ở runs/<tên>/state.json. Chỉ dùng thư viện chuẩn."""

import hashlib
import json
import os
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from engine.transitions import next_state

REPAIR_BUDGET = 3


def fold(text: str) -> str:
    """Bỏ dấu tiếng Việt, giữ nguyên hoa thường."""
    text = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path: Path, data) -> None:
    """Ghi qua file tạm để mất điện giữa chừng không làm hỏng file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@dataclass
class RunState:
    run_dir: Path
    topic: str = ""
    state: str = "N0"
    repairs_used: int = 0
    repairs_max: int = REPAIR_BUDGET
    c1_reread_done: bool = False
    attempt: int = 0
    outcome: str | None = None
    main_paper: str | None = None
    pdfs: list[str] = field(default_factory=list)
    presented_spec: str | None = None
    approved_spec: str | None = None
    approved_evaluation: str | None = None
    created: str = ""
    history: list[dict] = field(default_factory=list)

    def apply(self, event: str, note: str = "") -> None:
        source, target = self.state, next_state(self.state, event)
        match (source, event):
            case ("G1", "approve") | ("G2", "reread"):
                self.c1_reread_done = False
            case ("N3", "c1_reread"):
                self.c1_reread_done = True
            case ("G2", "approve"):
                self.repairs_used, self.repairs_max = 0, REPAIR_BUDGET
            case ("N5", "verify_fail"):
                self.repairs_used += 1
            case ("G3", "continue"):
                self.repairs_max += REPAIR_BUDGET
            case ("N5", "verify_pass"):
                self.outcome = "reproduced"
            case ("G3", "stop"):
                self.outcome = "not_reproduced"
            case ("G4", "stop"):
                self.outcome = f"{self.outcome}_unapproved"
            case ("N8", "evaluation_changed"):
                self.outcome = self.outcome.removesuffix("_unapproved")
        if target in ("N4", "G2", "N5"):
            self.outcome = None
        self.state = target
        self.history.append({"at": datetime.now().isoformat(timespec="seconds"),
                             "from": source, "event": event, "to": target, "note": note})
        self.save()

    def save(self) -> None:
        data = asdict(self)
        del data["run_dir"]
        write_json(self.run_dir / "state.json", data)

    @classmethod
    def load(cls, run_dir: Path) -> "RunState":
        return cls(run_dir=Path(run_dir), **read_json(Path(run_dir) / "state.json"))


def new_run(root: Path, topic: str) -> RunState:
    slug = re.sub(r"[^a-z0-9]+", "_", fold(topic).lower()).strip("_")[:40].strip("_") or "run"
    base = f"{datetime.now():%Y-%m-%d}_{slug}"
    runs, name, n = Path(root) / "runs", base, 2
    while (runs / name).exists():
        name, n = f"{base}_{n}", n + 1
    run = RunState(run_dir=runs / name, topic=topic, created=datetime.now().isoformat(timespec="seconds"))
    run.save()
    set_active(root, name)
    return run


def set_active(root: Path, name: str | None) -> None:
    pointer = Path(root) / "runs" / "ACTIVE"
    if name is None:
        pointer.unlink(missing_ok=True)
    else:
        pointer.write_text(name, encoding="utf-8")


def active_run(root: Path) -> RunState | None:
    pointer = Path(root) / "runs" / "ACTIVE"
    if not pointer.exists():
        return None
    return RunState.load(pointer.parent / pointer.read_text(encoding="utf-8").strip())

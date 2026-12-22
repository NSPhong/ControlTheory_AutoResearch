"""Chạy khô graph: ghi đầu ra giả, giả lượt duyệt của người dùng, thay MATLAB."""
import zipfile

import sample_data as sd
from engine import approvals, graph, matlab_runner
from engine.state import RunState, sha256, write_json
from helpers import write

PDF = b"%PDF-1.4 gia"
PASS = {"c2": {"passed": True, "errors": [], "warnings": []},
        "c3": {"passed": True, "criteria": []}, "passed": True}
FAIL = {"c2": {"passed": False, "errors": ["Tham số J không khối nào dùng"], "warnings": []},
        "c3": None, "passed": False}
APPROVE = {"G1": "DUYỆT G1", "G2": "DUYỆT G2", "G4": "DUYỆT G4"}


class Driver:
    def __init__(self, root, monkeypatch):
        self.root = root
        self.queue, self.verify_calls, self.build = [], 0, 0
        monkeypatch.setattr(matlab_runner, "verify", self._verify)
        self.run = graph.start(root, "Chủ đề thử", [])

    def _verify(self, run):
        self.verify_calls += 1
        result = self.queue.pop(0) if self.queue else PASS
        if isinstance(result, Exception):
            raise result
        run.attempt += 1
        run.save()
        result = {**result, "attempt": run.attempt, "spec_sha256": sha256(run.run_dir / "spec.json"),
                  "model_sha256": matlab_runner.model_hashes(run.run_dir / "model"), "duration_s": 1}
        write_json(run.run_dir / "results" / str(run.attempt) / "verification.json", result)
        return result

    @property
    def state(self):
        return RunState.load(self.run.run_dir).state

    @property
    def paper(self):
        return self.run.run_dir / "papers" / "dcmotor"

    def change_model(self):
        self.build += 1
        for name in ("dc_open", "dc_closed"):
            path = self.run.run_dir / "model" / f"{name}.slx"
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(f"{name}{self.build}".encode())

    def work(self):
        """Làm phần việc mà AI phải làm ở bước hiện tại."""
        match self.run.state:
            case "N0":
                write(self.run, "brief.json", sd.BRIEF)
            case "N1":
                write(self.run, "candidates.json", sd.CANDIDATES)
            case "WAIT_PDF":
                self.paper.mkdir(parents=True, exist_ok=True)
                (self.paper / "paper.pdf").write_bytes(PDF)
            case "N2":
                write(self.run, "papers/dcmotor/card.json", sd.CARD)
            case "N3":
                write(self.run, "papers/dcmotor/check.json", sd.CHECK)
            case "N4":
                write(self.run, "spec.json", sd.SPEC)
            case "N5":
                self.change_model()
            case "N7":
                write(self.run, "evaluation.json", sd.EVALUATION)
            case "N8":
                (self.run.run_dir / "report").mkdir(exist_ok=True)
                with zipfile.ZipFile(self.run.run_dir / "report" / "report.docx", "w") as z:
                    z.writestr("word/document.xml", "<x/>")
        return self

    def advance(self):
        result = graph.advance(self.run)
        assert result.state == self.run.state == self.state
        return result

    def say(self, text):
        approvals.record(self.run, approvals.parse(text))
        return self.advance()

    def step(self):
        if self.run.state in APPROVE:
            return self.say(APPROVE[self.run.state])
        self.work()
        return self.advance()

    def at(self, target, verify=()):
        self.queue = list(verify)
        for _ in range(40):
            if self.run.state == target:
                return self
            result = self.step()
            assert result.moved or self.run.state == "N5", result.message
        raise AssertionError(f"không tới được {target}, đang ở {self.run.state}")

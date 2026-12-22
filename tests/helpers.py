import json
import os
import subprocess
import sys
from pathlib import Path

from engine import state

ROOT = Path(__file__).resolve().parents[1]


def make_run(root: Path, state_name: str = "N0", **fields) -> state.RunState:
    run = state.new_run(root, "Chủ đề thử")
    run.state = state_name
    for key, value in fields.items():
        setattr(run, key, value)
    run.save()
    return run


def write(run, name: str, data) -> Path:
    path = run.run_dir / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def run_hook(name: str, payload: dict, project: Path):
    """Chạy hook thật; mã hóa console bị ép sang GBK như trên máy người dùng."""
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project), "PYTHONIOENCODING": "gbk"}
    result = subprocess.run(
        [sys.executable, str(ROOT / ".claude" / "hooks" / name)],
        input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        capture_output=True, env=env, cwd=project, timeout=30)
    result.stdout = result.stdout.decode("utf-8")
    result.stderr = result.stderr.decode("utf-8")
    return result

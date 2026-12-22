"""UserPromptSubmit: ghi quyết định khi toàn bộ tin nhắn là một lệnh duyệt."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from engine import approvals, state  # noqa: E402

prompt = json.loads(sys.stdin.buffer.read().decode("utf-8")).get("prompt", "")
command = approvals.parse(prompt)
if command:
    run = state.active_run(Path(os.environ["CLAUDE_PROJECT_DIR"]))
    if run:
        sys.stdout.buffer.write(approvals.record(run, command).encode("utf-8"))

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
elif "\n" in prompt.strip() and approvals.parse(prompt.strip().splitlines()[0]):
    if state.active_run(Path(os.environ["CLAUDE_PROJECT_DIR"])):
        sys.stdout.buffer.write("Chưa ghi: lệnh duyệt phải nằm trọn trên một dòng và là toàn bộ tin nhắn. "
                                "Hãy nhờ người dùng gõ lại.".encode("utf-8"))

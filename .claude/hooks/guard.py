"""PreToolUse: chặn thao tác sai bước. Lỗi bất ngờ thì chặn, không cho qua."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    from engine import guard_rules, state

    payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    root = Path(os.environ["CLAUDE_PROJECT_DIR"])
    reason = guard_rules.decide(payload["tool_name"], payload.get("tool_input") or {},
                                state.active_run(root), root)
except Exception as error:
    sys.stderr.buffer.write(
        f"Hàng rào không đọc được runs/ACTIVE hoặc state.json nên chặn để an toàn: {error}. Nhờ người dùng xem lại hai file này.".encode("utf-8"))
    sys.exit(2)

if reason:
    decision = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": reason}}
    sys.stdout.buffer.write(json.dumps(decision, ensure_ascii=False).encode("utf-8"))

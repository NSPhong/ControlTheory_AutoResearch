"""Luật chặn thao tác sai bước. Hàng rào chống làm tắt, không phải lớp bảo mật."""

import os
import re
from pathlib import Path

from engine.state import RunState

BUILD_TOOLS = {"mcp__matlab__model_edit", "mcp__matlab__model_test"}
RUN_TOOLS = {"mcp__matlab__evaluate_matlab_code", "mcp__matlab__run_matlab_file",
             "mcp__matlab__run_matlab_test_file"}
AFTER_G2 = {"N5", "G3", "N7", "G4", "N8"}

_MATLAB_CALL = re.compile(
    r"""^\s*&?\s*["']?(?:[^"']*[\\/])?matlab(?:\.exe)?["']?(?:\s|$)"""
    r"""|matlab(?:\.exe)?["']?\s+-\w""", re.IGNORECASE)
_NEVER_TOUCH = re.compile(r"approvals\.json|state\.json|record_approval", re.IGNORECASE)
_PROTECTED = re.compile(r"\bresults\b|\bengine[\\/]|\.claude[\\/](?:hooks|settings\.json)", re.IGNORECASE)
_WRITES = re.compile(
    r">|\b(?:rm|mv|cp|del|erase|tee|touch|truncate|move|copy|ren)\b|\bsed\s+-i"
    r"|\b(?:Set|Add|Clear)-Content\b|\bOut-File\b|\b(?:Remove|Move|Copy|New|Rename)-Item\b"
    r"|\bopen\(|write_text|write_bytes", re.IGNORECASE)
_HARMLESS_REDIRECT = re.compile(r"\d?>\s*(?:/dev/null|\$null|&\d)", re.IGNORECASE)


def _need_g2(run: RunState) -> str:
    return (f"Graph đang ở {run.state}, chưa được dùng MATLAB. Mô hình toán phải được người dùng "
            "duyệt trước, bằng cách gõ: DUYỆT G2")


def _protected_path(raw: str, root: Path) -> bool:
    root = Path(os.path.normcase(root.resolve()))
    path = Path(raw.replace("\\", "/"))
    path = Path(os.path.normcase((path if path.is_absolute() else root / path).resolve()))
    if not path.is_relative_to(root):
        return False
    parts = path.relative_to(root).parts
    if not parts:
        return False
    if parts[0] == "engine" or parts[:2] == (".claude", "hooks"):
        return True
    if parts == (".claude", "settings.json"):
        return True
    return parts[0] == "runs" and (
        parts[-1] in ("state.json", "approvals.json", "verification.json") or "results" in parts[2:])


def _shell(command: str, run: RunState) -> str | None:
    if _NEVER_TOUCH.search(command):
        return ("Không được đụng tới state.json, approvals.json hay hook ghi duyệt. "
                "Chỉ `uv run python -m engine.graph` và người dùng được thay đổi chúng.")
    for segment in re.split(r"&&|\|\||[;|\n]", command):
        if run.state not in AFTER_G2 and _MATLAB_CALL.search(segment):
            return _need_g2(run)
        cleaned = _HARMLESS_REDIRECT.sub("", segment)
        if _PROTECTED.search(cleaned) and _WRITES.search(cleaned):
            return ("Không được ghi vào results/, engine/ hay cấu hình hook khi đang có lần chạy. "
                    "Kết quả chỉ do `engine.graph advance` tạo ra.")
    return None


def decide(tool_name: str, tool_input: dict, run: RunState | None, root: Path) -> str | None:
    """Trả lý do chặn, hoặc None nếu cho phép."""
    if run is None or run.state == "DONE":
        return None
    if tool_name in BUILD_TOOLS | RUN_TOOLS and run.state not in AFTER_G2:
        return _need_g2(run)
    if tool_name in BUILD_TOOLS and run.state != "N5":
        return f"Chỉ được sửa mô hình ở bước N5; graph đang ở {run.state}."
    if tool_name in ("Bash", "PowerShell"):
        return _shell(tool_input.get("command", ""), run)
    if tool_name in ("Write", "Edit", "NotebookEdit"):
        raw = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        if raw and _protected_path(raw, Path(root)):
            return (f"{raw} được bảo vệ khi đang có lần chạy: trạng thái, lượt duyệt, kết quả "
                    "và bộ máy chấm điểm không được sửa tay.")
    return None

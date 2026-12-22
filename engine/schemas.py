"""Đọc và kiểm tra các file JSON trao đổi giữa các bước."""

import json
from pathlib import Path

import jsonschema

SCHEMA_DIR = Path(__file__).parent / "schemas"
MAX_READ = 5


class SchemaError(Exception):
    pass


def _no_constant(name: str):
    raise ValueError(f"giá trị {name} không hợp lệ")


def _deepest(error: jsonschema.ValidationError) -> jsonschema.ValidationError:
    """Với oneOf, lấy nhánh khớp nhất để báo đúng trường sai."""
    return jsonschema.exceptions.best_match([error]) or error


def _extra_rules(kind: str, data: dict) -> str | None:
    if kind == "candidates":
        ids = [p["id"] for p in data["papers"]]
        read = [p["id"] for p in data["papers"] if p["read"]]
        if len(set(ids)) != len(ids):
            return "papers: có mã bài trùng nhau"
        if len(read) > MAX_READ:
            return f"papers: chỉ được chọn tối đa {MAX_READ} bài để đọc kỹ, đang chọn {len(read)}"
        if data["main"] not in read:
            return "main: bài chính phải nằm trong danh sách và có read = true"
    if kind == "spec":
        for c in data["criteria"]:
            if c["type"] == "scalar" and abs(c["expected"]) < 1e-9 and "abs_tolerance" not in c:
                return f"criteria/{c['id']}: giá trị kỳ vọng bằng 0 nên cần abs_tolerance"
    return None


def validate(kind: str, path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        raise SchemaError(f"Chưa có file {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=_no_constant)
    except ValueError as error:
        raise SchemaError(f"{path.name} không phải JSON hợp lệ: {error}") from None
    schema = json.loads((SCHEMA_DIR / f"{kind}.json").read_text(encoding="utf-8"))
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(data), key=lambda e: list(map(str, e.path)))
    if errors:
        lines = []
        for error in errors[:5]:
            e = _deepest(error)
            where = "/".join(map(str, e.absolute_path)) or "(gốc)"
            lines.append(f"{where}: {e.message}")
        raise SchemaError(f"{path.name} sai định dạng:\n- " + "\n- ".join(lines))
    if problem := _extra_rules(kind, data):
        raise SchemaError(f"{path.name}: {problem}")
    return data

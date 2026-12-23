"""Bảng trạng thái và cạnh của graph. Chỉ dùng thư viện chuẩn."""

EDGES: dict[tuple[str, str], str] = {
    ("N0", "need_search"): "N1",
    ("N0", "have_pdf"): "G1",
    ("N1", "done"): "G1",
    ("G1", "approve"): "WAIT_PDF",
    ("G1", "reject"): "N1",
    ("WAIT_PDF", "pdf_ready"): "N2",
    ("WAIT_PDF", "change_paper"): "G1",
    ("N2", "done"): "N3",
    ("N3", "c1_pass"): "N4",
    ("N3", "c1_reread"): "N2",
    ("N3", "c1_no_reference"): "G1",
    ("N4", "done"): "G2",
    ("G2", "approve"): "N5",
    ("G2", "reject"): "N4",
    ("G2", "reread"): "N2",
    ("N5", "verify_pass"): "N7",
    ("N5", "verify_fail"): "N5",
    ("N5", "verify_exhausted"): "G3",
    ("N5", "revise_spec"): "N4",
    ("G3", "continue"): "N5",
    ("G3", "change_assumption"): "N4",
    ("G3", "stop"): "N7",
    ("N7", "done"): "G4",
    ("G4", "approve"): "N8",
    ("G4", "reject"): "N4",
    ("G4", "stop"): "N8",
    ("N8", "done"): "DONE",
    **{(s, "spec_changed"): "G2" for s in ("N5", "G3", "N7", "G4", "N8")},
    **{(s, "model_changed"): "N5" for s in ("N7", "G4", "N8")},
    ("N8", "evaluation_changed"): "G4",
}


class InvalidTransition(Exception):
    pass


def next_state(state: str, event: str) -> str:
    try:
        return EDGES[(state, event)]
    except KeyError:
        raise InvalidTransition(f"Ở bước {state} không có sự kiện '{event}'") from None


def mermaid() -> str:
    lines = ["flowchart TD"]
    lines += [f"    {src} -->|{event}| {dst}" for (src, event), dst in EDGES.items()]
    return "\n".join(lines)

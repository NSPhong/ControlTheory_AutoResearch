import json
import re

import pytest

from engine.graph import WORK
from engine.schemas import SCHEMA_DIR
from helpers import ROOT

SKILL = ROOT / ".claude" / "skills" / "research"
AGENTS = ROOT / ".claude" / "agents"
SCHEMAS = {p.stem for p in SCHEMA_DIR.glob("*.json")}


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    block = re.match(r"---\n(.*?)\n---\n", text, re.S).group(1)
    return dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)


def tools(agent):
    return {t.strip() for t in frontmatter(AGENTS / f"{agent}.md")["tools"].split(",")}


def test_every_work_state_has_a_node_file():
    states = {p.name.split("-")[0].upper() for p in (SKILL / "nodes").glob("*.md")}
    assert states == {s for s in WORK if s.startswith("N")}


def test_skill_points_to_every_node_file():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for path in (SKILL / "nodes").glob("*.md"):
        assert f"nodes/{path.name}" in text


def test_referenced_schemas_exist():
    files = [*AGENTS.glob("*.md"), *SKILL.rglob("*.md")]
    used = {m for f in files for m in re.findall(r"engine/schemas/(\w+)\.json", f.read_text(encoding="utf-8"))}
    assert used == SCHEMAS


def test_agents_say_their_name():
    assert {frontmatter(p)["name"] for p in AGENTS.glob("*.md")} == {
        "paper-reader", "extraction-checker", "result-evaluator"}


def test_evaluator_cannot_edit_or_run_models():
    allowed = {"Read", "Write", "Grep", "Glob", "mcp__matlab__model_overview", "mcp__matlab__model_read",
               "mcp__matlab__model_query_params", "mcp__matlab__model_resolve_params"}
    assert tools("result-evaluator") <= allowed


@pytest.mark.parametrize("agent", ["paper-reader", "extraction-checker"])
def test_readers_only_read_and_write(agent):
    assert tools(agent) == {"Read", "Write"}


def test_checker_is_not_pointed_at_the_first_reading():
    text = (AGENTS / "extraction-checker.md").read_text(encoding="utf-8")
    assert "check_request.json" in text and "Không mở card.json" in text


def test_domains():
    domains = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "engine/domains").glob("*.json")]
    assert {d["name"]: d["validated"] for d in domains} == {
        "control": False, "power": False, "robotics": False, "signal_ai": False}
    metrics = set(json.loads((SCHEMA_DIR / "spec.json").read_text(encoding="utf-8"))
                  ["properties"]["criteria"]["items"]["oneOf"][0]["properties"]["metric"]["enum"])
    for d in domains:
        assert set(d["recommended_metrics"]) <= metrics
        assert {"title", "required_licenses", "skill_groups", "model_forms", "notes"} <= set(d)


def test_claude_md_is_short():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert len(text.splitlines()) < 40 and "@memory/advisor.md" in text


def test_no_scihub_opt_in():
    text = (SKILL / "nodes" / "n1-search.md").read_text(encoding="utf-8")
    assert "use_scihub" in text and "use_scihub=true" not in text


def test_scihub_tool_is_denied():
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert "mcp__paper-search__download_scihub" in settings["permissions"]["deny"]

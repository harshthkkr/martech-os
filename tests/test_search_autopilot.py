"""The search autopilot is prompts + config. Check the prompts only reference config keys that exist."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "automations" / "search-autopilot"
CONFIG = json.loads((ROOT / "config.example.json").read_text())
PROMPTS = [ROOT / "RUN.md", *sorted((ROOT / "agents").glob("*.md"))]
REF = re.compile(r"`config\.([a-z_]+(?:\.[a-z_]+)*)`")


def _resolve(path):
    node = CONFIG
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True


def test_every_config_reference_exists():
    missing = []
    for f in PROMPTS:
        for ref in REF.findall(f.read_text()):
            if ref != "json" and not _resolve(ref):
                missing.append(f"{f.name}: config.{ref}")
    assert not missing, missing


def test_role_table_matches_agent_files():
    run = (ROOT / "RUN.md").read_text()
    listed = set(re.findall(r"`agents/([a-z-]+)\.md`", run))
    on_disk = {p.stem for p in (ROOT / "agents").glob("*.md")}
    assert listed == on_disk


def test_example_state_files_parse_and_ship_in_dry_run():
    assert CONFIG["mode"] == "dry-run"
    for name in ("keywords.example.json", "prompts.example.json", "spend-ledger.json"):
        json.loads((ROOT / "state" / name).read_text())
    prompts = json.loads((ROOT / "state" / "prompts.example.json").read_text())["prompts"]
    assert len(prompts) <= 30

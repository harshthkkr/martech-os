"""Outreach harness: demo data through compute, rules and brief. No network, no keys."""
import copy
from datetime import date

import pytest

from harness import brief, compute, config, fetch_metrics, rules

MON, WED, FRI = date(2026, 12, 7), date(2026, 12, 9), date(2026, 12, 11)
GATES = {"OPERATOR", "CLIENT_APPROVAL", "INFO"}
PROSPECT_FACING = {"REFILL", "LEAD-QUALITY", "MESSAGING"}


@pytest.fixture
def cfg():
    return copy.deepcopy(config.load_registry()["acme-analytics"])


@pytest.fixture(autouse=True)
def empty_loop_state(monkeypatch):
    """Tests must not depend on the example client's loop-state.yaml."""
    monkeypatch.setattr(rules, "load_loop_state", lambda cfg: {})


def run(cfg, day):
    snap = fetch_metrics.fetch_client(cfg, day, use_demo=True)
    return snap, rules.evaluate(cfg, snap)


def types(actions):
    return [i["type"] for i in actions["items"]]


def test_demo_snapshot_shape(cfg):
    snap = fetch_metrics.fetch_client(cfg, WED, use_demo=True)
    assert snap["demo"] is True
    assert snap["heyreach"]["ok"] and snap["instantly"]["ok"]
    assert {"linkedin", "email"} <= set(snap["derived"])


def test_demo_raises_every_planted_problem(cfg):
    _, actions = run(cfg, WED)
    found = set(types(actions))
    for expected in ("HARVEST", "REFILL", "LEAD-QUALITY", "MESSAGING", "AUDIT",
                     "SEAT-SAFETY", "DELIVERABILITY", "PACING"):
        assert expected in found, expected
    triggers = " ".join(i["trigger"] for i in actions["items"])
    assert "em dash" in triggers
    assert "{RECENT_POST}" in triggers
    assert "bounce rate" in triggers


def test_items_are_well_formed_and_sorted(cfg):
    _, actions = run(cfg, WED)
    order = [rules.SEVERITY_ORDER[i["severity"]] for i in actions["items"]]
    assert order == sorted(order)
    ids = [i["id"] for i in actions["items"]]
    assert len(ids) == len(set(ids))
    for i in actions["items"]:
        assert i["gate"] in GATES
        assert i["trigger"] and i["proposal"]


def test_weekday_rules(cfg):
    _, mon = run(cfg, MON)
    _, fri = run(cfg, FRI)
    assert "PACING" not in types(mon)          # no floor on Monday
    assert "LEARN" not in types(mon)
    assert "LEARN" in types(fri)               # Friday learn pass


def test_client_approval_gates_prospect_facing_items(cfg):
    cfg["guardrails"]["client_approval_required"] = True
    _, actions = run(cfg, WED)
    # Per-campaign changes touch prospects; the workspace-level REFILL ("plan a sourcing
    # run") is internal work and stays with the operator.
    gated = [i for i in actions["items"] if i["type"] in PROSPECT_FACING and i.get("campaign")]
    assert gated and all(i["gate"] == "CLIENT_APPROVAL" for i in gated)
    internal = [i for i in actions["items"] if i["type"] == "REFILL" and not i.get("campaign")]
    assert internal and all(i["gate"] == "OPERATOR" for i in internal)


def test_banned_phrases_come_from_config(cfg):
    cfg["copy_rules"]["banned_phrases"] = []
    _, actions = run(cfg, WED)
    assert not any("banned phrase" in i["trigger"] for i in actions["items"])


def test_fetch_failure_becomes_blocked(cfg):
    snap = fetch_metrics.fetch_client(cfg, WED, use_demo=True)
    snap["instantly"] = {"ok": False, "error": "401 Unauthorized"}
    snap["derived"].pop("email")
    actions = rules.evaluate(cfg, snap)
    blocked = [i for i in actions["items"] if i["type"] == "BLOCKED"]
    assert blocked and "401" in blocked[0]["trigger"]
    assert actions["items"][0]["severity"] == "high"


def test_dismissed_items_are_suppressed(cfg, monkeypatch):
    _, actions = run(cfg, WED)
    first = actions["items"][0]["id"]
    monkeypatch.setattr(rules, "load_loop_state",
                        lambda c: {"pending_actions": [{"id": first, "status": "dismissed"}]})
    _, again = run(cfg, WED)
    assert first not in [i["id"] for i in again["items"]]


def test_lead_ledger_is_the_kpi_source(cfg):
    snap = fetch_metrics.fetch_client(cfg, WED, use_demo=True)
    ledger = {"lead_ledger": [{"date": "2026-12-08", "type": "hot"},
                              {"date": "2026-12-08", "type": "warm"},
                              {"date": "2026-11-30", "type": "hot"}]}
    count, _label, source = rules.kpi_leads_this_week(cfg, snap, ledger, WED)
    assert count == 2
    assert "ledger" in source


def test_brief_renders_both_channels_and_analysis_marker(cfg):
    snap, actions = run(cfg, WED)
    md = brief.render(cfg, snap, actions)
    assert md.startswith("# acme-analytics: Morning Outreach Brief, 2026-12-09")
    assert "LinkedIn" in md and "Email" in md
    assert brief.ANALYSIS_MARKER in md


def test_compute_window_and_idle_streak():
    by_day = {"2026-12-07": {"sent": 5}, "2026-12-08": {"sent": 0}, "2026-12-09": {"sent": 3}}
    totals = compute.window_totals(by_day, date(2026, 12, 7), date(2026, 12, 9), ["sent"])
    assert totals["sent"] == 8
    idle = {"2026-12-04": {"sent": 0}, "2026-12-07": {"sent": 5},
            "2026-12-08": {"sent": 0}, "2026-12-09": {"sent": 0}}
    # Tue 8 and Wed 9 sent nothing; "today" (Thu 10) is not counted yet
    assert compute.consecutive_idle_weekdays(idle, date(2026, 12, 10), ["sent"]) == 2
    # Mon 7 idle too, then the weekend is skipped and Fri 4 continues the streak
    idle["2026-12-07"]["sent"] = 0
    assert compute.consecutive_idle_weekdays(idle, date(2026, 12, 10), ["sent"]) == 4
    # A day the platform did not return is unknown, not idle
    assert compute.consecutive_idle_weekdays({}, date(2026, 12, 10), ["sent"]) == 0

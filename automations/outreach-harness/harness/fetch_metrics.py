"""Fetch per-client channel metrics into accounts/<client>/reports/daily/<date>-metrics.json.

Runnable standalone: python3 -m harness.fetch_metrics <client-slug> [--demo]
"""

import json
import re
import sys
from datetime import date, datetime, timedelta, timezone

from . import compute, demo
from .adapters.heyreach import HeyReach, HeyReachError
from .adapters.instantly import Instantly, InstantlyError
from .config import client_env, enabled_clients, reports_dir

# HeyReach built-in personalization variables; anything else is a custom field
# that must exist on every lead or the fallback message silently fires.
HEYREACH_STANDARD_VARS = {
    "FIRST_NAME", "LAST_NAME", "FULL_NAME", "COMPANY_NAME", "JOB_TITLE",
    "LOCATION", "HEADLINE", "SUMMARY", "ABOUT", "EMAIL_ADDRESS", "SENDER_NAME",
    "SENDER_FIRST_NAME", "SENDER_LAST_NAME",
}


def sequence_messages(node: dict | None, out: list | None = None) -> list:
    """Flatten a HeyReach sequence tree into (step_type, message, fallback) tuples."""
    if out is None:
        out = []
    if not isinstance(node, dict):
        return out
    payload = node.get("payload") or {}
    for msg in payload.get("messages") or []:
        if msg and msg.strip():
            out.append((node.get("nodeType", "?"), msg, payload.get("fallbackMessage") or ""))
    sequence_messages(node.get("conditionalNode"), out)
    sequence_messages(node.get("unconditionalNode"), out)
    return out


def _custom_var_gaps(hr: HeyReach, campaign: dict, sequence: dict | None) -> dict | None:
    """For each custom variable used in the copy, count leads where it is empty."""
    custom_vars = {
        v.strip()
        for _step, msg, _fb in sequence_messages(sequence)
        for v in re.findall(r"\{([^{}]+)\}", msg)
        if v.strip().upper() not in HEYREACH_STANDARD_VARS
    }
    if not custom_vars or not campaign.get("linkedInUserListId"):
        return None
    try:
        leads = hr.list_leads(campaign["linkedInUserListId"])
    except HeyReachError:
        return None
    gaps = {}
    for var in custom_vars:
        missing = [
            f"{l.get('firstName', '')} {l.get('lastName', '')}".strip()
            for l in leads
            if not next((f.get("value") or "" for f in (l.get("customFields") or [])
                         if f.get("name", "").upper() == var.upper()), "").strip()
        ]
        gaps[var] = {"leads_total": len(leads), "missing": len(missing), "missing_names": missing[:5]}
    return gaps


def fetch_heyreach(cfg: dict, today: date) -> dict:
    key_env = cfg.get("heyreach", {}).get("api_key_env", "HEYREACH_API_KEY")
    key = client_env(cfg).get(key_env, "")
    if not key:
        return {"ok": False, "error": f"missing {key_env} in {cfg.get('env_file')}"}
    hr = HeyReach(key)
    start = (today - timedelta(days=30)).isoformat() + "T00:00:00Z"
    end = today.isoformat() + "T23:59:59Z"
    try:
        campaigns = hr.campaigns()
        stats = hr.overall_stats(start, end)
        accounts = hr.linkedin_accounts()
        out_campaigns = []
        for c in campaigns:
            live = c.get("status") == "IN_PROGRESS"
            lifetime = sequence = gaps = None
            if live:
                # Lifetime funnel from the campaign's own start date, so numbers
                # match the HeyReach UI: acceptance = accepts / invites,
                # reply rate = replies / conversations started.
                c_start = (c.get("startedAt") or start)[:10] + "T00:00:00Z"
                by_day = hr.overall_stats(c_start, end, [c["id"]]).get("byDayStats", {})
                lifetime = compute.window_totals(by_day, date(2000, 1, 1), today, compute.LINKEDIN_DAY_KEYS)
                sequence = hr.campaign_sequence(c["id"])
                gaps = _custom_var_gaps(hr, c, sequence)
            out_campaigns.append({
                "id": c["id"], "name": c["name"], "status": c["status"],
                "list_id": c.get("linkedInUserListId"),
                "started_at": c.get("startedAt"),
                "progressStats": c.get("progressStats", {}),
                "stats_lifetime": lifetime,
                "messages": [m for _s, m, _f in sequence_messages(sequence)],
                "messages_missing_fallback": any(
                    re.search(r"\{[^{}]+\}", m) and not fb.strip()
                    for _s, m, fb in sequence_messages(sequence)
                ),
                "custom_var_gaps": gaps,
                "dedup_flags": {
                    k: c.get(k, False)
                    for k in ("excludeInOtherCampaigns", "excludeHasOtherAccConversations",
                              "excludeFromLeadBlacklist", "excludeFromCompanyBlacklist")
                },
            })
    except HeyReachError as e:
        return {"ok": False, "error": str(e)}
    return {
        "ok": True, "error": None,
        "senders": [f"{a.get('firstName', '')} {a.get('lastName', '')}".strip() for a in accounts],
        "campaigns": out_campaigns,
        "by_day": stats.get("byDayStats", {}),
    }


def _email_steps(campaign: dict) -> list:
    """(subject, body) for every step variant of an Instantly campaign."""
    out = []
    for seq in campaign.get("sequences") or []:
        for step in seq.get("steps") or []:
            for v in step.get("variants") or []:
                out.append((v.get("subject") or "", v.get("body") or ""))
    return out


def fetch_instantly(cfg: dict, today: date) -> dict:
    key_env = cfg.get("instantly", {}).get("api_key_env", "INSTANTLY_API_KEY")
    key = client_env(cfg).get(key_env, "")
    if not key:
        return {"ok": False, "error": f"missing {key_env} in {cfg.get('env_file')}"}
    api = Instantly(key)
    try:
        campaigns = api.campaigns()
        analytics = api.campaign_analytics()
        daily_rows = api.daily_analytics((today - timedelta(days=30)).isoformat(), today.isoformat())
    except InstantlyError as e:
        return {"ok": False, "error": str(e)}
    daily = {}
    for row in daily_rows:
        d = (row.get("date") or "")[:10]
        if d:
            daily[d] = {k: row.get(k, 0) or 0 for k in compute.EMAIL_DAY_KEYS}
    return {
        "ok": True, "error": None,
        "campaigns": [
            {
                "id": c["id"], "name": c.get("name", ""), "status": c.get("status"),
                "analytics": {
                    k: (analytics.get(c["id"]) or {}).get(k, 0) or 0
                    for k in ("leads_count", "contacted_count", "emails_sent_count",
                              "reply_count", "bounced_count", "unsubscribed_count",
                              "completed_count", "open_count")
                },
                "steps": [{"subject": s, "body": b} for s, b in _email_steps(c)],
            }
            for c in campaigns
        ],
        "daily": daily,
    }


def fetch_client(cfg: dict, today: date, use_demo: bool = False) -> dict:
    use_demo = use_demo or bool(cfg.get("demo"))
    snapshot = {
        "client": cfg["slug"],
        "date": today.isoformat(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "schema_version": 2,
        "demo": use_demo,
    }
    derived = {}
    channels = cfg.get("channels", [])
    if "heyreach" in channels:
        hr = demo.heyreach(today) if use_demo else fetch_heyreach(cfg, today)
        snapshot["heyreach"] = hr
        if hr["ok"]:
            derived["linkedin"] = compute.derive_linkedin(hr["by_day"], hr["campaigns"], today, cfg)
    if "instantly" in channels:
        it = demo.instantly(today) if use_demo else fetch_instantly(cfg, today)
        snapshot["instantly"] = it
        if it["ok"]:
            derived["email"] = compute.derive_email(it["daily"], it["campaigns"], today, cfg)
    snapshot["derived"] = derived
    return snapshot


def write_snapshot(cfg: dict, snapshot: dict) -> str:
    path = reports_dir(cfg) / f"{snapshot['date']}-metrics.json"
    path.write_text(json.dumps(snapshot, indent=1, default=str))
    return str(path)


def main() -> None:
    args = sys.argv[1:]
    use_demo = "--demo" in args
    only = next((a for a in args if not a.startswith("--")), None)
    for slug, cfg in enabled_clients().items():
        if only and slug != only:
            continue
        print(write_snapshot(cfg, fetch_client(cfg, date.today(), use_demo)))


if __name__ == "__main__":
    main()

"""Morning Slack digest: built strictly from actions.json + derived metrics,
never from LLM output. Skips silently (with a log line) if Slack env is absent."""

import json
from datetime import date

import httpx

from .config import HARNESS_DIR, harness_env

SLACK_API = "https://slack.com/api/chat.postMessage"

# Which item types land in which digest section. PACING and LEARN stay in the
# brief only: they would be daily noise in Slack.
IMPROVE_TYPES = ("MESSAGING", "LEAD-QUALITY", "EXPERIMENT")
AUDIT_TYPES = ("AUDIT", "SEAT-SAFETY", "DELIVERABILITY", "BLOCKED")


def _post(token: str, payload: dict) -> dict:
    resp = httpx.post(SLACK_API, content=json.dumps(payload),
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                      timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Slack API error: {data.get('error')}")
    return data


def _client_line(result: dict) -> str:
    slug = result["client"]
    if result.get("error"):
        return f"• *{slug}*: ⚠️ run failed"
    items = result.get("actions", {}).get("items", [])
    counts = {
        "refill": sum(1 for i in items if i["type"] == "REFILL" and i.get("campaign")),
        "improve": sum(1 for i in items if i["type"] in IMPROVE_TYPES),
        "audit": sum(1 for i in items if i["type"] in AUDIT_TYPES),
    }
    replies = sum(1 for i in items if i["type"] == "HARVEST")
    kpi = result.get("kpi") or {}
    pace = (f"KPI {kpi['leads']}/{kpi['target']} {'✅' if kpi['leads'] >= kpi['target'] else '⚠️'} · "
            if kpi else "")
    parts = (["💬 replies"] if replies else []) + [f"{k} {v}" for k, v in counts.items() if v]
    return f"• *{slug}*: {pace}" + (" · ".join(parts) if parts else "all clear ✨")


def _client_detail(result: dict) -> str:
    """Tidy thread message: replies first, then Refill / Improve / Audit."""
    slug = result["client"]
    if result.get("error"):
        return f"*{slug}*: ⚠️ run failed: {result['error'][:150]}"
    items = result.get("actions", {}).get("items", [])
    lines = [f"*{slug}*"]
    lines += [f"💬 *{i['short']}*" for i in items if i["type"] == "HARVEST"]

    def label(i):
        return f"{i['campaign']} ({i['short']})" if i.get("campaign") else i["short"]

    refill = [i for i in items if i["type"] == "REFILL"]
    if refill:
        lines.append("*1. Refill:* " + " · ".join(label(i) for i in refill))
    improve = [i for i in items if i["type"] in IMPROVE_TYPES]
    if improve:
        lines += ["*2. Improve:*"] + [f"    • {label(i)}" for i in improve]
    audit = [i for i in items if i["type"] in AUDIT_TYPES]
    if audit:
        lines += ["*3. Audit:*"] + [f"    • {label(i)}" for i in audit]
    if not (refill or improve or audit):
        lines.append("Nothing needs attention today ✨")
    lines.append(f"_→ `/outreach-actions {slug}` · full brief in accounts/{slug}/reports/daily/_")
    return "\n".join(lines)


def post_digest(results: list, force: bool = False) -> bool:
    env = harness_env()
    token, channel = env.get("SLACK_BOT_TOKEN"), env.get("SLACK_OUTREACH_CHANNEL_ID")
    if not token or not channel:
        print("slack: SLACK_BOT_TOKEN / SLACK_OUTREACH_CHANNEL_ID not set, skipping digest")
        return False
    marker = HARNESS_DIR / f".sent-{date.today().isoformat()}"
    if marker.exists() and not force:
        print("slack: digest already sent today, skipping (use --force-slack to resend)")
        return False
    header = {"type": "header",
              "text": {"type": "plain_text", "text": f"☀️ Morning Outreach, {date.today().isoformat()}"}}
    summary = {"type": "section",
               "text": {"type": "mrkdwn", "text": "\n".join(_client_line(r) for r in results)}}
    ts = _post(token, {"channel": channel, "blocks": [header, summary]})["ts"]
    for r in results:
        if not r.get("actions", {}).get("items") and not r.get("error"):
            continue
        _post(token, {"channel": channel, "thread_ts": ts, "blocks": [
            {"type": "section", "text": {"type": "mrkdwn", "text": _client_detail(r)[:2900]}}]})
    marker.touch()
    return True

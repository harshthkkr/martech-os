"""Read-only Slack nudge: overdue meeting action items, tagging each owner.

Best-effort and optional. Needs SLACK_BOT_TOKEN and SLACK_TODO_CHANNEL_ID.
"""

import json
from datetime import datetime

import httpx


def _short(task: str, n: int = 140) -> str:
    t = " ".join(task.split())
    return t if len(t) <= n else t[: n - 1] + "…"


def post_overdue(e: dict, queue: list[dict], team: list[dict]) -> bool:
    token, channel = e.get("SLACK_BOT_TOKEN"), e.get("SLACK_TODO_CHANNEL_ID")
    if not token or not channel:
        print("slack: SLACK_BOT_TOKEN / SLACK_TODO_CHANNEL_ID not set, skipped")
        return False
    today = datetime.now().strftime("%Y-%m-%d")
    late = [q for q in queue if q["ours"] and q["status"] in ("open", "in_progress")
            and q["due"] and q["due"] < today]
    if not late:
        print("slack: nothing overdue, skipped")
        return False

    def mention(owner: str) -> str:
        o = owner.lower()
        for t in team:
            if any(a in o for a in [t["name"].lower(), *t.get("aliases", [])]) and t.get("slack_id"):
                return f"<@{t['slack_id']}>"
        return f"*{owner.split()[0] if owner else 'team'}*"

    groups: dict[str, list[dict]] = {}
    for q in sorted(late, key=lambda x: x["due"]):
        groups.setdefault(mention(q["owner"]), []).append(q)
    lines = [f"⏰ *Overdue from meetings* | {today}", ""]
    for who, items in groups.items():
        lines.append(f"{who}  ({len(items)})")
        for q in items:
            days = (datetime.strptime(today, "%Y-%m-%d") - datetime.strptime(q["due"], "%Y-%m-%d")).days
            lines.append(f"• *{q['client']}*: {_short(q['task'])} _(due {q['due']}, {days}d late)_")
        lines.append("")
    lines.append("_Work them in Claude Code: `/meeting-actions`_")
    resp = httpx.post("https://slack.com/api/chat.postMessage",
                      content=json.dumps({"channel": channel, "text": "\n".join(lines)[:39000],
                                          "unfurl_links": False}),
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                      timeout=15)
    ok = resp.json().get("ok", False)
    print(f"slack: {'posted overdue nudge (' + str(len(late)) + ')' if ok else 'error ' + resp.text[:100]}")
    return ok

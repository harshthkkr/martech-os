"""Deterministic derived numbers. No API calls, no LLM: pure math on the
metrics snapshot, so KPI pace and safety alerts never depend on anything flaky."""

from datetime import date, timedelta

LINKEDIN_DAY_KEYS = [
    "connectionsSent", "connectionsAccepted", "messagesSent",
    "totalMessageStarted", "totalMessageReplies", "autoTaggedInterested",
]
EMAIL_DAY_KEYS = ["sent", "replies", "opened", "clicks"]

# Instantly V2 campaign status codes.
INSTANTLY_LIVE = {1}
INSTANTLY_STOPPED_BY_PLATFORM = {-1: "accounts unhealthy", -2: "bounce protection", -99: "suspended"}


def _as_date(iso: str) -> date:
    return date.fromisoformat(iso[:10])


def window_totals(by_day: dict, start: date, end: date, keys: list) -> dict:
    tot = {k: 0 for k in keys}
    for iso, day in by_day.items():
        if start <= _as_date(iso) <= end:
            for k in keys:
                tot[k] += day.get(k, 0) or 0
    return tot


def rate(num: int, den: int) -> float:
    return round(num / den, 3) if den else 0.0


def week_start(today: date) -> date:
    return today - timedelta(days=today.weekday())


def active_days(by_day: dict, start: date, end: date, send_keys: tuple) -> int:
    return sum(
        1 for iso, day in by_day.items()
        if start <= _as_date(iso) <= end and any(day.get(k) for k in send_keys)
    )


def consecutive_idle_weekdays(by_day: dict, today: date, send_keys: tuple) -> int:
    """Weekdays with zero outbound activity, counting back from yesterday."""
    sent_by_date = {_as_date(iso): sum(day.get(k, 0) or 0 for k in send_keys)
                    for iso, day in by_day.items()}
    n, d = 0, today - timedelta(days=1)
    while d in sent_by_date or d.weekday() >= 5:
        if d.weekday() < 5:  # Mon-Fri only
            if sent_by_date.get(d, 0):
                break
            n += 1
        d -= timedelta(days=1)
        if n > 60:
            break
    return n


def derive_linkedin(by_day: dict, campaigns: list, today: date, cfg: dict) -> dict:
    k = LINKEDIN_DAY_KEYS
    send = ("connectionsSent", "messagesSent")
    y = today - timedelta(days=1)
    d7 = window_totals(by_day, today - timedelta(days=7), y, k)
    d14 = window_totals(by_day, today - timedelta(days=14), y, k)
    yesterday = window_totals(by_day, y, y, k)
    wk = window_totals(by_day, week_start(today), today, k)

    # Runway uses the PLANNED conservative pace, not the observed rate: an idle
    # seat must not make the queue look deeper than it is.
    planned_daily = cfg["guardrails"].get("planned_invites_per_day", 12)
    live = [c for c in campaigns if c.get("status") == "IN_PROGRESS"]
    # Uncontacted = pending only (in queue, no action taken yet). "In progress"
    # means the connection request already went out: in flight, not queue.
    queue_pending = sum(c["progressStats"].get("totalUsersPending", 0) for c in live)
    in_flight = sum(c["progressStats"].get("totalUsersInProgress", 0) for c in live)
    return {
        "yesterday": yesterday, "d7": d7, "d14": d14, "this_week": wk,
        "accept_rate_14d": rate(d14["connectionsAccepted"], d14["connectionsSent"]),
        "reply_per_accept_14d": rate(d14["totalMessageReplies"], d14["connectionsAccepted"]),
        "active_days_7d": active_days(by_day, today - timedelta(days=7), y, send),
        "consecutive_idle_weekdays": consecutive_idle_weekdays(by_day, today, send),
        "interested_this_week": wk["autoTaggedInterested"],
        "queue_pending_leads": queue_pending,
        "leads_in_flight": in_flight,
        "planned_invites_per_day": planned_daily,
        "queue_days_remaining": round(queue_pending / planned_daily, 1) if planned_daily else None,
        "campaigns_in_progress": len(live),
    }


def derive_email(daily: dict, campaigns: list, today: date, cfg: dict) -> dict:
    k = EMAIL_DAY_KEYS
    send = ("sent",)
    y = today - timedelta(days=1)
    live = [c for c in campaigns if c.get("status") in INSTANTLY_LIVE]
    not_contacted = sum(
        max(0, (c["analytics"].get("leads_count") or 0) - (c["analytics"].get("contacted_count") or 0))
        for c in live
    )
    planned_new = cfg["guardrails"].get("planned_new_leads_per_day", 30)
    return {
        "yesterday": window_totals(daily, y, y, k),
        "d7": window_totals(daily, today - timedelta(days=7), y, k),
        "d14": window_totals(daily, today - timedelta(days=14), y, k),
        "this_week": window_totals(daily, week_start(today), today, k),
        "active_days_7d": active_days(daily, today - timedelta(days=7), y, send),
        "consecutive_idle_weekdays": consecutive_idle_weekdays(daily, today, send),
        "queue_not_contacted": not_contacted,
        "planned_new_leads_per_day": planned_new,
        "queue_days_remaining": round(not_contacted / planned_new, 1) if planned_new else None,
        "campaigns_live": len(live),
        "campaigns_stopped_by_platform": [
            {"name": c["name"], "reason": INSTANTLY_STOPPED_BY_PLATFORM[c["status"]]}
            for c in campaigns if c.get("status") in INSTANTLY_STOPPED_BY_PLATFORM
        ],
    }

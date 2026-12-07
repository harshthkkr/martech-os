"""Deterministic action-item rule engine.

metrics snapshot + clients.yaml thresholds (+ loop-state pending actions) in,
actions.json out. Every item carries a gate: the harness itself executes
nothing. Severity: high > medium > low.

Gates:
  OPERATOR         you (the account owner) approve before anything happens
  CLIENT_APPROVAL  prospect-facing change: prepare a review package for the client, never execute
  INFO             nothing to approve, context only
"""

import json
import re
from datetime import date, timedelta
from pathlib import Path

import yaml

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _item(client: str, today: date, seq: int, type_: str, severity: str,
          gate: str, trigger: str, proposal: str, execute_with: str = "",
          campaign: str | None = None, short: str | None = None, channel: str = "") -> dict:
    return {
        "id": f"{today.isoformat()}-{client}-{seq}",
        "type": type_, "severity": severity, "gate": gate, "channel": channel,
        "trigger": trigger, "proposal": proposal, "execute_with": execute_with,
        "campaign": campaign,          # set on per-campaign items
        "short": short or trigger,     # one tidy line for the Slack digest
    }


def load_loop_state(cfg: dict) -> dict:
    path = Path(cfg["account_dir"]) / "loop-state.yaml"
    if not path.exists():
        return {}
    try:
        return yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError:
        return {}


def _phrase_label(p: str) -> str:
    return {"—": "em dash", "–": "en dash"}.get(p, f"'{p}'")


def banned_in(texts: list, banned: list) -> list:
    """Banned phrases (house style, spam words) found in any of the texts."""
    blob = "\n".join(t for t in texts if t).lower()
    return [p for p in banned if p and p.lower() in blob]


def kpi_leads_this_week(cfg: dict, snapshot: dict, loop_state: dict, today: date) -> tuple:
    """The lead ledger (human-verified leads) is the source of truth whenever it
    is in use. Platform 'interested' tags are only a hint."""
    ledger = loop_state.get("lead_ledger") or []
    wk = (today - timedelta(days=today.weekday())).isoformat()
    if ledger:
        return sum(1 for e in ledger if str(e.get("date", "")) >= wk), "qualified lead(s)", "ledger"
    li = (snapshot.get("derived") or {}).get("linkedin") or {}
    return li.get("interested_this_week", 0), "unverified lead(s)", "platform tags"


def evaluate(cfg: dict, snapshot: dict) -> dict:
    client = cfg["slug"]
    today = date.fromisoformat(snapshot["date"])
    g = cfg["guardrails"]
    prospect_gate = "CLIENT_APPROVAL" if g.get("client_approval_required") else "OPERATOR"
    quality_first = cfg.get("motion") == "quality_first"
    banned = (cfg.get("copy_rules") or {}).get("banned_phrases", [])
    loop_state = load_loop_state(cfg)
    derived = snapshot.get("derived") or {}
    dow = today.weekday()  # Mon=0
    items, seq = [], 0

    def add(*args, **kwargs):
        nonlocal seq
        seq += 1
        items.append(_item(client, today, seq, *args, **kwargs))

    # ---------- fetch failures ----------
    for ch in ("heyreach", "instantly"):
        if ch in snapshot and not snapshot[ch].get("ok"):
            add("BLOCKED", "high", "OPERATOR", f"{ch} metrics fetch failed: {snapshot[ch].get('error')}",
                "Fix the API key or connectivity, then re-run the harness with --force", channel=ch)

    # ---------- KPI pacing (all channels) ----------
    leads, lead_label, source = kpi_leads_this_week(cfg, snapshot, loop_state, today)
    target = cfg["kpi"]["leads_per_week"]
    pacing = cfg["kpi"].get("pacing", {})
    floor = pacing.get("fri_floor", 3) if dow >= 4 else pacing.get("wed_floor", 2) if dow >= 2 else 0
    if floor and leads < floor:
        add("PACING", "medium", "INFO",
            f"{leads} {lead_label} this week vs {floor} expected by {'Fri' if dow >= 4 else 'Wed'} "
            f"(target {target}/wk, source: {source})",
            "Prioritise replies first; quality of each conversation beats adding volume"
            if quality_first else "Prioritise HARVEST, then the refill and messaging items below")

    if "linkedin" in derived:
        _linkedin_rules(add, cfg, snapshot, derived["linkedin"], prospect_gate, quality_first, banned, dow)
    if "email" in derived:
        _email_rules(add, cfg, snapshot, derived["email"], prospect_gate, quality_first, banned, dow)

    # ---------- LEARN (Fridays) ----------
    if dow == 4:
        add("LEARN", "low", "OPERATOR", "Friday learn pass",
            "Generate the weekly [REVIEW] insights.md proposal via /outreach-actions "
            "(funnel vs benchmarks, experiment verdicts, reconcile platform tags with the lead ledger)",
            "/outreach-actions")

    # ---------- BLOCKED: aging proposals in loop-state ----------
    for action in loop_state.get("pending_actions") or []:
        if action.get("status") != "proposed":
            continue
        try:
            created = date.fromisoformat(str(action.get("created", ""))[:10])
        except ValueError:
            continue
        if (today - created).days > 7:
            add("BLOCKED", "medium", "OPERATOR",
                f"action '{action.get('id')}' proposed {created.isoformat()} still open ({(today - created).days}d)",
                "Chase or dismiss it in loop-state.yaml")

    dismissed = {a.get("id") for a in loop_state.get("pending_actions") or []
                 if a.get("status") in ("dismissed", "done")}
    items = [i for i in items if i["id"] not in dismissed]
    items.sort(key=lambda i: SEVERITY_ORDER.get(i["severity"], 9))
    return {"client": client, "date": today.isoformat(), "items": items}


def _linkedin_rules(add, cfg, snapshot, d, prospect_gate, quality_first, banned, dow):
    g, ch = cfg["guardrails"], "linkedin"
    hr = snapshot["heyreach"]
    y = d["yesterday"]

    if y["totalMessageReplies"] > 0:
        n = y["totalMessageReplies"]
        add("HARVEST", "high", "OPERATOR",
            f"LinkedIn: {n} repl{'y' if n == 1 else 'ies'} yesterday (SLA per workflows/reply-handling.md)",
            "Open the HeyReach inbox, classify each reply, respond within SLA; log real leads in the ledger",
            "/outreach-actions", short=f"{n} new LinkedIn repl{'y' if n == 1 else 'ies'} waiting", channel=ch)

    idle = d["consecutive_idle_weekdays"]
    if (idle >= 3 if quality_first else idle >= 1) and d["campaigns_in_progress"]:
        add("SEAT-SAFETY", "medium", "OPERATOR",
            f"LinkedIn seat idle {idle} weekday(s) with {d['campaigns_in_progress']} live campaign(s)",
            "Check sender health and the daily schedule. Consistency is the main lever; "
            + ("resume small batches, do not push volume" if quality_first else "resume the planned pace"),
            channel=ch)

    if d["d14"]["connectionsSent"] >= 30 and d["accept_rate_14d"] < g["min_accept_rate_14d"]:
        add("SEAT-SAFETY", "high", "OPERATOR",
            f"14d accept rate {d['accept_rate_14d']:.0%} < {g['min_accept_rate_14d']:.0%} floor "
            f"({d['d14']['connectionsSent']} invites)",
            "Pause the weakest campaign, withdraw stale pending invites, review targeting before more volume",
            channel=ch)

    if y["connectionsSent"] > g["max_invites_per_day"]:
        add("SEAT-SAFETY", "medium", "OPERATOR",
            f"{y['connectionsSent']} invites yesterday > {g['max_invites_per_day']}/day cap for one seat",
            "Lower the daily limits in the HeyReach campaign settings", channel=ch)

    live = [c for c in hr["campaigns"] if c["status"] == "IN_PROGRESS"]
    no_dedup = [c["name"] for c in live if c.get("dedup_flags") and not any(c["dedup_flags"].values())]
    if no_dedup:
        add("SEAT-SAFETY", "high", prospect_gate,
            f"{len(no_dedup)} live campaign(s) have every dedup/exclude flag off: {', '.join(no_dedup)}",
            "Enable excludeInOtherCampaigns + blacklist checks (settings change only); "
            "a finite market must never be double-contacted",
            short="dedup/exclude flags OFF on a live campaign", channel=ch)

    qd = d["queue_days_remaining"]
    if qd is not None and qd < cfg["queue"]["min_days_of_approved_leads"]:
        add("REFILL", "high" if d["queue_pending_leads"] == 0 else "medium", "OPERATOR",
            f"LinkedIn: {d['queue_pending_leads']} uncontacted leads ~ {qd} days at the planned "
            f"{d['planned_invites_per_day']}/day pace (floor {cfg['queue']['min_days_of_approved_leads']} days; "
            f"{d['leads_in_flight']} more are mid-sequence)",
            "Propose a sourcing run. Free sources first (cached enrichments, existing data/ files); "
            "any paid credits need an estimate and an explicit yes",
            "/outreach-actions", channel=ch)

    low = cfg["queue"].get("campaign_low_leads_threshold", 20)
    for c in live:
        p, s = c["progressStats"], c.get("stats_lifetime") or {}
        remaining, in_flight = p.get("totalUsersPending", 0), p.get("totalUsersInProgress", 0)
        inv, acc = s.get("connectionsSent", 0), s.get("connectionsAccepted", 0)
        started, rep = s.get("totalMessageStarted", 0), s.get("totalMessageReplies", 0)
        accept_rate = acc / inv if inv else None
        reply_rate = rep / started if started else None

        if remaining == 0:
            add("REFILL", "high", prospect_gate,
                f"'{c['name']}' has no uncontacted leads left ({in_flight} mid-sequence)",
                "Top up with a screened batch or close the campaign; new lists need approval before upload",
                campaign=c["name"], short="queue empty", channel=ch)
        elif remaining <= 5:
            add("REFILL", "high", prospect_gate,
                f"'{c['name']}' is nearly out of queue ({remaining} uncontacted, {in_flight} mid-sequence)",
                "Prepare the next screened batch now; it will run dry before a new list clears approval",
                campaign=c["name"], short=f"{remaining} left", channel=ch)
        elif remaining < low:
            add("REFILL", "medium", prospect_gate,
                f"'{c['name']}' queue is low ({remaining} uncontacted, floor {low})",
                "Queue the next screened batch into the approval pipeline",
                campaign=c["name"], short=f"{remaining} left", channel=ch)

        if inv >= 15 and accept_rate is not None and accept_rate < g["min_accept_rate_14d"]:
            add("LEAD-QUALITY", "high", prospect_gate,
                f"'{c['name']}' acceptance {accept_rate:.0%} on {inv} invites: low acceptance usually "
                "means list quality or targeting, not messaging",
                "Re-screen the remaining list against the ICP (geo, vertical, size, title) and review "
                "the connection note; hold further invites until reviewed",
                campaign=c["name"], short=f"re-screen the list ({accept_rate:.0%} acceptance)", channel=ch)

        if started >= 8 and reply_rate is not None and reply_rate < g["reply_per_accept_floor"]:
            add("MESSAGING", "medium", prospect_gate,
                f"'{c['name']}' reply rate {reply_rate:.0%} ({rep}/{started} conversations) despite "
                f"{accept_rate:.0%} acceptance",
                "The list is fine, the opener after connect is not landing. Draft 2 variants from "
                "campaigns/copy-bank/ for approval; change one variable only",
                campaign=c["name"], short=f"change the opener ({reply_rate:.0%} reply rate)", channel=ch)

        # AUDIT: copy checks on the live sequence.
        for p_ in banned_in(c.get("messages") or [], banned):
            add("AUDIT", "high", prospect_gate, f"'{c['name']}' copy contains a banned phrase: {_phrase_label(p_)}",
                "Fix the copy in HeyReach (approve the exact revised text)",
                campaign=c["name"], short=f"banned phrase in copy: {_phrase_label(p_)}", channel=ch)
        for var, gap in sorted((c.get("custom_var_gaps") or {}).items()):
            if gap["missing"]:
                add("AUDIT", "high", prospect_gate,
                    f"'{c['name']}': {{{var}}} is empty on {gap['missing']} of {gap['leads_total']} leads "
                    f"({', '.join(gap['missing_names'])}); they get the generic fallback",
                    "Fill the field or remove those leads before they reach that step",
                    campaign=c["name"], short=f"{{{var}}} empty on {gap['missing']} lead(s)", channel=ch)
        if c.get("messages_missing_fallback"):
            add("AUDIT", "medium", prospect_gate,
                f"'{c['name']}' has a personalized message with no fallback",
                "Add a fallback message so leads missing the variable do not get a broken message",
                campaign=c["name"], short="personalized message missing a fallback", channel=ch)


def _email_rules(add, cfg, snapshot, d, prospect_gate, quality_first, banned, dow):
    g, ch = cfg["guardrails"], "email"
    it = snapshot["instantly"]
    y = d["yesterday"]

    if y["replies"] > 0:
        n = y["replies"]
        add("HARVEST", "high", "OPERATOR",
            f"Email: {n} repl{'y' if n == 1 else 'ies'} yesterday (SLA per workflows/reply-handling.md)",
            "Open the Instantly Unibox, classify each reply, respond within SLA; log real leads in the ledger",
            "/outreach-actions", short=f"{n} new email repl{'y' if n == 1 else 'ies'} waiting", channel=ch)

    for s in d["campaigns_stopped_by_platform"]:
        add("DELIVERABILITY", "high", "OPERATOR", f"'{s['name']}' was stopped by Instantly: {s['reason']}",
            "Check inbox health and bounce sources before resuming; never resume blind",
            campaign=s["name"], short=f"stopped by platform ({s['reason']})", channel=ch)

    idle = d["consecutive_idle_weekdays"]
    if (idle >= 3 if quality_first else idle >= 1) and d["campaigns_live"]:
        add("SEAT-SAFETY", "medium", "OPERATOR",
            f"Email: no sends for {idle} weekday(s) with {d['campaigns_live']} live campaign(s)",
            "Check sending accounts, warmup status and the campaign schedule", channel=ch)

    qd = d["queue_days_remaining"]
    if qd is not None and d["campaigns_live"] and qd < cfg["queue"]["min_days_of_approved_leads"]:
        add("REFILL", "high" if d["queue_not_contacted"] == 0 else "medium", "OPERATOR",
            f"Email: {d['queue_not_contacted']} leads not yet contacted ~ {qd} days at "
            f"{d['planned_new_leads_per_day']} new leads/day",
            "Propose a sourcing run; verify every email before upload; paid credits need an explicit yes",
            "/outreach-actions", channel=ch)

    low = cfg["queue"].get("campaign_low_leads_threshold", 20)
    min_sends = g.get("min_sends_for_verdict", 50)
    for c in it["campaigns"]:
        if c.get("status") != 1:
            continue
        a = c["analytics"]
        left = max(0, a["leads_count"] - a["contacted_count"])
        if left == 0:
            add("REFILL", "high", prospect_gate, f"'{c['name']}' has contacted every lead",
                "Add a verified batch or let the sequence finish and close it",
                campaign=c["name"], short="queue empty", channel=ch)
        elif left < low:
            add("REFILL", "medium", prospect_gate, f"'{c['name']}' has {left} leads left to contact",
                "Queue the next verified batch for approval",
                campaign=c["name"], short=f"{left} left", channel=ch)

        sent = a["emails_sent_count"]
        bounce = a["bounced_count"] / sent if sent else 0
        if sent >= 100 and bounce > g.get("max_bounce_rate", 0.03):
            add("DELIVERABILITY", "high", "OPERATOR",
                f"'{c['name']}' bounce rate {bounce:.1%} ({a['bounced_count']}/{sent}) is over "
                f"{g.get('max_bounce_rate', 0.03):.0%}",
                "Pause new sends to this list and re-verify it; check the list source",
                campaign=c["name"], short=f"bounce rate {bounce:.1%}", channel=ch)

        contacted = a["contacted_count"]
        reply_rate = a["reply_count"] / contacted if contacted else None
        if contacted >= min_sends and reply_rate is not None and reply_rate < g.get("min_email_reply_rate", 0.01):
            add("MESSAGING", "medium", prospect_gate,
                f"'{c['name']}' reply rate {reply_rate:.1%} ({a['reply_count']}/{contacted} leads contacted)",
                "Rework the offer or first line with /cold-email-review; test one variable at a time",
                campaign=c["name"], short=f"rework the offer ({reply_rate:.1%} reply rate)", channel=ch)

        texts = [s.get("subject", "") for s in c.get("steps") or []] + \
                [s.get("body", "") for s in c.get("steps") or []]
        for p_ in banned_in(texts, banned):
            add("AUDIT", "high", prospect_gate, f"'{c['name']}' copy contains a banned phrase: {_phrase_label(p_)}",
                "Fix the copy in Instantly (approve the exact revised text)",
                campaign=c["name"], short=f"banned phrase in copy: {_phrase_label(p_)}", channel=ch)


def write_actions(cfg: dict, actions: dict) -> str:
    from .config import reports_dir
    path = reports_dir(cfg) / f"{actions['date']}-actions.json"
    path.write_text(json.dumps(actions, indent=1))
    return str(path)

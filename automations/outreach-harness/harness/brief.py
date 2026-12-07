"""Stage A brief: deterministic markdown from metrics + actions. Stage B
(claude -p via brief_runner) fills the analysis section under the marker; if it
never runs, this brief is still complete and correct."""

from .config import reports_dir
from .rules import kpi_leads_this_week, load_loop_state

ANALYSIS_MARKER = "## Analysis & Recommendations"

GATE_LABEL = {"CLIENT_APPROVAL": "🔒 client approval", "OPERATOR": "you", "INFO": "info"}
SEV_EMOJI = {"high": "🔴", "medium": "🟠", "low": "🟡"}


def _pct(num: float, den: float, digits: int = 0) -> str:
    return f"{num / den:.{digits}%}" if den else "n/a"


def _linkedin(lines: list, snapshot: dict, d: dict) -> None:
    lines += [
        "## LinkedIn (HeyReach)", "",
        f"**Seat:** {d['yesterday']['connectionsSent']} invites yesterday · accept "
        f"{d['accept_rate_14d']:.0%} (14d) · {d['active_days_7d']}/7 active days · queue "
        f"{d['queue_pending_leads']} uncontacted (~{d['queue_days_remaining']} days) · "
        f"{d['leads_in_flight']} mid-sequence", "",
        "| Window | Invites | Accepts | Replies | Interested |", "|---|---|---|---|---|",
    ]
    for label, w in (("Yesterday", d["yesterday"]), ("7d", d["d7"]), ("14d", d["d14"])):
        lines.append(f"| {label} | {w['connectionsSent']} | {w['connectionsAccepted']} "
                     f"| {w['totalMessageReplies']} | {w['autoTaggedInterested']} |")
    live = [c for c in snapshot["heyreach"]["campaigns"] if c["status"] == "IN_PROGRESS"]
    if live:
        lines += ["", "| Campaign | Queue | In flight | Invites | Acceptance | Reply rate | Interested |",
                  "|---|---|---|---|---|---|---|"]
        for c in live:
            p, s = c["progressStats"], c.get("stats_lifetime") or {}
            inv, acc = s.get("connectionsSent", 0), s.get("connectionsAccepted", 0)
            started, rep = s.get("totalMessageStarted", 0), s.get("totalMessageReplies", 0)
            lines.append(f"| {c['name']} | {p.get('totalUsersPending', 0)} | {p.get('totalUsersInProgress', 0)} "
                         f"| {inv} | {_pct(acc, inv)} | {_pct(rep, started)} | {s.get('autoTaggedInterested', 0)} |")
    lines.append("")


def _email(lines: list, snapshot: dict, d: dict) -> None:
    lines += [
        "## Email (Instantly)", "",
        f"**Sending:** {d['yesterday']['sent']} emails yesterday · {d['active_days_7d']}/7 active days · "
        f"{d['queue_not_contacted']} leads not yet contacted (~{d['queue_days_remaining']} days)", "",
        "| Window | Sent | Replies |", "|---|---|---|",
    ]
    for label, w in (("Yesterday", d["yesterday"]), ("7d", d["d7"]), ("14d", d["d14"])):
        lines.append(f"| {label} | {w['sent']} | {w['replies']} |")
    live = [c for c in snapshot["instantly"]["campaigns"] if c.get("status") == 1]
    if live:
        lines += ["", "| Campaign | Left to contact | Contacted | Sent | Reply rate | Bounce rate |",
                  "|---|---|---|---|---|---|"]
        for c in live:
            a = c["analytics"]
            lines.append(f"| {c['name']} | {max(0, a['leads_count'] - a['contacted_count'])} | "
                         f"{a['contacted_count']} | {a['emails_sent_count']} | "
                         f"{_pct(a['reply_count'], a['contacted_count'], 1)} | "
                         f"{_pct(a['bounced_count'], a['emails_sent_count'], 1)} |")
    lines.append("")


def render(cfg: dict, snapshot: dict, actions: dict) -> str:
    from datetime import date
    derived = snapshot.get("derived") or {}
    today = date.fromisoformat(snapshot["date"])
    leads, lead_label, source = kpi_leads_this_week(cfg, snapshot, load_loop_state(cfg), today)
    target = cfg["kpi"]["leads_per_week"]
    lines = [f"# {cfg['slug']}: Morning Outreach Brief, {snapshot['date']}", ""]
    if snapshot.get("demo"):
        lines += ["> Demo data. Set `demo: false` in clients.yaml and add API keys to go live.", ""]
    lines.append(f"**KPI pace:** {leads} {lead_label} this week vs target {target}/wk "
                 f"({'✅ on pace' if leads >= target else '⚠️ behind'}; source: {source})")
    if cfg.get("motion") == "quality_first":
        lines.append("**Quality-first client:** no volume pushes; every contact must be ICP-fit and screened.")
    lines.append("")
    if "linkedin" in derived:
        _linkedin(lines, snapshot, derived["linkedin"])
    if "email" in derived:
        _email(lines, snapshot, derived["email"])

    lines += ["## Action items", ""]
    if not actions["items"]:
        lines.append("Nothing triggered today. Seats healthy, queues full, no replies pending.")
    for item in actions["items"]:
        gate = GATE_LABEL.get(item["gate"], item["gate"])
        lines += [
            f"- {SEV_EMOJI.get(item['severity'], '')} **[{item['type']}]** {item['trigger']}",
            f"  - Proposal: {item['proposal']}",
            f"  - Gate: {gate}" + (f" · Execute: `{item['execute_with']}`" if item["execute_with"] else ""),
        ]
    lines += ["", ANALYSIS_MARKER, "", "_Pending: filled by /outreach-brief (best-effort)._", ""]
    return "\n".join(lines)


def write_brief(cfg: dict, snapshot: dict, actions: dict) -> str:
    path = reports_dir(cfg) / f"{snapshot['date']}-brief.md"
    path.write_text(render(cfg, snapshot, actions))
    return str(path)

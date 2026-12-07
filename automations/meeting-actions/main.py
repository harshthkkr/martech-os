"""Meeting action-items agent.

Pulls new Fathom recordings, extracts action items from each transcript with a
headless Claude call, maps each meeting to a client folder, and adds the items to
a review queue. Read-only toward the outside world: it never sends, posts to
clients, or changes campaigns. Work happens later via /meeting-actions, with
your approval on every step.

    python3 main.py                  # normal run (cron)
    python3 main.py --since 2026-01-15
    python3 main.py --reprocess <recording_id>
    python3 main.py --no-claude      # fetch + queue meetings for interactive extraction
    python3 main.py --no-slack --dry-run
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

import store
import yaml
from dotenv import dotenv_values

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
STATE = HERE / "state"
QUEUE = STATE / "queue.json"
PROCESSED = STATE / "processed.json"
TRANSCRIPTS = STATE / "transcripts"
FATHOM_API = "https://api.fathom.ai/external/v1/meetings"
MAX_TRANSCRIPT_CHARS = 150_000

ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "task": {"type": "string"},
                    "owner": {"type": "string"},
                    "ours": {"type": "boolean"},
                    "due": {"type": "string"},
                    "type": {"type": "string"},
                    "proposed_next_step": {"type": "string"},
                    "gate": {"type": "string", "enum": ["NONE", "USER_APPROVAL", "CLIENT_APPROVAL"]},
                    "evidence": {"type": "string"},
                },
                "required": ["task", "owner", "ours", "due", "type", "proposed_next_step", "gate", "evidence"],
            },
        }
    },
    "required": ["items"],
}


# ---------- io helpers ----------

def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text())
    return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(path)


def load_config() -> dict:
    return yaml.safe_load((HERE / "config.yaml").read_text())


def env() -> dict:
    """Repo-root .env first, then this folder's .env (wins), then the process env."""
    import os
    out = {k: v for k, v in dotenv_values(REPO / ".env").items() if v}
    out.update({k: v for k, v in dotenv_values(HERE / ".env").items() if v})
    for key in ("FATHOM_API_KEY", "SLACK_BOT_TOKEN", "SLACK_TODO_CHANNEL_ID"):
        if os.environ.get(key):
            out[key] = os.environ[key]
    return out


# ---------- fathom ----------

def fetch_meetings(api_key: str, created_after: str) -> list[dict]:
    meetings, cursor = [], None
    with httpx.Client(timeout=60, headers={"X-Api-Key": api_key}) as client:
        while True:
            params = {"created_after": created_after, "include_transcript": "true",
                      "include_summary": "true"}
            if cursor:
                params["cursor"] = cursor
            resp = client.get(FATHOM_API, params=params)
            resp.raise_for_status()
            data = resp.json()
            meetings.extend(data.get("items") or [])
            cursor = data.get("next_cursor")
            if not cursor:
                return meetings


def transcript_text(meeting: dict) -> str:
    lines = []
    for row in meeting.get("transcript") or []:
        who = (row.get("speaker") or {}).get("display_name") or "Unknown"
        lines.append(f"[{row.get('timestamp', '')}] {who}: {row.get('text', '')}")
    text = "\n".join(lines)
    return text[:MAX_TRANSCRIPT_CHARS]


def summary_text(meeting: dict) -> str:
    s = meeting.get("default_summary") or {}
    md = s.get("markdown_formatted") or ""
    md = re.sub(r"\]\(https://fathom\.video[^)]*\)", "]", md)  # strip deep links
    md = md.replace("[", "")
    return md[:6000]


def next_steps(meeting: dict) -> list[dict]:
    """Parse the '## Next Steps' section of Fathom's summary into [{owner, task}].

    Handles both shapes Fathom emits:
      - **Alex:**             (owner header, tasks nested below)
          - Draft the emails.
      - **Sam:** Discuss X.   (owner + task inline)
    """
    md = ((meeting.get("default_summary") or {}).get("markdown_formatted") or "")
    md = re.sub(r"\]\(https?://[^)]*\)", "", md).replace("[", "").replace("\\~", "~")
    m = re.search(r"^##\s*Next Steps\s*$(.*?)(?=^##\s|\Z)", md, re.S | re.M | re.I)
    if not m:
        return []
    steps, owner = [], "unassigned"
    for line in m.group(1).splitlines():
        if not line.strip().startswith("-"):
            continue
        body = line.strip()[1:].strip()
        head = re.match(r"\*\*(.+?):?\*\*:?\s*(.*)", body)
        if head:
            owner, rest = head.group(1).strip().rstrip(":"), head.group(2).strip()
            if rest:
                steps.append({"owner": owner, "task": rest})
        elif body:
            steps.append({"owner": owner, "task": body.replace("**", "")})
    return steps


def is_ours(owner: str, cfg: dict) -> bool:
    o = owner.lower()
    for t in cfg["team"]:
        if any(a in o for a in [t["name"].lower(), *t.get("aliases", [])]):
            return True
    return o in (cfg.get("agency_name", "agency").lower(), "we", "team", "us")


def fallback_items(steps: list[dict], cfg: dict) -> list[dict]:
    """Items straight from Fathom's Next Steps, used when the Claude call fails."""
    return [{"task": s["task"], "owner": s["owner"], "ours": is_ours(s["owner"], cfg), "due": "",
             "type": "other", "proposed_next_step": "", "gate": "USER_APPROVAL",
             "evidence": "Fathom summary: Next Steps", "source": "fathom_next_steps"} for s in steps]


def map_client(meeting: dict, cfg: dict) -> str:
    domains = {(i.get("email_domain") or "").lower() for i in meeting.get("calendar_invitees") or []}
    title = (meeting.get("title") or meeting.get("meeting_title") or "").lower()
    for slug, c in cfg["clients"].items():
        if domains & {d.lower() for d in c.get("domains") or []}:
            return slug
    for slug, c in cfg["clients"].items():
        if any(k in title for k in c.get("title_keywords") or []):
            return slug
    return cfg.get("default_client", "internal")


# ---------- extraction ----------

def extract_items(meeting: dict, client: str, cfg: dict, steps: list[dict]) -> list[dict] | None:
    claude = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
    if not Path(claude).exists():
        print("  claude CLI not found")
        return None
    approval_clients = ", ".join(s for s, c in cfg["clients"].items() if c.get("client_approval")) or "none"
    steps_md = "\n".join(f"- {s['owner']}: {s['task']}" for s in steps) or "(none, extract from transcript)"
    prompt = (HERE / "prompts" / "extract.md").read_text().format(
        agency=cfg.get("agency_name", "the agency"),
        team=", ".join(t["name"] for t in cfg["team"]),
        client=client,
        title=meeting.get("title"),
        date=meeting.get("created_at", "")[:10],
        summary=summary_text(meeting),
        next_steps=steps_md,
        approval_clients=approval_clients,
    )
    cmd = [claude, "-p", prompt, "--tools", "", "--output-format", "json",
           "--json-schema", json.dumps(ITEM_SCHEMA)]
    if cfg.get("model"):
        cmd += ["--model", cfg["model"]]
    try:
        proc = subprocess.run(cmd, input="TRANSCRIPT:\n" + transcript_text(meeting),
                              capture_output=True, text=True, timeout=600, cwd=HERE)
    except (subprocess.TimeoutExpired, OSError) as e:
        print(f"  extraction failed: {e}")
        return None
    if proc.returncode != 0:
        print(f"  claude exited {proc.returncode}: {(proc.stderr or proc.stdout)[:300]}")
        return None
    try:
        envelope = json.loads(proc.stdout)
        data = envelope.get("structured_output")
        if data is None:
            raw = envelope.get("result", "")
            m = re.search(r"\{.*\}", raw, re.S)
            data = json.loads(m.group(0)) if m else None
        return list(data["items"])
    except (json.JSONDecodeError, KeyError, TypeError, AttributeError) as e:
        print(f"  could not parse extraction output: {e}")
        return None


# ---------- outputs ----------

def meeting_note_path(client: str, meeting: dict) -> Path:
    day = meeting.get("created_at", "")[:10]
    return REPO / "accounts" / client / "reports" / "meetings" / f"{day}-{meeting['recording_id']}.md"


def write_meeting_note(client: str, meeting: dict, items: list[dict] | None) -> Path:
    path = meeting_note_path(client, meeting)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = [f"# {meeting.get('title')} ({meeting.get('created_at', '')[:10]})", "",
           f"Recording: {meeting.get('url')}", ""]
    if items is None:
        out += ["_Action items not extracted yet. Run `/meeting-actions` to extract them._"]
    elif not items:
        out += ["_No action items found._"]
    else:
        out += ["| # | Task | Owner | Due | Gate | Status |", "|---|------|-------|-----|------|--------|"]
        for it in items:
            out.append(f"| {it['id']} | {it['task']} | {it['owner']} | {it['due'] or '-'} | "
                       f"{it['gate']} | {it['status']} |")
    out += ["", "## Fathom summary", "", summary_text(meeting)]
    path.write_text("\n".join(out) + "\n")
    return path


# ---------- main ----------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="YYYY-MM-DD; default = last run or lookback_days")
    ap.add_argument("--reprocess", help="recording_id to extract again")
    ap.add_argument("--no-claude", action="store_true")
    ap.add_argument("--no-slack", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print items, write nothing")
    args = ap.parse_args()

    cfg, e = load_config(), env()
    if not e.get("FATHOM_API_KEY"):
        print("FATHOM_API_KEY missing: add it to the repo-root .env (see .env.example)")
        return 1

    processed = load_json(PROCESSED, {"last_run": None, "recordings": {}})
    reprocessed: set[str] = set()
    now = datetime.now(timezone.utc)
    if args.since:
        after = f"{args.since}T00:00:00Z"
    elif processed["last_run"]:
        # small overlap so late-finishing recordings are not missed; dedupe by id
        after = (datetime.fromisoformat(processed["last_run"]) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    else:
        after = (now - timedelta(days=cfg.get("lookback_days", 7))).strftime("%Y-%m-%dT%H:%M:%SZ")

    print(f"=== meeting-actions {now:%Y-%m-%d %H:%M} UTC | since {after} ===")
    meetings = fetch_meetings(e["FATHOM_API_KEY"], after)
    print(f"fathom: {len(meetings)} meeting(s)")

    new_items, pending = [], []
    for m in sorted(meetings, key=lambda x: x.get("created_at", "")):
        rid = str(m["recording_id"])
        prior = processed["recordings"].get(rid, {}).get("status")
        if prior == "done" and rid != args.reprocess:
            continue
        if not m.get("transcript"):
            print(f"- {m.get('title')}: no transcript yet, will retry next run")
            continue
        client = map_client(m, cfg)
        print(f"- {m.get('title')} -> {client}")

        steps = next_steps(m)
        items = None if args.no_claude else extract_items(m, client, cfg, steps)
        if items is None and steps:
            print(f"  using Fathom Next Steps as-is ({len(steps)} item(s))")
            items = fallback_items(steps, cfg)
        if args.dry_run:
            print(json.dumps(items, indent=2))
            continue

        TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
        (TRANSCRIPTS / f"{rid}.txt").write_text(transcript_text(m))
        if rid == args.reprocess:
            reprocessed.add(rid)

        if items is None:
            processed["recordings"][rid] = {"status": "needs_extraction", "client": client,
                                            "title": m.get("title"), "date": m.get("created_at", "")[:10],
                                            "url": m.get("url")}
            pending.append(m.get("title"))
            write_meeting_note(client, m, None)
            continue

        stamped = []
        for n, it in enumerate(items, 1):
            it.update({
                "id": f"{rid}-{n}", "recording_id": rid, "client": client,
                "meeting_title": m.get("title"), "meeting_date": m.get("created_at", "")[:10],
                "url": m.get("url"), "status": "open" if it["ours"] else "waiting",
                "created": now.strftime("%Y-%m-%d"), "notes": "",
            })
            stamped.append(it)
        new_items.extend(stamped)
        note = write_meeting_note(client, m, stamped)
        processed["recordings"][rid] = {"status": "done", "client": client, "title": m.get("title"),
                                        "date": m.get("created_at", "")[:10], "url": m.get("url"),
                                        "items": len(stamped), "note": str(note.relative_to(REPO))}
        print(f"  {len(stamped)} item(s) -> {note.relative_to(REPO)}")

    if args.dry_run:
        return 0
    processed["last_run"] = now.isoformat()
    save_json(PROCESSED, processed)
    # Merge under the lock: button clicks may have changed statuses during extraction.
    with store.locked_queue() as queue:
        if reprocessed:
            queue[:] = [q for q in queue if q["recording_id"] not in reprocessed or q["status"] != "open"]
        known = {q["id"] for q in queue}
        queue.extend(i for i in new_items if i["id"] not in known)
        if not args.no_slack:
            import slack_nudge
            try:  # read-only overdue nudge
                slack_nudge.post_overdue(e, queue, cfg["team"])
            except Exception as ex:  # slack is best-effort
                print(f"slack: failed ({ex})")
    print(f"done: {len(new_items)} new item(s), {len(pending)} pending extraction")
    return 0


if __name__ == "__main__":
    sys.exit(main())

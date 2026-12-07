"""Read/update the meeting action-item queue. Used by /meeting-actions.

    python3 queue_cli.py list [--client acme-analytics] [--all] [--waiting]
    python3 queue_cli.py show <id>
    python3 queue_cli.py set <id> <open|in_progress|done|skipped|dismissed|waiting> ["note"]
    python3 queue_cli.py add <client> <owner> "<task>"     # manual item
    python3 queue_cli.py pending                           # meetings still needing extraction
"""

import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUEUE = HERE / "state" / "queue.json"
PROCESSED = HERE / "state" / "processed.json"
STATUSES = {"open", "in_progress", "done", "skipped", "dismissed", "waiting"}
GATE_ORDER = {"NONE": 0, "USER_APPROVAL": 1, "CLIENT_APPROVAL": 2}


sys.path.insert(0, str(HERE))
import store  # noqa: E402


def sort_key(i):
    return (i["due"] or "9999", i["meeting_date"], GATE_ORDER.get(i["gate"], 1))


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    cmd = argv[0]
    with store.locked_queue() as q:
        return run(cmd, argv, q)


def run(cmd, argv, q):
    if cmd == "list":
        client = argv[argv.index("--client") + 1] if "--client" in argv else None
        want = ({"waiting"} if "--waiting" in argv else
                STATUSES if "--all" in argv else {"open", "in_progress"})
        rows = [i for i in q if i["status"] in want and (not client or i["client"] == client)]
        for i in sorted(rows, key=sort_key):
            print(f"{i['id']:<14} {i['status']:<11} {i['client']:<13} {i['due'] or '-':<10} "
                  f"{i['gate']:<15} {i['owner']}: {i['task'][:90]}")
        print(f"{len(rows)} item(s)")
    elif cmd == "show":
        item = next((i for i in q if i["id"] == argv[1]), None)
        print(json.dumps(item, indent=2, ensure_ascii=False) if item else "not found")
    elif cmd == "set":
        iid, status = argv[1], argv[2]
        if status not in STATUSES:
            print(f"status must be one of {sorted(STATUSES)}")
            return 1
        for i in q:
            if i["id"] == iid:
                i["status"] = status
                i["updated"] = date.today().isoformat()
                if len(argv) > 3:
                    i["notes"] = (i.get("notes", "") + f"\n[{i['updated']}] {argv[3]}").strip()
                print(f"{iid} -> {status}")
                return 0
        print("not found")
        return 1
    elif cmd == "add":
        client, owner, task = argv[1], argv[2], argv[3]
        n = sum(1 for i in q if i["id"].startswith("manual-")) + 1
        q.append({"id": f"manual-{n}", "recording_id": "", "client": client, "meeting_title": "manual",
                  "meeting_date": date.today().isoformat(), "url": "", "task": task, "owner": owner,
                  "ours": True, "due": "", "type": "other", "proposed_next_step": "",
                  "gate": "USER_APPROVAL", "evidence": "", "status": "open",
                  "created": date.today().isoformat(), "notes": ""})
        print(f"added manual-{n}")
    elif cmd == "pending":
        p = json.loads(PROCESSED.read_text()) if PROCESSED.exists() else {"recordings": {}}
        for rid, r in p["recordings"].items():
            if r["status"] == "needs_extraction":
                print(f"{rid}  {r['date']}  {r['client']:<13} {r['title']}  transcript: state/transcripts/{rid}.txt")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

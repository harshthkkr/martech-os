"""Orchestrator: fetch → rules → brief → (Claude analysis) → Slack digest.

Usage:
  python3 -m harness.run --all [--force] [--force-slack] [--no-claude] [--no-slack] [--demo]
  python3 -m harness.run --client acme-analytics --demo --no-claude
Idempotent: skips a client whose brief already exists today unless --force.
"""

import argparse
import traceback
from datetime import date

from . import brief, brief_runner, fetch_metrics, rules, slack_digest
from .config import enabled_clients, reports_dir


def run_client(cfg: dict, today: date, force: bool, with_claude: bool, use_demo: bool) -> dict:
    slug = cfg["slug"]
    result = {"client": slug, "error": None}
    brief_path = reports_dir(cfg) / f"{today.isoformat()}-brief.md"
    if brief_path.exists() and not force:
        print(f"{slug}: brief already exists for {today}, skipping (--force to redo)")
        result["skipped"] = True
        return result
    try:
        snap = fetch_metrics.fetch_client(cfg, today, use_demo)
        fetch_metrics.write_snapshot(cfg, snap)
        actions = rules.evaluate(cfg, snap)
        rules.write_actions(cfg, actions)
        result["brief_path"] = brief.write_brief(cfg, snap, actions)
        leads, _label, _src = rules.kpi_leads_this_week(cfg, snap, rules.load_loop_state(cfg), today)
        result["kpi"] = {"leads": leads, "target": cfg["kpi"]["leads_per_week"]}
        result["actions"] = actions
        if with_claude:
            brief_runner.run(slug, today.isoformat())
        print(f"{slug}: {len(actions['items'])} action item(s) → {result['brief_path']}")
    except Exception as e:  # one client failing never kills the run
        traceback.print_exc()
        result["error"] = f"{type(e).__name__}: {e}"
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--client")
    ap.add_argument("--force", action="store_true", help="redo today's brief")
    ap.add_argument("--force-slack", action="store_true", help="resend today's digest")
    ap.add_argument("--no-claude", action="store_true", help="skip the Stage B analysis")
    ap.add_argument("--no-slack", action="store_true", help="do not post the digest")
    ap.add_argument("--demo", action="store_true", help="use built-in sample data, no API keys")
    args = ap.parse_args()
    if not (args.all or args.client):
        ap.error("pass --all or --client <slug>")

    today = date.today()
    clients = enabled_clients()
    if args.client:
        clients = {k: v for k, v in clients.items() if k == args.client}
        if not clients:
            raise SystemExit(f"unknown or disabled client: {args.client}")

    results = [run_client(cfg, today, args.force, not args.no_claude, args.demo) for cfg in clients.values()]
    results = [r for r in results if not r.get("skipped")]
    if results and not args.no_slack:
        slack_digest.post_digest(results, force=args.force_slack)
    if any(r.get("error") for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

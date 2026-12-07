#!/usr/bin/env python3
"""Run tracker for unattended jobs (cloud routines and local scheduled scripts).

Keeps run history, last-run state and failures in git, next to the client:

    accounts/<client>/runs/history.jsonl   one line per run (append-only)
    accounts/<client>/runs/state.json      per job: last run, last ok, failures, coverage
    accounts/<client>/runs/STATUS.md       human-readable view (rendered on GitHub)

Cloud routines start from a fresh checkout, so git is the only memory that survives
between runs. Every run pulls first and commits (and in the cloud, pushes) at the end.

Failures are classified so the next run knows what to do:
    auth       key revoked/invalid (HTTP 401)         -> needs a human; preflight rechecks daily
    quota      monthly limit / credits (HTTP 402/403) -> retry automatically once headroom is back
    config     missing env var / setup                -> needs a human
    transient  network, timeout, 429, 5xx             -> retried in-run and on the next run
    unknown    anything else                          -> notify, retry next run

Notifications go to Slack (bot token + alerts channel) on: a new failure, a change of
error class, every 3rd consecutive failure, a new warning, and recovery.
Env: SLACK_BOT_TOKEN + ROUTINE_ALERTS_CHANNEL_ID (keep alerts in their own channel).
Without them the alert is printed and shown in STATUS.md, never lost silently.

Library use:
    from run_tracker import Run
    with Run("acme-analytics", "weekly_signals", window=("2026-01-05", "2026-01-11"), push=True) as run:
        run.cost_usd += 0.47
        run.coverage["us"] = "224/224"
        run.partial("EU scan not finished")            # or run.warn("HEYREACH_API_KEY not set")

CLI (for Claude-driven routine steps):
    run_tracker.py status   --client acme-analytics
    run_tracker.py due      --client acme-analytics --job weekly_signals --every-days 7
    run_tracker.py record   --client acme-analytics --job daily_funding --status ok --window 2026-01-12 2026-01-12 --rows 1 --notes "..." --push
    run_tracker.py annotate --client acme-analytics --job weekly_signals --rows 2 --notes "..." --push
    run_tracker.py preflight-apify --client acme-analytics --job weekly_signals --est-usd 1.5 --key-env APIFY_API_TOKEN --push
    run_tracker.py check-stale --client acme-analytics   # alert on jobs that stopped running
    run_tracker.py notify-test
"""
from __future__ import annotations

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ALERTS_CHANNEL = ""  # set ROUTINE_ALERTS_CHANNEL_ID in .env
IS_CLOUD = bool(os.environ.get("CLAUDE_CODE_REMOTE") or os.environ.get("CLOUD_ROUTINE"))

# Expected cadence per job, for check-stale and STATUS.md, in days.
# Configure in cadence.json next to this script: {"<client>/<job>": <days>, ...}
def _load_cadence() -> dict:
    f = Path(__file__).with_name("cadence.json")
    if not f.exists():
        return {}
    raw = json.loads(f.read_text())
    return {tuple(k.split("/", 1)): v for k, v in raw.items() if "/" in k and not k.startswith("_")}


CADENCE = _load_cadence()

FIX_HINT = {
    "auth": "Key revoked or invalid. Replace it in the routine environment (or local .env). Preflight rechecks every run, so the job resumes by itself once fixed.",
    "quota": "Monthly limit or credits exhausted. Raise the limit or wait for the cycle reset. Retries automatically once there is headroom.",
    "config": "Missing setting or env var. Add it to the routine environment.",
    "transient": "Network or provider hiccup. Will retry on the next run.",
    "unknown": "Unexpected error. Check the log; the next run retries.",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def runs_dir(client: str) -> Path:
    return REPO / "accounts" / client / "runs"


def classify(text: str) -> str:
    t = (text or "").lower()
    if re.search(r"\b401\b|user-or-token-not-found|token is not valid|unauthori[sz]ed|invalid api key", t):
        return "auth"
    if re.search(r"\b40[23]\b.*(limit|platform-feature-disabled|actor-disabled|usage)|monthly usage|"
                 r"insufficient (credits|balance)|low .*credits|quota", t):
        return "quota"
    if re.search(r"not set|missing|no such file|not connected|keyerror|environment variable", t):
        return "config"
    if re.search(r"timed? ?out|timeout|connection|temporar|dns|name resolution|\b429\b|\b50[0234]\b|"
                 r"reset by peer|remote end closed", t):
        return "transient"
    return "unknown"


# ---------------------------------------------------------------------------
# env + git
# ---------------------------------------------------------------------------

def load_env_files():
    """Fill missing env vars from local .env files (local runs only; values never printed)."""
    for f in [REPO / ".env", REPO / "automations/outreach-harness/.env", REPO / "automations/hiring-signals/.env",
              Path(__file__).with_name(".env")]:
        if not f.exists():
            continue
        for line in f.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def git(*args, check=False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=check)


def git_pull(enabled: bool = True):
    """Only in the cloud or when we will push: never rebase a local working copy by surprise."""
    if not enabled:
        return
    r = git("pull", "--rebase", "--autostash", "-q")
    if r.returncode:
        print(f"[run-tracker] git pull failed, using local state: {r.stderr.strip()[:200]}")


def git_commit_push(paths: list[Path], message: str, push: bool) -> str:
    if os.environ.get("RUN_TRACKER_NO_GIT"):
        return "git disabled (RUN_TRACKER_NO_GIT)"
    rel = [str(p.relative_to(REPO)) for p in paths if p.exists() or git("ls-files", "--error-unmatch", str(p)).returncode == 0]
    if not rel:
        return "nothing to commit"
    git("add", "-A", "--", *rel)
    if not git("diff", "--cached", "--quiet", "--", *rel).returncode:
        return "no changes"
    r = git("commit", "-q", "-m", message, "--", *rel)
    if r.returncode:
        return f"commit failed: {r.stderr.strip()[:200]}"
    if not push:
        return "committed locally (not pushed)"
    for attempt in range(4):
        r = git("push", "-q")
        if not r.returncode:
            return "pushed"
        git("pull", "--rebase", "--autostash", "-q")
        time.sleep(3 * (attempt + 1))
    return f"push failed: {r.stderr.strip()[:200]}"


# ---------------------------------------------------------------------------
# state
# ---------------------------------------------------------------------------

def load_state(client: str) -> dict:
    p = runs_dir(client) / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"client": client, "jobs": {}}


def save_state(client: str, state: dict):
    d = runs_dir(client)
    d.mkdir(parents=True, exist_ok=True)
    (d / "state.json").write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    render_status(client, state)


def append_history(client: str, entry: dict):
    d = runs_dir(client)
    d.mkdir(parents=True, exist_ok=True)
    with (d / "history.jsonl").open("a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_history(client: str) -> list[dict]:
    p = runs_dir(client) / "history.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def days_since(date_str: str | None) -> float | None:
    if not date_str:
        return None
    d = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - d).total_seconds() / 86400


def render_status(client: str, state: dict):
    lines = [f"# {client} run status", "",
             f"_Updated {now_iso()} by `automations/run-tracker/run_tracker.py`. History: `history.jsonl`._", "",
             "| Job | Health | Last run | Last status | Last ok | Window covered to | Fails in a row | Last error |",
             "|-----|--------|----------|-------------|---------|-------------------|----------------|------------|"]
    for job, j in sorted(state.get("jobs", {}).items()):
        cad = CADENCE.get((client, job))
        age = days_since(j.get("last_ok"))
        health = "OK"
        if j.get("consecutive_failures"):
            health = "FAILING"
        elif j.get("last_status") == "partial":
            health = "PARTIAL"
        elif cad and (age is None or age > cad * 1.5 + 0.5):
            health = "STALE"
        err = (j.get("last_error") or "").replace("|", "/")[:120]
        cls = f"[{j.get('last_error_class')}] " if j.get("consecutive_failures") else ""
        lines.append(f"| {job} | {health} | {j.get('last_run', '')[:16]} | {j.get('last_status', '')} | "
                     f"{(j.get('last_ok') or '')[:16]} | {j.get('last_window_end', '')} | "
                     f"{j.get('consecutive_failures', 0)} | {cls}{err if j.get('consecutive_failures') else ''} |")
    open_alerts = [(job, j) for job, j in state.get("jobs", {}).items() if j.get("consecutive_failures")]
    if open_alerts:
        lines += ["", "## Needs attention", ""]
        for job, j in open_alerts:
            lines.append(f"- **{job}** ({j.get('last_error_class')}): {j.get('last_error', '')[:300]}. "
                         f"{FIX_HINT.get(j.get('last_error_class'), '')}")
    warns = [(job, w) for job, j in state.get("jobs", {}).items() for w in j.get("warnings", [])]
    if warns:
        lines += ["", "## Warnings", ""] + [f"- **{job}**: {w}" for job, w in warns]
    (runs_dir(client) / "STATUS.md").write_text("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# notifications
# ---------------------------------------------------------------------------

def notify(text: str) -> str:
    token = os.environ.get("SLACK_BOT_TOKEN")
    channel = os.environ.get("ROUTINE_ALERTS_CHANNEL_ID") or ALERTS_CHANNEL
    if not (token and channel):
        print(f"[run-tracker] ALERT (Slack not configured): {text}")
        return "not configured"
    body = json.dumps({"channel": channel, "text": text, "unfurl_links": False}).encode()
    req = urllib.request.Request("https://slack.com/api/chat.postMessage", data=body, method="POST",
                                 headers={"Authorization": f"Bearer {token}",
                                          "Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            resp = json.load(r)
        if resp.get("ok"):
            return "sent"
        print(f"[run-tracker] Slack error: {resp.get('error')}")
        return f"slack error: {resp.get('error')}"
    except Exception as e:
        print(f"[run-tracker] Slack post failed: {e}")
        return f"failed: {e}"


def label(client: str) -> str:
    return client


def decide_alert(client: str, job: str, prev: dict, entry: dict) -> str | None:
    st, cls = entry["status"], entry.get("error_class")
    fails = prev.get("consecutive_failures", 0)
    where = "cloud routine" if entry.get("host") == "cloud" else entry.get("host", "")
    win = f" (window {entry['window_start']} to {entry['window_end']})" if entry.get("window_start") else ""
    msg = None
    if st == "error":
        n = fails + 1
        if n == 1 or cls != prev.get("last_error_class") or n % 3 == 0:
            last_ok = (prev.get("last_ok") or "never")[:10]
            msg = (f":red_circle: *{label(client)} {job}* failed{win}, {where}\n"
                   f"*{cls}*: {entry.get('error', '')[:400]}\n"
                   f"Fails in a row: {n}. Last ok: {last_ok}.\nFix: {FIX_HINT.get(cls, '')}")
    elif st == "partial" and prev.get("last_status") != "partial":
        msg = (f":large_yellow_circle: *{label(client)} {job}* finished partially{win}: {entry.get('notes', '')[:400]}\n"
               f"The next run picks up the rest.")
    elif st in ("ok", "partial") and fails:
        msg = f":large_green_circle: *{label(client)} {job}* recovered after {fails} failed run(s){win}."
    new_warn = [w for w in entry.get("warnings", []) if w not in prev.get("warnings", [])]
    if new_warn:
        w = ":warning: " + "; ".join(new_warn)
        msg = f"{msg}\n{w}" if msg else f":warning: *{label(client)} {job}*: " + "; ".join(new_warn)
    return msg


# ---------------------------------------------------------------------------
# recording
# ---------------------------------------------------------------------------

def record(client: str, job: str, status: str, *, window=None, rows=None, cost_usd=None,
           cost_credits=None, notes="", error="", error_class=None, coverage=None, outputs=None,
           warnings=None, started=None, extra_paths=None, push=False, triaged=None) -> dict:
    state = load_state(client)
    prev = dict(state["jobs"].get(job, {}))
    entry = {
        "job": job, "run_id": f"{job}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}",
        "started": started or now_iso(), "finished": now_iso(), "status": status,
        "host": "cloud" if IS_CLOUD else f"local:{socket.gethostname().split('.')[0]}",
    }
    if window:
        entry["window_start"], entry["window_end"] = window
    for k, v in [("rows_added", rows), ("cost_usd", None if cost_usd is None else round(cost_usd, 4)),
                 ("cost_credits", cost_credits), ("notes", notes), ("coverage", coverage),
                 ("outputs", outputs), ("warnings", warnings), ("triaged", triaged)]:
        if v not in (None, "", {}, []):
            entry[k] = v
    if status == "error":
        entry["error"] = (error or notes)[:1000]
        entry["error_class"] = error_class or classify(entry["error"])

    alert = decide_alert(client, job, prev, entry)
    if alert:
        entry["notified"] = notify(alert)
    append_history(client, entry)

    j = state["jobs"].setdefault(job, {})
    j["last_run"], j["last_status"], j["last_run_id"] = entry["finished"], status, entry["run_id"]
    j["warnings"] = warnings or []
    if status == "error":
        j["consecutive_failures"] = prev.get("consecutive_failures", 0) + 1
        j["last_error"], j["last_error_class"] = entry["error"], entry["error_class"]
        j.setdefault("first_failure", entry["finished"])
    else:
        j["consecutive_failures"] = 0
        j.pop("first_failure", None)
        if status == "ok" and window:
            j["last_window_end"] = window[1]
        if status == "ok":
            j["last_ok"] = entry["finished"]
        if coverage:
            j["coverage"] = coverage
        j["pending_triage"] = triaged is False
    save_state(client, state)

    msg = f"{client}: {job} run {status}" + (f" ({entry.get('error_class')})" if status == "error" else "")
    paths = [runs_dir(client)] + [Path(p) for p in (extra_paths or [])]
    print(f"[run-tracker] {msg} | git: {git_commit_push(paths, msg, push)}")
    return entry


class Run:
    """Context manager: records one run, classifies any exception, alerts, commits."""

    def __init__(self, client, job, window=None, push=None, pull=None, extra_paths=None):
        self.client, self.job, self.window = client, job, window
        self.push = IS_CLOUD if push is None else push
        self.extra_paths = list(extra_paths or [])
        self.cost_usd, self.rows, self.notes, self.coverage, self.outputs = 0.0, None, [], {}, []
        self.warnings, self._status, self._error, self._class = [], "ok", "", None
        self.triaged = None
        self.started = now_iso()
        load_env_files()
        git_pull(self.push if pull is None else pull)
        self.prev = load_state(client)["jobs"].get(job, {})

    def warn(self, msg):
        self.warnings.append(msg)

    def note(self, msg):
        self.notes.append(msg)

    def partial(self, reason):
        if self._status == "ok":
            self._status = "partial"
        self.notes.append(reason)

    def fail(self, error, error_class=None):
        self._status, self._error, self._class = "error", error, error_class

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None and not (exc_type is SystemExit and exc.code in (0, None)):
            if exc_type is KeyboardInterrupt:
                self.fail("stopped by user (Ctrl+C)", "unknown")
            elif self._status != "error":
                msg = f"exit code {exc.code}" if exc_type is SystemExit else f"{exc_type.__name__}: {exc}"
                self.fail(msg, None)
                if exc_type is not SystemExit:
                    print("".join(traceback.format_exception(exc_type, exc, tb))[-1500:])
        record(self.client, self.job, self._status, window=self.window, rows=self.rows,
               cost_usd=self.cost_usd, notes="; ".join(self.notes), error=self._error,
               error_class=self._class, coverage=self.coverage, outputs=self.outputs,
               warnings=self.warnings, started=self.started, extra_paths=self.extra_paths,
               push=self.push, triaged=self.triaged)
        return False


# ---------------------------------------------------------------------------
# checks
# ---------------------------------------------------------------------------

def is_due(client: str, job: str, every_days: float) -> tuple[bool, str]:
    j = load_state(client)["jobs"].get(job)
    if not j:
        return True, "no run recorded yet"
    if j.get("consecutive_failures"):
        return True, f"last run failed ({j.get('last_error_class')}), {j['consecutive_failures']} in a row"
    if j.get("last_status") == "partial":
        return True, "last run was partial"
    if j.get("pending_triage"):
        return True, "scan finished but triage/sheet step was not recorded"
    age = days_since(j.get("last_ok"))
    if age is None or age >= every_days - 0.25:
        return True, f"last ok {age:.1f} days ago" if age is not None else "never ok"
    return False, f"last ok {age:.1f} days ago, not due"


def apify_preflight(key: str | None, est_usd: float) -> tuple[bool, str, str | None]:
    """(ok, message, error_class). Free: two GETs."""
    if not key:
        return False, "Apify key env var not set", "config"
    def get(path):
        with urllib.request.urlopen(f"https://api.apify.com/v2/{path}?token={key}", timeout=30) as r:
            return json.load(r)["data"]
    try:
        get("users/me")
        lim = get("users/me/limits")
    except urllib.error.HTTPError as e:
        body = " ".join(e.read().decode().split())[:200]
        return False, f"Apify HTTP {e.code}: {body}", classify(f"{e.code} {body}")
    except Exception as e:
        return False, f"Apify unreachable: {e}", "transient"
    used = float(lim["current"].get("monthlyUsageUsd") or 0)
    cap = float(lim["limits"].get("maxMonthlyUsageUsd") or 0)
    if cap and cap - used < est_usd:
        return False, (f"Apify monthly limit: ${used:.2f} of ${cap:.2f} used, run needs about ${est_usd:.2f}"), "quota"
    return True, f"Apify ok: ${used:.2f} of ${cap:.2f} used" if cap else "Apify ok (no monthly cap)", None


def check_stale(client: str) -> list[str]:
    state = load_state(client)
    out = []
    for (c, job), cad in CADENCE.items():
        if c != client:
            continue
        j = state["jobs"].get(job, {})
        age = days_since(j.get("last_run"))
        if age is None or age > cad * 1.5 + 0.5:
            out.append(f"{job}: no run for {'ever' if age is None else f'{age:.1f} days'} (expected every {cad}d)")
    return out


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("status"); s.add_argument("--client", required=True)

    s = sub.add_parser("due"); s.add_argument("--client", required=True); s.add_argument("--job", required=True)
    s.add_argument("--every-days", type=float, required=True)

    s = sub.add_parser("record"); s.add_argument("--client", required=True); s.add_argument("--job", required=True)
    s.add_argument("--status", required=True, choices=["ok", "partial", "error", "skipped"])
    s.add_argument("--window", nargs=2, metavar=("START", "END")); s.add_argument("--rows", type=int)
    s.add_argument("--cost-usd", type=float); s.add_argument("--cost-credits", type=float)
    s.add_argument("--notes", default=""); s.add_argument("--error", default="")
    s.add_argument("--error-class", choices=list(FIX_HINT)); s.add_argument("--warn", action="append")
    s.add_argument("--push", action="store_true"); s.add_argument("--no-pull", action="store_true")

    s = sub.add_parser("annotate", help="add triage results (rows, notes) to the latest run of a job")
    s.add_argument("--client", required=True); s.add_argument("--job", required=True)
    s.add_argument("--rows", type=int); s.add_argument("--notes", default="")
    s.add_argument("--push", action="store_true")

    s = sub.add_parser("preflight-apify"); s.add_argument("--client", required=True); s.add_argument("--job", required=True)
    s.add_argument("--est-usd", type=float, default=1.0); s.add_argument("--key-env", default="APIFY_API_KEY")
    s.add_argument("--window", nargs=2); s.add_argument("--push", action="store_true")

    s = sub.add_parser("check-stale"); s.add_argument("--client", required=True); s.add_argument("--push", action="store_true")
    sub.add_parser("notify-test")
    a = ap.parse_args()
    load_env_files()

    if a.cmd == "status":
        st = load_state(a.client)
        render_status(a.client, st)
        print((runs_dir(a.client) / "STATUS.md").read_text())
    elif a.cmd == "due":
        git_pull(IS_CLOUD)
        due, why = is_due(a.client, a.job, a.every_days)
        print(f"{'DUE' if due else 'NOT DUE'}: {why}")
        sys.exit(0 if due else 1)
    elif a.cmd == "record":
        if not a.no_pull:
            git_pull(IS_CLOUD or a.push)
        record(a.client, a.job, a.status, window=a.window, rows=a.rows, cost_usd=a.cost_usd,
               cost_credits=a.cost_credits, notes=a.notes, error=a.error, error_class=a.error_class,
               warnings=a.warn, push=a.push or IS_CLOUD)
    elif a.cmd == "annotate":
        git_pull(IS_CLOUD or a.push)
        hist = read_history(a.client)
        idx = max((i for i, h in enumerate(hist) if h["job"] == a.job), default=None)
        if idx is None:
            sys.exit(f"no run of {a.job} recorded")
        h = hist[idx]
        if a.rows is not None:
            h["rows_added"] = a.rows
        if a.notes:
            h["notes"] = "; ".join(x for x in [h.get("notes"), a.notes] if x)
        h["triaged"] = True
        (runs_dir(a.client) / "history.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in hist))
        st = load_state(a.client)
        st["jobs"].get(a.job, {})["pending_triage"] = False
        save_state(a.client, st)
        print(f"[run-tracker] annotated {h['run_id']} | git: "
              f"{git_commit_push([runs_dir(a.client)], f'{a.client}: {a.job} triage recorded', a.push or IS_CLOUD)}")
    elif a.cmd == "preflight-apify":
        git_pull(IS_CLOUD or a.push)
        ok, msg, cls = apify_preflight(os.environ.get(a.key_env), a.est_usd)
        print(msg)
        if not ok:
            record(a.client, a.job, "error", window=a.window, error=f"preflight: {msg}", error_class=cls,
                   push=a.push or IS_CLOUD)
        sys.exit(0 if ok else 3)
    elif a.cmd == "check-stale":
        git_pull(IS_CLOUD or a.push)
        stale = check_stale(a.client)
        for s_ in stale:
            print("STALE:", s_)
        if stale:
            notify(f":hourglass: *{label(a.client)}* jobs have stopped running:\n" + "\n".join(f"- {s_}" for s_ in stale))
        sys.exit(1 if stale else 0)
    elif a.cmd == "notify-test":
        print(notify(":white_check_mark: run-tracker test message: routine failure alerts will post here."))


if __name__ == "__main__":
    main()

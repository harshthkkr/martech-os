"""
Hiring Signals Agent (agency lead gen)
--------------------------------------
Watches LinkedIn and X for companies posting that they are hiring GTM or
content marketing roles. A company hiring its first growth/content person
is a prospect for an agency's services. Queries and filters live in
config.yaml; the lists below are only defaults.

Pipeline:
  1. LinkedIn: Apify actor harvestapi~linkedin-post-search over hiring queries
  2. X:        Apify actor apidojo~tweet-scraper over advanced-search terms
  3. Filter:   hiring-intent phrase + GTM/content role phrase, drop job seekers
  4. Dedupe:   seen_posts.json (post URL)
  5. Notify:   Slack digest to your leads channel

Usage:
    python3 main.py                      # full daily run
    python3 main.py --dry-run            # print matches, skip Slack + seen-file
    python3 main.py --skip-x             # LinkedIn only
    python3 main.py --skip-linkedin      # X only
    python3 main.py --max-posts 3        # cheap test
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import yaml

# ---------------------------------------------------------------------------
# Load .env
# ---------------------------------------------------------------------------

_env_file = Path(__file__).parent / ".env"
if _env_file.exists():
    for _line in _env_file.read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

APIFY_API_TOKEN = os.environ.get("APIFY_API_TOKEN", "")
APIFY_BASE = "https://api.apify.com/v2"
LINKEDIN_ACTOR = "harvestapi~linkedin-post-search"
TWEET_ACTOR = "apidojo~tweet-scraper"

SEEN_FILE = Path(__file__).parent / "seen_posts.json"
SEEN_CAP = 5000  # keep the newest N urls

_CONFIG_FILE = Path(__file__).parent / "config.yaml"
CFG = (yaml.safe_load(_CONFIG_FILE.read_text()) or {}) if _CONFIG_FILE.exists() else {}

# ---------------------------------------------------------------------------
# Search queries
# ---------------------------------------------------------------------------

LINKEDIN_QUERIES = [
    "hiring GTM",
    "hiring go-to-market",
    "hiring head of growth",
    "hiring growth marketer",
    "hiring content marketer",
    "hiring head of content",
    "hiring content writer",
    "hiring demand generation",
    "hiring founding marketer",
    "looking for marketing agency",
]

X_QUERIES = [
    '"hiring" ("GTM" OR "go-to-market" OR "growth marketer" OR "head of growth" OR "founding marketer") lang:en -filter:replies',
    '"hiring" ("content marketer" OR "head of content" OR "content lead" OR "content strategist" OR "content writer") lang:en -filter:replies',
    '("looking to hire" OR "looking for") ("growth marketer" OR "content marketer" OR "demand gen" OR "marketing agency") lang:en -filter:replies',
]

# ---------------------------------------------------------------------------
# Hiring-intent filter
# ---------------------------------------------------------------------------

HIRE_PATTERNS = [
    "we're hiring", "we are hiring", "i'm hiring", "i am hiring",
    "hiring a ", "hiring an ", "hiring our ", "hiring for",
    "looking to hire", "looking for a ", "looking for an ",
    "we're looking for", "we are looking for",
    "join our team", "join my team", "join the team",
    "open role", "open position", "now hiring", "role is open",
    "seeking a ", "seeking an ", "on the hunt for", "searching for a ",
    "who should we hire", "recommendations for a ",
]

ROLE_PATTERNS = [
    "gtm", "go-to-market", "go to market",
    "growth marketer", "growth marketing", "head of growth", "growth lead",
    "demand gen", "demand generation",
    "content marketer", "content marketing", "head of content",
    "content lead", "content strategist", "content writer", "copywriter",
    "marketing lead", "head of marketing", "marketing manager",
    "vp of marketing", "vp marketing", "cmo",
    "founding marketer", "first marketing hire", "first marketer",
    "marketing agency", "content agency",
]

# posts BY job seekers, not companies hiring
EXCLUDE_PATTERNS = [
    "#opentowork", "open to work", "open to new opportunities",
    "seeking new opportunities", "looking for a new role",
    "looking for my next", "looking for a job", "looking for roles",
    "i'm looking for a role", "am looking for a position",
    "my resume", "my cv", "happy to share my",
]

# location-bound roles: on-site/hybrid requirements we can't serve remotely.
# Dropped unless the post also signals remote is OK (REMOTE_PATTERNS).
LOCATION_BOUND_PATTERNS = [
    "on-site", "onsite", "on site", "in-office", "in office",
    "in-person", "in person", "hybrid",
    "based in", "must be in", "must live in", "must reside",
    "located in", "local to", "local candidates", "candidates based",
    "relocat", "work from office", " wfo", "return to office",
    "days in the office", "days a week in the office",
    "come into the office", "our office in", "at our office",
    "out of our", "hq in",
]

REMOTE_PATTERNS = [
    "remote", "work from anywhere", "work from home", "wfh",
    "fully distributed", "distributed team", "location agnostic",
    "any timezone", "async",
]

# Your home region: a location-bound role here is still a lead (you can be on site).
HOME_REGION_PATTERNS: list[str] = []

# bonus: explicitly open to outside help (agency / fractional / freelance)
AGENCY_PATTERNS = [
    "marketing agency", "content agency", "gtm agency",
    "fractional", "freelance", "freelancer", "contractor", "on a contract",
    "part-time", "part time", "consultant",
]


# B2B-only filter: for agencies that sell to B2B companies. A lead is kept only when the
# post + author headline show B2B signals and fewer B2C signals than B2B ones.
# Posts with no B2B signal at all are dropped. Disable with --no-b2b-filter.
B2B_REGEX = re.compile(
    r"\b(b2b|saas|enterprise|smb|mid-market|devtools?|developer tools?|api|"
    r"platform|infrastructure|cybersecurity|security|fintech|healthtech|martech|"
    r"revops|abm|account-based|pipeline|arr|series [a-d]|seed|startup|"
    r"ai[- ]native|software|cloud|data|analytics|workflow|automation|"
    r"sales team|sdrs?|bdrs?|demand gen|demand generation|go-to-market|gtm)\b")
B2C_REGEX = re.compile(
    r"\b(b2c|d2c|dtc|direct[- ]to[- ]consumer|consumer brand|e-?commerce|ecom|"
    r"shopify|amazon seller|fashion|apparel|beauty|skincare|cosmetics|fitness|"
    r"restaurant|food|coffee|jewel+ery|influencers?|ugc|creators?|tiktok shop|"
    r"retail|real estate|hospitality|travel|wellness|clinic|salon|crypto|web3|"
    r"nft|memecoin|igaming|betting|casino)\b")
# job boards / aggregators reposting roles are not the hiring company
JOB_BOARD_REGEX = re.compile(r"jobs|\bjob\b|job board|careers?\b|remote job|who's hiring")


# config.yaml overrides (any key left out keeps the default above)
LINKEDIN_QUERIES = CFG.get("linkedin_queries", LINKEDIN_QUERIES)
X_QUERIES = CFG.get("x_queries", X_QUERIES)
HIRE_PATTERNS = CFG.get("hire_patterns", HIRE_PATTERNS)
ROLE_PATTERNS = CFG.get("role_patterns", ROLE_PATTERNS)
EXCLUDE_PATTERNS = CFG.get("exclude_patterns", EXCLUDE_PATTERNS)
LOCATION_BOUND_PATTERNS = CFG.get("location_bound_patterns", LOCATION_BOUND_PATTERNS)
REMOTE_PATTERNS = CFG.get("remote_patterns", REMOTE_PATTERNS)
HOME_REGION_PATTERNS = [p.lower() for p in CFG.get("home_region_patterns", HOME_REGION_PATTERNS)]
AGENCY_PATTERNS = CFG.get("agency_patterns", AGENCY_PATTERNS)
HOME_REGION_REGEX = re.compile(r"\b(" + "|".join(re.escape(p) for p in HOME_REGION_PATTERNS) + r")\b") \
    if HOME_REGION_PATTERNS else None


def is_b2b(lead: dict) -> bool:
    # name (+ X handle) only: LinkedIn headlines often say "we're hiring"
    who = lead["author"] + (f" {lead['author_info']}" if lead["source"] == "X" else "")
    if JOB_BOARD_REGEX.search(who.lower()):
        return False
    t = " ".join(f"{lead['text']} {lead['author_info']}".lower().split())
    b2b = set(B2B_REGEX.findall(t))
    b2c = set(B2C_REGEX.findall(t))
    return bool(b2b) and len(b2c) < len(b2b)


def classify(text: str) -> dict | None:
    """Return match info if the text is a company-side hiring post, else None."""
    t = " ".join(text.lower().split())
    if any(p in t for p in EXCLUDE_PATTERNS):
        return None
    hire = [p for p in HIRE_PATTERNS if p in t]
    role = [p for p in ROLE_PATTERNS if p in t]
    if not hire or not role:
        return None
    # drop location-bound roles unless remote is OK or the location is your home region
    home_local = bool(HOME_REGION_REGEX and HOME_REGION_REGEX.search(t))
    if any(p in t for p in LOCATION_BOUND_PATTERNS):
        remote_ok = any(p in t for p in REMOTE_PATTERNS)
        if not (remote_ok or home_local):
            return None
    agency = [p for p in AGENCY_PATTERNS if p in t]
    return {
        "hire_signal": hire[0].strip(),
        "role_signals": sorted(set(r.strip() for r in role))[:4],
        "agency_open": bool(agency),
        "home_local": home_local,
    }


# ---------------------------------------------------------------------------
# Apify helper (async run -> poll -> fetch; sync endpoint caps at 300s)
# ---------------------------------------------------------------------------

def run_actor(actor: str, input_data: dict, max_wait: int = 1500, poll_every: int = 10) -> list[dict]:
    start = requests.post(
        f"{APIFY_BASE}/acts/{actor}/runs",
        params={"token": APIFY_API_TOKEN},
        json=input_data,
        timeout=60,
    )
    start.raise_for_status()
    run = start.json()["data"]
    run_id, dataset_id = run["id"], run["defaultDatasetId"]

    waited, status = 0, run.get("status", "RUNNING")
    while status in ("READY", "RUNNING") and waited < max_wait:
        time.sleep(poll_every)
        waited += poll_every
        s = requests.get(f"{APIFY_BASE}/actor-runs/{run_id}",
                         params={"token": APIFY_API_TOKEN}, timeout=60)
        s.raise_for_status()
        status = s.json()["data"]["status"]

    if status != "SUCCEEDED":
        raise RuntimeError(f"{actor} run {run_id} ended {status} after {waited}s")

    items = requests.get(
        f"{APIFY_BASE}/datasets/{dataset_id}/items",
        params={"token": APIFY_API_TOKEN, "clean": "true", "format": "json"},
        timeout=120,
    )
    items.raise_for_status()
    data = items.json()
    return data if isinstance(data, list) else data.get("items", [])


# ---------------------------------------------------------------------------
# Source: LinkedIn posts
# ---------------------------------------------------------------------------

def _li_text(item: dict) -> str:
    for k in ("content", "text", "postText", "commentary", "description"):
        v = item.get(k)
        if isinstance(v, str) and v.strip():
            return v
    return ""


def _li_author(item: dict) -> tuple[str, str]:
    """Return (name, headline/position)."""
    a = item.get("author") or item.get("actor") or {}
    if isinstance(a, dict):
        name = a.get("name") or " ".join(
            x for x in (a.get("firstName"), a.get("lastName")) if x) or ""
        headline = a.get("position") or a.get("headline") or a.get("info") or ""
        return name.strip(), str(headline).strip()
    return "", ""


def fetch_linkedin(queries: list[str], max_posts: int, posted_limit: str) -> list[dict]:
    print(f"LinkedIn: {len(queries)} queries, max {max_posts} posts each, window {posted_limit}")
    items = run_actor(LINKEDIN_ACTOR, {
        "searchQueries": queries,
        "maxPosts": max_posts,
        "scrapeReactions": False,
        "postedLimit": posted_limit,
    })
    posts = [x for x in items if x.get("type", "post") == "post"]
    print(f"  {len(posts)} posts returned")

    leads = []
    for p in posts:
        text = _li_text(p)
        url = (p.get("linkedinUrl") or p.get("url") or p.get("postUrl") or "").split("?")[0]
        if not text or not url:
            continue
        match = classify(text)
        if not match:
            continue
        name, headline = _li_author(p)
        leads.append({
            "source": "LinkedIn",
            "url": url,
            "author": name or "Unknown",
            "author_info": headline,
            "text": text,
            "query": p.get("query", ""),
            **match,
        })
    return leads


# ---------------------------------------------------------------------------
# Source: X / Twitter
# ---------------------------------------------------------------------------

def fetch_x(queries: list[str], max_items: int, hours: int) -> list[dict]:
    print(f"X: {len(queries)} queries, max {max_items} tweets total, last {hours}h")
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%d")
    items = run_actor(TWEET_ACTOR, {
        "searchTerms": [f"{q} since:{since}" for q in queries],
        "sort": "Latest",
        "maxItems": max_items,
    })
    print(f"  {len(items)} tweets returned")

    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours + 2)
    leads = []
    for t in items:
        text = t.get("fullText") or t.get("text") or ""
        url = t.get("url") or t.get("twitterUrl") or ""
        if not text or not url:
            continue
        created = t.get("createdAt") or ""
        try:  # "Tue Oct 05 09:00:00 +0000 2026"
            dt = datetime.strptime(created, "%a %b %d %H:%M:%S %z %Y")
            if dt < cutoff:
                continue
        except (ValueError, TypeError):
            pass  # keep when unparseable; since: already bounds the search
        match = classify(text)
        if not match:
            continue
        author = t.get("author") or {}
        name = author.get("name") or author.get("userName") or "Unknown"
        handle = author.get("userName", "")
        followers = author.get("followers") or author.get("followersCount") or 0
        leads.append({
            "source": "X",
            "url": url,
            "author": name,
            "author_info": f"@{handle}" + (f" · {followers:,} followers" if followers else ""),
            "text": text,
            "query": "",
            **match,
        })
    return leads


# ---------------------------------------------------------------------------
# Dedupe
# ---------------------------------------------------------------------------

def load_seen() -> list[str]:
    if SEEN_FILE.exists():
        try:
            return json.loads(SEEN_FILE.read_text())
        except json.JSONDecodeError:
            return []
    return []


def save_seen(seen: list[str]) -> None:
    SEEN_FILE.write_text(json.dumps(seen[-SEEN_CAP:], indent=0))


# ---------------------------------------------------------------------------
# Slack
# ---------------------------------------------------------------------------

SLACK_API = "https://slack.com/api/chat.postMessage"


def _snippet(text: str, limit: int = 280) -> str:
    t = " ".join(text.split())
    t = re.sub(r"[<>&]", lambda m: {"<": "&lt;", ">": "&gt;", "&": "&amp;"}[m.group()], t)
    return t[:limit] + ("…" if len(t) > limit else "")


def post_digest(leads: list[dict]) -> None:
    token = os.environ.get("SLACK_BOT_TOKEN")
    channel = os.environ.get("HIRING_SIGNALS_CHANNEL_ID")
    if not token or not channel:
        print("slack: SLACK_BOT_TOKEN / HIRING_SIGNALS_CHANNEL_ID not set, printing leads instead")
        for l in leads:
            print(f"- [{l['source']}] {l.get('author', '')}: {l.get('url', '')}")
        return
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    li = sum(1 for l in leads if l["source"] == "LinkedIn")
    x = len(leads) - li
    blocks = [
        {"type": "header",
         "text": {"type": "plain_text",
                  "text": f"Hiring Signals: GTM & Content ({len(leads)} new)"}},
        {"type": "context",
         "elements": [{"type": "mrkdwn",
                       "text": f"LinkedIn: {li} · X: {x} · {datetime.now().strftime('%d %b %Y')}"}]},
    ]
    for lead in leads[:15]:
        flag = " :star: *open to agency/fractional*" if lead["agency_open"] else ""
        if lead.get("home_local"):
            flag += " :round_pushpin: *your region*"
        info = f" · {lead['author_info']}" if lead["author_info"] else ""
        blocks += [
            {"type": "divider"},
            {"type": "section", "text": {"type": "mrkdwn", "text":
                f"*<{lead['url']}|{lead['author']}>*{info}  `{lead['source']}`{flag}\n"
                f"_{', '.join(lead['role_signals'])}_\n{_snippet(lead['text'])}"}},
        ]
    if len(leads) > 15:
        blocks.append({"type": "context", "elements": [
            {"type": "mrkdwn", "text": f"+{len(leads) - 15} more matches not shown"}]})

    resp = requests.post(SLACK_API, headers=headers,
                         data=json.dumps({"channel": channel, "blocks": blocks}),
                         timeout=15)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Slack API error: {data.get('error')}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="hiring-signals agent")
    parser.add_argument("--dry-run", action="store_true",
                        help="print matches; do not post to Slack or update seen file")
    parser.add_argument("--skip-linkedin", action="store_true")
    parser.add_argument("--skip-x", action="store_true")
    parser.add_argument("--max-posts", type=int, default=10,
                        help="LinkedIn posts per query (default 10)")
    parser.add_argument("--max-tweets", type=int, default=100,
                        help="X tweets total (default 100)")
    parser.add_argument("--posted-limit", default="24h",
                        choices=["24h", "week", "month"],
                        help="LinkedIn recency window (default 24h)")
    parser.add_argument("--hours", type=int, default=26,
                        help="X recency window in hours (default 26)")
    parser.add_argument("--no-b2b-filter", action="store_true",
                        help="keep B2C / unclear leads too (default: B2B only)")
    args = parser.parse_args()

    if not APIFY_API_TOKEN:
        print("ERROR: APIFY_API_TOKEN not set in .env")
        sys.exit(1)

    leads: list[dict] = []
    errors: list[str] = []

    if not args.skip_linkedin:
        try:
            leads += fetch_linkedin(LINKEDIN_QUERIES, args.max_posts, args.posted_limit)
        except Exception as e:
            errors.append(f"LinkedIn: {e}")
            print(f"  ERROR LinkedIn: {e}")

    if not args.skip_x:
        try:
            leads += fetch_x(X_QUERIES, args.max_tweets, args.hours)
        except Exception as e:
            errors.append(f"X: {e}")
            print(f"  ERROR X: {e}")

    if not args.no_b2b_filter:
        before = len(leads)
        leads = [l for l in leads if is_b2b(l)]
        print(f"B2B filter: kept {len(leads)} of {before} matches")

    # dedupe within run (one post per author per source) + against history
    seen = load_seen()
    seen_set = set(seen)
    authors_seen = set()
    fresh = []
    for lead in leads:
        author_key = (lead["source"], lead["author"].lower())
        if lead["url"] in seen_set or author_key in authors_seen:
            continue
        seen_set.add(lead["url"])
        seen.append(lead["url"])
        authors_seen.add(author_key)
        fresh.append(lead)

    # agency-open leads first, then home-region ones
    fresh.sort(key=lambda l: (not l["agency_open"], not l.get("home_local"), l["source"]))

    print(f"\n{len(leads)} matches, {len(fresh)} new after dedupe")
    for lead in fresh:
        star = " [AGENCY-OPEN]" if lead["agency_open"] else ""
        star += " [HOME REGION]" if lead.get("home_local") else ""
        print(f"  [{lead['source']}]{star} {lead['author']}: {', '.join(lead['role_signals'])}")
        print(f"      {lead['url']}")

    if args.dry_run:
        print("\nDry run: Slack + seen file skipped")
        return

    if fresh:
        post_digest(fresh)
        print("Posted digest to Slack")
    else:
        print("No new hiring signals today; nothing posted")

    save_seen(seen)

    if errors and not fresh:
        sys.exit(1)  # make cron log loudly when both sources fail


if __name__ == "__main__":
    main()

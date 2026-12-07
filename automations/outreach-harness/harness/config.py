"""Load clients.yaml and per-client .env files (scoped: client keys never mix)."""

import os
from pathlib import Path

import yaml
from dotenv import dotenv_values

HARNESS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = HARNESS_DIR.parents[1]
CLIENTS_YAML = HARNESS_DIR / "clients.yaml"


def _deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_registry() -> dict:
    with open(CLIENTS_YAML) as f:
        raw = yaml.safe_load(f)
    defaults = raw.get("defaults", {})
    clients = {}
    for slug, cfg in raw.get("clients", {}).items():
        merged = _deep_merge(defaults, cfg or {})
        merged["slug"] = slug
        merged["account_dir"] = REPO_ROOT / "accounts" / slug
        clients[slug] = merged
    return clients


def enabled_clients() -> dict:
    return {s: c for s, c in load_registry().items() if c.get("enabled")}


def client_env(cfg: dict) -> dict:
    """Secrets for one client, loaded from its own .env only."""
    env_file = REPO_ROOT / cfg.get("env_file", f"accounts/{cfg['slug']}/.env")
    values = dotenv_values(env_file) if env_file.exists() else {}
    return {k: (v or "").strip() for k, v in values.items()}


def harness_env() -> dict:
    """Harness-level secrets (Slack), from outreach-harness/.env plus process env."""
    values = dict(dotenv_values(HARNESS_DIR / ".env")) if (HARNESS_DIR / ".env").exists() else {}
    for key in ("SLACK_BOT_TOKEN", "SLACK_OUTREACH_CHANNEL_ID"):
        if os.environ.get(key):
            values[key] = os.environ[key]
    return {k: (v or "").strip() for k, v in values.items()}


def reports_dir(cfg: dict) -> Path:
    d = cfg["account_dir"] / "reports" / "daily"
    d.mkdir(parents=True, exist_ok=True)
    return d

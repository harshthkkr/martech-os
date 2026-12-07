"""Read-only Instantly V2 API adapter.

Strictly read-only by construction: only GET endpoints are defined here. No
send, activate, pause, lead upload, or account change calls exist in this module.
"""

import time

import httpx

BASE = "https://api.instantly.ai/api/v2"


class InstantlyError(RuntimeError):
    pass


class Instantly:
    def __init__(self, api_key: str):
        self.headers = {"Authorization": f"Bearer {api_key}"}

    def _get(self, path: str, params: dict | None = None):
        for attempt in range(4):
            resp = httpx.get(f"{BASE}/{path}", params=params or {}, headers=self.headers, timeout=30)
            if resp.status_code == 429:
                time.sleep(2 ** attempt * 5)
                continue
            if resp.status_code != 200:
                raise InstantlyError(f"{path}: HTTP {resp.status_code} {resp.text[:200]}")
            return resp.json()
        raise InstantlyError(f"{path}: rate-limited after retries")

    def campaigns(self) -> list:
        """All campaigns, including their sequences (subject/body per step)."""
        items, cursor = [], None
        while True:
            params = {"limit": 100}
            if cursor:
                params["starting_after"] = cursor
            page = self._get("campaigns", params)
            items.extend(page.get("items", []))
            cursor = (page.get("pagination") or {}).get("next_starting_after")
            if not cursor:
                return items

    def campaign_analytics(self) -> dict:
        """Lifetime analytics for every campaign, keyed by campaign id."""
        data = self._get("campaigns/analytics")
        rows = data if isinstance(data, list) else data.get("items", [])
        return {row["campaign_id"]: row for row in rows if row.get("campaign_id")}

    def daily_analytics(self, start: str, end: str) -> list:
        """Workspace-wide daily sends/replies. Best-effort: [] if unavailable."""
        try:
            data = self._get("campaigns/analytics/daily", {"start_date": start, "end_date": end})
        except InstantlyError:
            return []
        return data if isinstance(data, list) else data.get("items", [])

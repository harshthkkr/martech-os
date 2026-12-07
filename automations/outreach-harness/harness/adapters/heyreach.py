"""Read-only HeyReach public API adapter.

Strictly read-only by construction: only GetAll/stats/inbox read endpoints are
defined here. No send, start, pause, or upload calls exist in this module.
"""

import time

import httpx

BASE = "https://api.heyreach.io/api/public"


class HeyReachError(RuntimeError):
    pass


class HeyReach:
    def __init__(self, api_key: str):
        self.headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}

    def _post(self, path: str, body: dict) -> dict:
        for attempt in range(4):
            resp = httpx.post(f"{BASE}/{path}", json=body, headers=self.headers, timeout=30)
            if resp.status_code == 429:
                time.sleep(2 ** attempt * 5)
                continue
            if resp.status_code != 200:
                raise HeyReachError(f"{path}: HTTP {resp.status_code} {resp.text[:200]}")
            return resp.json()
        raise HeyReachError(f"{path}: rate-limited after retries")

    def _paginate(self, path: str, body: dict, limit: int = 100) -> list:
        items, offset = [], 0
        while True:
            page = self._post(path, {**body, "offset": offset, "limit": limit})
            batch = page.get("items", [])
            items.extend(batch)
            if len(items) >= page.get("totalCount", 0) or not batch:
                return items
            offset += limit

    def campaigns(self) -> list:
        return self._paginate("campaign/GetAll", {})

    def linkedin_accounts(self) -> list:
        return self._paginate("li_account/GetAll", {})

    def overall_stats(self, start_iso: str, end_iso: str, campaign_ids: list | None = None) -> dict:
        return self._post("stats/GetOverallStats", {
            "accountIds": [],
            "campaignIds": campaign_ids or [],
            "startDate": start_iso,
            "endDate": end_iso,
        })

    def campaign_sequence(self, campaign_id: int) -> dict | None:
        """Sequence tree with message copy. Best-effort read (GET endpoint)."""
        try:
            resp = httpx.get(f"{BASE}/campaign/GetCampaignSequence",
                             params={"campaignId": campaign_id},
                             headers={"X-API-KEY": self.headers["X-API-KEY"]}, timeout=30)
            return resp.json() if resp.status_code == 200 else None
        except (httpx.HTTPError, ValueError):
            return None

    def list_leads(self, list_id: int) -> list:
        return self._paginate("list/GetLeadsFromList", {"listId": list_id})

    def conversations(self, limit: int = 100) -> list:
        """Recent inbox conversations (for reply/SLA checks). Best-effort:
        returns [] if the endpoint shape is unavailable on this plan."""
        try:
            page = self._post("inbox/GetConversationsV2", {
                "filters": {}, "offset": 0, "limit": limit,
            })
            return page.get("items", [])
        except HeyReachError:
            return []

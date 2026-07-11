"""Congress listening via the congress.gov API.

Queries bills mentioning asthma/biologics terms plus recent and upcoming
committee meetings for the health-relevant committees (Senate HELP, House
Energy & Commerce, Senate Finance). Requires CONGRESS_API_KEY.
"""

from __future__ import annotations

from datetime import datetime, timezone

import requests

from ..http import cached_get
from ..models import IntelItem
from .base import BaseSource

API_BASE = "https://api.congress.gov/v3"
CURRENT_CONGRESS = 119

BILL_SEARCH_TERMS = ["asthma", "biologic", "biosimilar", "step therapy", "prior authorization"]

# systemCode prefixes: sshr = Senate HELP, hsif = House Energy & Commerce, ssfi = Senate Finance
TRACKED_COMMITTEES = {
    "sshr": "Senate HELP",
    "hsif": "House Energy & Commerce",
    "ssfi": "Senate Finance",
}


def _parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


class CongressSource(BaseSource):
    name = "congress.gov"
    category = "congress"

    def available(self) -> bool:
        return bool(self.settings.congress_api_key)

    def _get(self, path: str, **params):
        params["api_key"] = self.settings.congress_api_key
        params.setdefault("format", "json")
        return cached_get(
            f"{API_BASE}{path}",
            params=params,
            ttl_minutes=self.settings.cache_ttl_minutes,
        )

    def _fetch(self, since: datetime, limit: int) -> list[IntelItem]:
        items = self._fetch_bills(since, limit)
        items += self._fetch_committee_meetings(since, limit)
        return items[:limit]

    def _fetch_bills(self, since: datetime, limit: int) -> list[IntelItem]:
        items: list[IntelItem] = []
        for term in BILL_SEARCH_TERMS:
            try:
                data = self._get(
                    "/bill",
                    query=term,
                    sort="updateDate+desc",
                    limit=min(20, limit),
                )
            except requests.RequestException as exc:
                self.errors.append(f"congress bills '{term}': {exc}")
                continue
            for bill in data.get("bills", []):
                latest = bill.get("latestAction", {}) or {}
                action_date = latest.get("actionDate", "")
                updated = _parse_date(bill.get("updateDate")) or _parse_date(
                    action_date
                )
                bill_no = f"{bill.get('type', '')}{bill.get('number', '')}"
                chamber = (
                    "House" if bill.get("originChamber") == "House" else "Senate"
                )
                congress = bill.get("congress", CURRENT_CONGRESS)
                url = (
                    f"https://www.congress.gov/bill/{congress}th-congress/"
                    f"{'house-bill' if chamber == 'House' else 'senate-bill'}/"
                    f"{bill.get('number', '')}"
                )
                items.append(
                    IntelItem(
                        source="congress.gov",
                        category="congress",
                        title=f"{bill_no}: {bill.get('title', '')}",
                        content=(
                            f"Latest action ({action_date}): "
                            f"{latest.get('text', 'n/a')}"
                        ),
                        url=url,
                        author=chamber,
                        timestamp=updated,
                        extra={
                            "bill_number": bill_no,
                            "chamber": chamber,
                            "congress": congress,
                            "last_action": latest.get("text", ""),
                            "last_action_date": action_date,
                            "search_term": term,
                        },
                    )
                )
        return items

    def _fetch_committee_meetings(
        self, since: datetime, limit: int
    ) -> list[IntelItem]:
        items: list[IntelItem] = []
        try:
            data = self._get(
                f"/committee-meeting/{CURRENT_CONGRESS}", limit=min(50, limit * 2)
            )
        except requests.RequestException as exc:
            self.errors.append(f"congress committee meetings: {exc}")
            return items

        # Detail fetch is one request per meeting; cap it to keep the briefing fast.
        for meeting in data.get("committeeMeetings", [])[:15]:
            chamber = meeting.get("chamber", "")
            event_id = meeting.get("eventId", "")
            if not event_id:
                continue
            try:
                detail = self._get(
                    f"/committee-meeting/{CURRENT_CONGRESS}/"
                    f"{chamber.lower()}/{event_id}"
                ).get("committeeMeeting", {})
            except requests.RequestException:
                continue

            committees = detail.get("committees", []) or []
            tracked = [
                c.get("name", "")
                for c in committees
                if any(
                    str(c.get("systemCode", "")).startswith(code)
                    for code in TRACKED_COMMITTEES
                )
            ]
            if not tracked:
                continue

            title = detail.get("title", "") or f"Committee meeting {event_id}"
            when = _parse_date(detail.get("date")) or _parse_date(
                meeting.get("updateDate")
            )
            items.append(
                IntelItem(
                    source="congress.gov",
                    category="congress",
                    title=f"Hearing: {title}",
                    content=(
                        f"{', '.join(tracked)} — {detail.get('meetingStatus', '')} "
                        f"{detail.get('type', '')}".strip()
                    ),
                    url=(
                        f"https://www.congress.gov/committee-meeting/"
                        f"{CURRENT_CONGRESS}th-congress/{chamber.lower()}-event/{event_id}"
                    ),
                    author=", ".join(tracked) or chamber,
                    timestamp=when,
                    extra={
                        "event_id": event_id,
                        "chamber": chamber,
                        "committees": tracked,
                        "status": detail.get("meetingStatus", ""),
                    },
                )
            )
        return items

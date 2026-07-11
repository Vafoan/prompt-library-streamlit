"""Reddit listening via public JSON endpoints (no API key required).

Searches r/Asthma and r/medicine for the configured keyword groups. If
script-app credentials are present in .env they are used to obtain an OAuth
token for higher rate limits; otherwise the public .json endpoints are used.
"""

from __future__ import annotations

from datetime import datetime, timezone

import requests

from ..http import cached_get
from ..models import IntelItem
from .base import BaseSource

SUBREDDITS = ["Asthma", "medicine"]
# Search a focused subset of terms — Reddit search chokes on 40+ term queries.
SEARCH_TERMS = [
    "dupilumab OR Dupixent",
    "mepolizumab OR Nucala",
    "benralizumab OR Fasenra",
    "tezepelumab OR Tezspire",
    "omalizumab OR Xolair",
    '"severe asthma" biologic',
]


class RedditSource(BaseSource):
    name = "reddit"
    category = "social"

    def available(self) -> bool:
        return True  # public JSON endpoints need no credentials

    def _auth_headers(self) -> dict:
        s = self.settings
        headers = {"User-Agent": s.reddit_user_agent}
        if s.reddit_client_id and s.reddit_client_secret:
            try:
                resp = requests.post(
                    "https://www.reddit.com/api/v1/access_token",
                    auth=(s.reddit_client_id, s.reddit_client_secret),
                    data={"grant_type": "client_credentials"},
                    headers=headers,
                    timeout=15,
                )
                resp.raise_for_status()
                headers["Authorization"] = f"Bearer {resp.json()['access_token']}"
            except requests.RequestException:
                pass  # fall back to unauthenticated public endpoints
        return headers

    def _fetch(self, since: datetime, limit: int) -> list[IntelItem]:
        headers = self._auth_headers()
        base = (
            "https://oauth.reddit.com"
            if "Authorization" in headers
            else "https://www.reddit.com"
        )
        items: list[IntelItem] = []
        per_query = max(5, limit // (len(SUBREDDITS) * len(SEARCH_TERMS)) + 1)

        for sub in SUBREDDITS:
            for query in SEARCH_TERMS:
                try:
                    data = cached_get(
                        f"{base}/r/{sub}/search.json",
                        params={
                            "q": query,
                            "restrict_sr": "1",
                            "sort": "new",
                            "t": "week",
                            "limit": per_query,
                        },
                        headers=headers,
                        ttl_minutes=self.settings.cache_ttl_minutes,
                    )
                except requests.RequestException as exc:
                    self.errors.append(f"reddit r/{sub} '{query}': {exc}")
                    continue

                for child in data.get("data", {}).get("children", []):
                    post = child.get("data", {})
                    created = datetime.fromtimestamp(
                        post.get("created_utc", 0), tz=timezone.utc
                    )
                    if created < since:
                        continue
                    engagement = int(post.get("score", 0)) + int(
                        post.get("num_comments", 0)
                    )
                    if engagement < self.settings.min_engagement:
                        continue
                    items.append(
                        IntelItem(
                            source="reddit",
                            category="social",
                            title=post.get("title", ""),
                            content=post.get("selftext", "") or post.get("title", ""),
                            url="https://www.reddit.com"
                            + post.get("permalink", ""),
                            author=f"u/{post.get('author', '[deleted]')}",
                            timestamp=created,
                            engagement=engagement,
                            extra={"subreddit": f"r/{sub}"},
                        )
                    )
        return items[:limit]

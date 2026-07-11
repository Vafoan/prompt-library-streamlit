"""Twitter/X listening via API v2 recent search (requires bearer token).

Skipped gracefully when TWITTER_BEARER_TOKEN is not configured — Reddit and
RSS sources still provide social/regulatory coverage.
"""

from __future__ import annotations

from datetime import datetime

from ..http import cached_get
from ..models import IntelItem
from .base import BaseSource

SEARCH_QUERY = (
    "(dupilumab OR Dupixent OR mepolizumab OR Nucala OR benralizumab OR Fasenra "
    "OR tezepelumab OR Tezspire OR omalizumab OR Xolair "
    'OR "severe asthma" OR "eosinophilic asthma") -is:retweet lang:en'
)


class TwitterSource(BaseSource):
    name = "twitter"
    category = "social"

    def available(self) -> bool:
        return bool(self.settings.twitter_bearer_token)

    def _fetch(self, since: datetime, limit: int) -> list[IntelItem]:
        data = cached_get(
            "https://api.twitter.com/2/tweets/search/recent",
            params={
                "query": SEARCH_QUERY,
                "max_results": min(100, max(10, limit)),
                "start_time": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "tweet.fields": "created_at,public_metrics,author_id",
                "expansions": "author_id",
                "user.fields": "username",
            },
            headers={
                "Authorization": f"Bearer {self.settings.twitter_bearer_token}"
            },
            ttl_minutes=self.settings.cache_ttl_minutes,
        )

        users = {
            u["id"]: u.get("username", "")
            for u in data.get("includes", {}).get("users", [])
        }
        items: list[IntelItem] = []
        for tweet in data.get("data", []):
            metrics = tweet.get("public_metrics", {})
            engagement = (
                metrics.get("like_count", 0)
                + metrics.get("retweet_count", 0)
                + metrics.get("reply_count", 0)
                + metrics.get("quote_count", 0)
            )
            if engagement < self.settings.min_engagement:
                continue
            username = users.get(tweet.get("author_id", ""), "")
            created = tweet.get("created_at")
            items.append(
                IntelItem(
                    source="twitter",
                    category="social",
                    title=tweet.get("text", "")[:120],
                    content=tweet.get("text", ""),
                    url=f"https://x.com/{username or 'i'}/status/{tweet['id']}",
                    author=f"@{username}" if username else "",
                    timestamp=datetime.fromisoformat(created.replace("Z", "+00:00"))
                    if created
                    else None,
                    engagement=engagement,
                )
            )
        return items[:limit]

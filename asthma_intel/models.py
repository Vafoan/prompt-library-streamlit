"""Core data model shared by every source module."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# Legacy aliases for systems whose tz database lacks the US/* backward links
_TZ_ALIASES = {
    "US/Eastern": "America/New_York",
    "US/Central": "America/Chicago",
    "US/Mountain": "America/Denver",
    "US/Pacific": "America/Los_Angeles",
}


def resolve_tz(tz_name: str):
    """ZoneInfo with alias + UTC fallback so briefings never crash on tzdata."""
    for candidate in (tz_name, _TZ_ALIASES.get(tz_name, "")):
        if not candidate:
            continue
        try:
            return ZoneInfo(candidate)
        except (ZoneInfoNotFoundError, KeyError, ValueError):
            continue
    return timezone.utc

# Category → emoji color code used across the dashboard/CLI
CATEGORY_BADGES = {
    "social": "🔵",
    "congress": "🟡",
    "regulatory": "🔴",
    "clinical": "🟢",
}


@dataclass
class IntelItem:
    """One normalized intelligence signal from any source."""

    source: str                 # e.g. "reddit", "twitter", "congress.gov", "fda_rss", "pubmed"
    category: str               # "social" | "congress" | "regulatory" | "clinical"
    title: str
    content: str
    url: str
    author: str = ""
    timestamp: datetime | None = None   # tz-aware UTC
    engagement: int = 0                 # likes/upvotes + comments/retweets
    keywords_matched: list[str] = field(default_factory=list)
    sentiment: str = "neutral"          # "positive" | "neutral" | "negative"
    signal_score: float = 0.0           # 0-100
    extra: dict = field(default_factory=dict)  # source-specific fields (bill no., sponsor…)

    @property
    def id(self) -> str:
        """Stable dedupe key: URL if present, else source+title hash."""
        basis = self.url.strip().lower() or f"{self.source}|{self.title.strip().lower()}"
        return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:16]

    @property
    def badge(self) -> str:
        return CATEGORY_BADGES.get(self.category, "⚪")

    def local_time(self, tz_name: str = "US/Eastern") -> str:
        if not self.timestamp:
            return "—"
        return self.timestamp.astimezone(resolve_tz(tz_name)).strftime("%Y-%m-%d %H:%M %Z")

    def snippet(self, length: int = 220) -> str:
        text = " ".join(self.content.split())
        return text if len(text) <= length else text[: length - 1] + "…"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["id"] = self.id
        d["timestamp"] = self.timestamp.isoformat() if self.timestamp else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "IntelItem":
        d = dict(d)
        d.pop("id", None)
        ts = d.get("timestamp")
        if isinstance(ts, str):
            d["timestamp"] = datetime.fromisoformat(ts)
            if d["timestamp"].tzinfo is None:
                d["timestamp"] = d["timestamp"].replace(tzinfo=timezone.utc)
        return cls(**d)

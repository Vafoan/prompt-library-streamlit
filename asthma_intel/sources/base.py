"""Abstract base class every data-source module implements."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone

from ..config import Settings
from ..models import IntelItem
from ..scoring import enrich
from ..config import all_keywords


class BaseSource(ABC):
    """A single intelligence source (Reddit, congress.gov, FDA RSS, …).

    Subclasses implement `available()` and `_fetch()`; `fetch()` wraps them
    with keyword enrichment and error containment so one failing source
    never breaks the whole briefing.
    """

    name: str = "base"
    category: str = "social"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.keywords = all_keywords(settings.keywords)
        self.errors: list[str] = []

    @abstractmethod
    def available(self) -> bool:
        """True if this source has the credentials/config it needs."""

    @abstractmethod
    def _fetch(self, since: datetime, limit: int) -> list[IntelItem]:
        """Fetch raw items newer than `since`."""

    def fetch(self, hours: int = 24, limit: int = 50) -> list[IntelItem]:
        if not self.available():
            self.errors.append(f"{self.name}: skipped (not configured)")
            return []
        since = datetime.now(timezone.utc) - timedelta(hours=hours)
        try:
            items = self._fetch(since, limit)
        except Exception as exc:  # noqa: BLE001 — contain per-source failures
            self.errors.append(f"{self.name}: {exc}")
            return []
        for item in items:
            enrich(item, self.keywords)
        return items

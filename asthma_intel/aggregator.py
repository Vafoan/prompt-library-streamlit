"""Aggregation: fan out to all sources, dedupe, filter, rank, digest."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from .config import BOOKMARKS_PATH, Settings
from .models import IntelItem
from .sources import ALL_SOURCES


def collect(
    settings: Settings,
    hours: int = 24,
    limit_per_source: int = 50,
    sources: list[str] | None = None,
) -> tuple[list[IntelItem], list[str]]:
    """Fetch from all (or selected) sources in parallel.

    Returns (deduped items sorted by signal score, per-source error notes).
    """
    instances = [cls(settings) for cls in ALL_SOURCES]
    if sources:
        wanted = {s.lower() for s in sources}
        instances = [s for s in instances if s.name.lower() in wanted
                     or s.category.lower() in wanted]

    items: list[IntelItem] = []
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=len(instances) or 1) as pool:
        futures = {
            pool.submit(src.fetch, hours, limit_per_source): src
            for src in instances
        }
        for future in as_completed(futures):
            src = futures[future]
            try:
                items.extend(future.result())
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{src.name}: {exc}")
            errors.extend(src.errors)

    return dedupe(items), errors


def dedupe(items: list[IntelItem]) -> list[IntelItem]:
    """Session-level dedupe by stable item id, keeping the higher-scored copy."""
    best: dict[str, IntelItem] = {}
    for item in items:
        existing = best.get(item.id)
        if existing is None or item.signal_score > existing.signal_score:
            best[item.id] = item
    return sorted(best.values(), key=lambda i: i.signal_score, reverse=True)


def filter_items(
    items: list[IntelItem],
    category: str | None = None,
    chamber: str | None = None,
    min_score: float = 0.0,
    min_engagement: int = 0,
    since: datetime | None = None,
    until: datetime | None = None,
    keyword: str | None = None,
) -> list[IntelItem]:
    out = []
    for item in items:
        if category and item.category != category:
            continue
        if chamber and item.extra.get("chamber", "").lower() != chamber.lower():
            continue
        if item.signal_score < min_score:
            continue
        if item.engagement < min_engagement:
            continue
        if since and item.timestamp and item.timestamp < since:
            continue
        if until and item.timestamp and item.timestamp > until:
            continue
        if keyword:
            haystack = f"{item.title} {item.content}".lower()
            if keyword.lower() not in haystack:
                continue
        out.append(item)
    return out


def daily_digest(items: list[IntelItem], top_n: int = 10) -> list[IntelItem]:
    """Top-N items across all sources by signal score."""
    return sorted(items, key=lambda i: i.signal_score, reverse=True)[:top_n]


# ── Bookmarks (persisted to data/bookmarks.json) ─────────────────────────────

def load_bookmarks() -> list[IntelItem]:
    if not BOOKMARKS_PATH.exists():
        return []
    try:
        raw = json.loads(BOOKMARKS_PATH.read_text())
        return [IntelItem.from_dict(d) for d in raw]
    except (json.JSONDecodeError, TypeError, KeyError):
        return []


def save_bookmark(item: IntelItem) -> None:
    bookmarks = load_bookmarks()
    if any(b.id == item.id for b in bookmarks):
        return
    bookmarks.append(item)
    BOOKMARKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    BOOKMARKS_PATH.write_text(
        json.dumps([b.to_dict() for b in bookmarks], indent=2)
    )


def remove_bookmark(item_id: str) -> None:
    bookmarks = [b for b in load_bookmarks() if b.id != item_id]
    BOOKMARKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    BOOKMARKS_PATH.write_text(
        json.dumps([b.to_dict() for b in bookmarks], indent=2)
    )

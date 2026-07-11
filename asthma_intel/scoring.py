"""Sentiment heuristics and signal-strength scoring."""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone

from .models import IntelItem

POSITIVE_TERMS = {
    "approval", "approved", "breakthrough", "improvement", "improved", "effective",
    "efficacy", "positive", "success", "successful", "benefit", "remission",
    "expanded access", "expanded indication", "life-changing", "relief", "hope",
    "well tolerated", "met primary endpoint", "superior",
}
NEGATIVE_TERMS = {
    "recall", "warning", "black box", "boxed warning", "adverse", "death",
    "hospitalization", "denied", "denial", "rejected", "failure", "failed",
    "lawsuit", "shortage", "discontinued", "withdrawal", "side effect",
    "side effects", "safety signal", "missed endpoint", "restriction",
    "complaint", "worse", "flare",
}


def classify_sentiment(text: str) -> str:
    """Keyword-heuristic sentiment: positive / neutral / negative."""
    lowered = text.lower()
    pos = sum(1 for t in POSITIVE_TERMS if t in lowered)
    neg = sum(1 for t in NEGATIVE_TERMS if t in lowered)
    if pos > neg:
        return "positive"
    if neg > pos:
        return "negative"
    return "neutral"


def match_keywords(text: str, keywords: list[str]) -> list[str]:
    """Return keywords found in text (word-boundary, case-insensitive)."""
    matched = []
    for kw in keywords:
        pattern = r"(?<!\w)" + re.escape(kw) + r"(?!\w)"
        if re.search(pattern, text, flags=re.IGNORECASE):
            matched.append(kw)
    return matched


def signal_score(item: IntelItem, now: datetime | None = None) -> float:
    """0-100 composite of engagement, recency, and keyword density.

    - engagement: log-scaled, saturates around ~1000 interactions (max 40)
    - recency:    linear decay over 7 days (max 35)
    - keywords:   5 pts per distinct keyword matched (max 25)
    """
    now = now or datetime.now(timezone.utc)

    engagement_pts = min(40.0, 40.0 * math.log10(1 + max(0, item.engagement)) / 3.0)

    if item.timestamp:
        age_hours = max(0.0, (now - item.timestamp).total_seconds() / 3600.0)
        recency_pts = max(0.0, 35.0 * (1 - age_hours / (7 * 24)))
    else:
        recency_pts = 10.0  # unknown date: assume moderately fresh

    keyword_pts = min(25.0, 5.0 * len(set(item.keywords_matched)))

    return round(engagement_pts + recency_pts + keyword_pts, 1)


def enrich(item: IntelItem, keywords: list[str]) -> IntelItem:
    """Fill in keywords_matched, sentiment, and signal_score in place."""
    text = f"{item.title} {item.content}"
    if not item.keywords_matched:
        item.keywords_matched = match_keywords(text, keywords)
    item.sentiment = classify_sentiment(text)
    item.signal_score = signal_score(item)
    return item

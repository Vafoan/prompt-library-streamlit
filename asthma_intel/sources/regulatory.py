"""Regulatory listening: FDA, EMA, and CMS RSS feeds (no API key required).

RSS is parsed with stdlib xml.etree — no feedparser dependency. Items are
kept only when they match at least one configured keyword, since these feeds
cover all therapeutic areas.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

from ..http import cached_get
from ..models import IntelItem
from ..scoring import match_keywords
from .base import BaseSource

FEEDS = [
    (
        "fda_press",
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/press-releases/rss.xml",
    ),
    (
        "fda_medwatch",
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/medwatch/rss.xml",
    ),
    ("ema_news", "https://www.ema.europa.eu/en/rss.xml"),
    ("cms_news", "https://www.cms.gov/newsroom/rss-feeds"),
]

# Broad respiratory/biologics context terms — feed items must hit a configured
# keyword OR one of these to survive filtering.
CONTEXT_TERMS = ["asthma", "respiratory", "biologic", "biosimilar", "inhaler"]


def _parse_pubdate(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = parsedate_to_datetime(value)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            return None


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_rss(xml_text: str) -> list[dict]:
    """Parse RSS 2.0 or Atom into [{title, link, description, pubdate}]."""
    entries: list[dict] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return entries

    for node in root.iter():
        if _strip_ns(node.tag) not in ("item", "entry"):
            continue
        entry = {"title": "", "link": "", "description": "", "pubdate": ""}
        for child in node:
            tag = _strip_ns(child.tag)
            text = (child.text or "").strip()
            if tag == "title":
                entry["title"] = text
            elif tag == "link":
                entry["link"] = text or child.get("href", "")
            elif tag in ("description", "summary", "content"):
                entry["description"] = entry["description"] or text
            elif tag in ("pubDate", "published", "updated", "date"):
                entry["pubdate"] = entry["pubdate"] or text
        if entry["title"] or entry["link"]:
            entries.append(entry)
    return entries


class RegulatorySource(BaseSource):
    name = "regulatory_rss"
    category = "regulatory"

    def available(self) -> bool:
        return True

    def _fetch(self, since: datetime, limit: int) -> list[IntelItem]:
        items: list[IntelItem] = []
        filter_terms = self.keywords + CONTEXT_TERMS

        for feed_name, url in FEEDS:
            try:
                xml_text = cached_get(
                    url,
                    as_json=False,
                    ttl_minutes=self.settings.cache_ttl_minutes,
                )
            except requests.RequestException as exc:
                self.errors.append(f"{feed_name}: {exc}")
                continue

            for entry in parse_rss(xml_text):
                text = f"{entry['title']} {entry['description']}"
                matched = match_keywords(text, filter_terms)
                if not matched:
                    continue
                published = _parse_pubdate(entry["pubdate"])
                if published and published < since:
                    continue
                agency = feed_name.split("_")[0].upper()
                items.append(
                    IntelItem(
                        source=feed_name,
                        category="regulatory",
                        title=entry["title"],
                        content=entry["description"] or entry["title"],
                        url=entry["link"],
                        author=agency,
                        timestamp=published,
                        extra={"feed": feed_name, "agency": agency},
                    )
                )
        return items[:limit]

"""Offline unit tests: scoring, dedupe, filtering, config, RSS parsing, export.

Run with:  python -m pytest tests/  (or python -m unittest discover tests)
"""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from asthma_intel.aggregator import dedupe, filter_items, daily_digest
from asthma_intel.config import DEFAULT_KEYWORDS, all_keywords, load_keywords
from asthma_intel.demo import demo_items
from asthma_intel.exporters import to_csv, CSV_COLUMNS
from asthma_intel.models import IntelItem
from asthma_intel.scoring import (
    classify_sentiment,
    enrich,
    match_keywords,
    signal_score,
)
from asthma_intel.sources.regulatory import parse_rss


def make_item(**overrides) -> IntelItem:
    defaults = dict(
        source="reddit",
        category="social",
        title="Dupixent worked for my severe asthma",
        content="Great improvement in FEV1 after starting dupilumab.",
        url="https://example.com/post/1",
        author="u/test",
        timestamp=datetime.now(timezone.utc) - timedelta(hours=2),
        engagement=50,
    )
    defaults.update(overrides)
    return IntelItem(**defaults)


class TestSentiment(unittest.TestCase):
    def test_positive(self):
        self.assertEqual(
            classify_sentiment("FDA approval — improved efficacy, well tolerated"),
            "positive",
        )

    def test_negative(self):
        self.assertEqual(
            classify_sentiment("Recall after adverse safety signal and shortage"),
            "negative",
        )

    def test_neutral(self):
        self.assertEqual(classify_sentiment("Committee hearing scheduled"), "neutral")


class TestKeywords(unittest.TestCase):
    def test_word_boundary(self):
        # "mAb" must not match inside "mabel"
        self.assertEqual(match_keywords("mabel lives here", ["mAb"]), [])
        self.assertEqual(match_keywords("an anti-IL-5 mAb", ["mAb"]), ["mAb"])

    def test_case_insensitive_and_phrases(self):
        found = match_keywords(
            "New DUPILUMAB data in severe asthma", ["dupilumab", "severe asthma"]
        )
        self.assertEqual(set(found), {"dupilumab", "severe asthma"})

    def test_defaults_loaded(self):
        groups = load_keywords()
        self.assertIn("biologics_drugs", groups)
        self.assertIn("dupilumab", all_keywords(groups))
        self.assertEqual(set(DEFAULT_KEYWORDS), {
            "biologics_drugs", "disease_clinical", "policy_payer", "regulatory",
        })


class TestScoring(unittest.TestCase):
    def test_bounds(self):
        item = make_item(engagement=10_000_000,
                         keywords_matched=["a", "b", "c", "d", "e", "f"],
                         timestamp=datetime.now(timezone.utc))
        self.assertLessEqual(signal_score(item), 100.0)
        empty = make_item(engagement=0, keywords_matched=[],
                          timestamp=datetime.now(timezone.utc) - timedelta(days=30))
        self.assertGreaterEqual(signal_score(empty), 0.0)

    def test_recency_beats_stale(self):
        fresh = make_item(timestamp=datetime.now(timezone.utc))
        stale = make_item(timestamp=datetime.now(timezone.utc) - timedelta(days=6))
        self.assertGreater(signal_score(fresh), signal_score(stale))

    def test_enrich_fills_fields(self):
        item = make_item()
        enrich(item, all_keywords())
        self.assertIn("dupilumab", [k.lower() for k in item.keywords_matched])
        self.assertGreater(item.signal_score, 0)


class TestDedupe(unittest.TestCase):
    def test_same_url_deduped(self):
        a = make_item(signal_score=10.0)
        b = make_item(signal_score=90.0, title="different title, same url")
        result = dedupe([a, b])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].signal_score, 90.0)

    def test_sorted_by_score(self):
        items = [
            make_item(url="https://e.com/1", signal_score=10),
            make_item(url="https://e.com/2", signal_score=80),
            make_item(url="https://e.com/3", signal_score=40),
        ]
        scores = [i.signal_score for i in dedupe(items)]
        self.assertEqual(scores, sorted(scores, reverse=True))


class TestFilters(unittest.TestCase):
    def setUp(self):
        self.items = demo_items()

    def test_category(self):
        congress = filter_items(self.items, category="congress")
        self.assertTrue(congress)
        self.assertTrue(all(i.category == "congress" for i in congress))

    def test_chamber(self):
        senate = filter_items(self.items, chamber="senate")
        self.assertTrue(all(
            i.extra.get("chamber", "").lower() == "senate" for i in senate
        ))

    def test_keyword(self):
        hits = filter_items(self.items, keyword="tezepelumab")
        self.assertTrue(hits)
        for item in hits:
            self.assertIn("tezepelumab",
                          (item.title + item.content).lower())

    def test_min_engagement(self):
        hits = filter_items(self.items, min_engagement=100)
        self.assertTrue(all(i.engagement >= 100 for i in hits))

    def test_digest_size(self):
        self.assertLessEqual(len(daily_digest(self.items, top_n=10)), 10)


class TestRssParsing(unittest.TestCase):
    RSS = """<?xml version="1.0"?>
    <rss version="2.0"><channel><title>Feed</title>
      <item><title>FDA approves biologic</title>
        <link>https://fda.gov/x</link>
        <description>Approval of a new asthma biologic.</description>
        <pubDate>Fri, 10 Jul 2026 12:00:00 GMT</pubDate></item>
    </channel></rss>"""

    ATOM = """<?xml version="1.0"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry><title>EMA update</title>
        <link href="https://ema.europa.eu/y"/>
        <summary>CHMP opinion on dupilumab.</summary>
        <updated>2026-07-10T09:00:00Z</updated></entry>
    </feed>"""

    def test_rss2(self):
        entries = parse_rss(self.RSS)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["title"], "FDA approves biologic")
        self.assertEqual(entries[0]["link"], "https://fda.gov/x")

    def test_atom(self):
        entries = parse_rss(self.ATOM)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["link"], "https://ema.europa.eu/y")

    def test_malformed(self):
        self.assertEqual(parse_rss("not xml at all"), [])


class TestExport(unittest.TestCase):
    def test_csv_roundtrip(self):
        csv_text = to_csv(demo_items())
        lines = csv_text.strip().splitlines()
        self.assertEqual(lines[0], ",".join(CSV_COLUMNS))
        self.assertEqual(len(lines) - 1, len(demo_items()))


class TestModel(unittest.TestCase):
    def test_dict_roundtrip(self):
        item = make_item()
        clone = IntelItem.from_dict(item.to_dict())
        self.assertEqual(clone.id, item.id)
        self.assertEqual(clone.timestamp, item.timestamp)

    def test_stable_id(self):
        self.assertEqual(make_item().id, make_item(title="other").id)  # same URL
        self.assertNotEqual(make_item().id, make_item(url="https://e.com/9").id)


if __name__ == "__main__":
    unittest.main()

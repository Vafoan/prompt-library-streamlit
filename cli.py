#!/usr/bin/env python3
"""Severe Asthma Biologics Intelligence — CLI briefing tool.

Examples:
    python cli.py                          # daily digest (top 10, last 24h)
    python cli.py --all --hours 72         # everything from the last 3 days
    python cli.py --category congress      # congress items only
    python cli.py --chamber senate         # senate bills/hearings only
    python cli.py --keyword Dupixent       # free-text filter
    python cli.py --export briefing.csv    # export view to CSV
    python cli.py --export briefing.pdf    # export view to PDF (needs fpdf2)
    python cli.py --email                  # send SMTP digest (needs SMTP_* env)
    python cli.py --alert                  # background loop + desktop alerts
    python cli.py --demo                   # offline demo with sample data
"""

from __future__ import annotations

import argparse
import sys
import time

from asthma_intel import DISCLAIMER, __version__
from asthma_intel.aggregator import (
    collect,
    daily_digest,
    filter_items,
    load_bookmarks,
    save_bookmark,
)
from asthma_intel.alerts import alert_high_signal
from asthma_intel.config import Settings
from asthma_intel.demo import demo_items
from asthma_intel.emailer import send_digest
from asthma_intel.exporters import write_csv, write_pdf

SENTIMENT_ICONS = {"positive": "▲", "neutral": "•", "negative": "▼"}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="asthma-intel",
        description="Daily intelligence briefing for severe asthma biologics.",
        epilog=DISCLAIMER,
    )
    p.add_argument("--hours", type=int, default=24,
                   help="look-back window in hours (default 24)")
    p.add_argument("--all", action="store_true",
                   help="show all items, not just the top-10 digest")
    p.add_argument("--top", type=int, default=10,
                   help="digest size (default 10)")
    p.add_argument("--source", action="append",
                   help="restrict to source(s): reddit, twitter, congress.gov, "
                        "regulatory_rss, pubmed (repeatable)")
    p.add_argument("--category", choices=["social", "congress", "regulatory", "clinical"],
                   help="filter by category")
    p.add_argument("--chamber", choices=["house", "senate"],
                   help="filter congress items by chamber")
    p.add_argument("--keyword", help="free-text filter on title/content")
    p.add_argument("--min-score", type=float, default=0.0,
                   help="minimum signal score (0-100)")
    p.add_argument("--min-engagement", type=int, default=0,
                   help="minimum social engagement")
    p.add_argument("--export", metavar="PATH",
                   help="export current view to .csv or .pdf")
    p.add_argument("--email", action="store_true",
                   help="send the digest via SMTP (uses SMTP_* env vars)")
    p.add_argument("--alert", action="store_true",
                   help="run continuously; desktop-notify on high-signal items")
    p.add_argument("--interval", type=int, default=15,
                   help="polling interval in minutes for --alert (default 15)")
    p.add_argument("--bookmark", metavar="ITEM_ID",
                   help="bookmark an item by its id from a previous run")
    p.add_argument("--bookmarks", action="store_true",
                   help="show saved bookmarks and exit")
    p.add_argument("--demo", action="store_true",
                   help="use bundled sample data (offline, no API keys)")
    p.add_argument("--json", action="store_true", help="output JSON")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def render(items, settings: Settings, errors: list[str], as_json: bool) -> None:
    if as_json:
        import json

        print(json.dumps([i.to_dict() for i in items], indent=2))
        return

    print(f"\n{'═' * 78}")
    print("  SEVERE ASTHMA BIOLOGICS — INTELLIGENCE BRIEFING")
    print(f"  {len(items)} item(s) · timezone {settings.user_timezone}")
    print(f"{'═' * 78}")
    if not items:
        print("\n  No items matched the current filters.\n")
    for item in items:
        icon = SENTIMENT_ICONS.get(item.sentiment, "•")
        print(f"\n{item.badge} [{item.signal_score:5.1f}] {item.title}")
        print(f"   {item.source} · {item.author or '—'} · "
              f"{item.local_time(settings.user_timezone)} · "
              f"sentiment {icon} {item.sentiment} · engagement {item.engagement}")
        if item.keywords_matched:
            print(f"   keywords: {', '.join(item.keywords_matched[:8])}")
        print(f"   {item.snippet(200)}")
        print(f"   {item.url}")
        print(f"   id: {item.id}")
    if errors:
        print(f"\n{'─' * 78}\n  Notes:")
        for err in errors:
            print(f"  · {err}")
    print(f"\n{'─' * 78}\n  {DISCLAIMER}\n")


def get_items(args, settings: Settings):
    if args.demo:
        return demo_items(), ["demo mode: bundled sample data, no live calls"]
    return collect(
        settings,
        hours=args.hours,
        sources=args.source,
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = Settings.from_env()

    if args.bookmarks:
        bookmarks = load_bookmarks()
        render(bookmarks, settings, [], args.json)
        return 0

    start = time.time()
    items, errors = get_items(args, settings)

    if args.bookmark:
        match = next((i for i in items if i.id == args.bookmark), None)
        if match:
            save_bookmark(match)
            print(f"Bookmarked: {match.title}")
            return 0
        print(f"No item with id {args.bookmark} in current results.", file=sys.stderr)
        return 1

    items = filter_items(
        items,
        category=args.category,
        chamber=args.chamber,
        min_score=args.min_score,
        min_engagement=args.min_engagement,
        keyword=args.keyword,
    )
    if not args.all:
        items = daily_digest(items, top_n=args.top)

    if args.alert:
        seen: set[str] = set()
        print(f"Alert mode: polling every {args.interval} min, "
              f"threshold {settings.alert_threshold}. Ctrl-C to stop.")
        try:
            while True:
                seen = alert_high_signal(items, settings.alert_threshold, seen)
                time.sleep(args.interval * 60)
                items, errors = get_items(args, settings)
                items = filter_items(items, category=args.category,
                                     chamber=args.chamber,
                                     min_score=args.min_score,
                                     min_engagement=args.min_engagement,
                                     keyword=args.keyword)
        except KeyboardInterrupt:
            print("\nAlert mode stopped.")
            return 0

    render(items, settings, errors, args.json)

    if args.export:
        if args.export.lower().endswith(".pdf"):
            write_pdf(items, args.export, settings.user_timezone)
        else:
            write_csv(items, args.export, settings.user_timezone)
        print(f"Exported {len(items)} item(s) → {args.export}")

    if args.email:
        if send_digest(settings, items):
            print(f"Email digest sent to {settings.smtp_to}")
        else:
            print("Email skipped: SMTP_HOST/SMTP_FROM/SMTP_TO not configured.",
                  file=sys.stderr)

    if not args.json:
        print(f"  Briefing completed in {time.time() - start:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Severe Asthma Biologics Intelligence — Streamlit dashboard.

Run with:  streamlit run intel_app.py
"""

from __future__ import annotations

import json
from datetime import datetime

import streamlit as st

from asthma_intel import DISCLAIMER
from asthma_intel.aggregator import (
    collect,
    daily_digest,
    filter_items,
    load_bookmarks,
    remove_bookmark,
    save_bookmark,
)
from asthma_intel.config import KEYWORDS_PATH, Settings, load_keywords
from asthma_intel.demo import demo_items
from asthma_intel.exporters import to_csv
from asthma_intel.models import IntelItem

st.set_page_config(
    page_title="Asthma Biologics Intel", page_icon="🫁", layout="wide"
)

SENTIMENT_ICONS = {"positive": "🟢 ▲", "neutral": "⚪ •", "negative": "🔴 ▼"}


@st.cache_data(ttl=60 * 15, show_spinner="Collecting intelligence…")
def _collect_cached(hours: int, demo: bool):
    settings = Settings.from_env()
    if demo:
        items = demo_items()
        errors = ["Demo mode: bundled sample data, no live API calls."]
    else:
        items, errors = collect(settings, hours=hours)
    return [i.to_dict() for i in items], errors


def _render_item(item: IntelItem, settings: Settings, bookmarked_ids: set[str],
                 ctx: str = "main"):
    with st.container(border=True):
        head, score_col, mark_col = st.columns([8, 1.2, 1.2])
        head.markdown(f"**{item.badge} {item.title}**")
        score_col.metric("Signal", f"{item.signal_score:.0f}")
        key = f"bm_{ctx}_{item.id}"
        if item.id in bookmarked_ids:
            if mark_col.button("🔖 Saved", key=key, help="Remove bookmark"):
                remove_bookmark(item.id)
                st.rerun()
        else:
            if mark_col.button("➕ Save", key=key, help="Bookmark this item"):
                save_bookmark(item)
                st.rerun()
        st.caption(
            f"{item.source} · {item.author or '—'} · "
            f"{item.local_time(settings.user_timezone)} · "
            f"sentiment {SENTIMENT_ICONS.get(item.sentiment, item.sentiment)} · "
            f"engagement {item.engagement}"
        )
        st.write(item.snippet(320))
        if item.keywords_matched:
            st.caption("Keywords: " + ", ".join(item.keywords_matched[:10]))
        st.markdown(f"[Open source ↗]({item.url})")


def main() -> None:
    settings = Settings.from_env()

    st.sidebar.title("🫁 Asthma Biologics Intel")
    demo = st.sidebar.toggle(
        "Demo mode (sample data)",
        value=not settings.congress_api_key and not settings.twitter_bearer_token,
        help="Use bundled sample data — no API keys or network needed.",
    )
    hours = st.sidebar.slider("Look-back window (hours)", 6, 168, 24, step=6)
    st.sidebar.markdown("---")
    category = st.sidebar.multiselect(
        "Category",
        ["social", "congress", "regulatory", "clinical"],
        default=[],
        format_func=lambda c: {"social": "🔵 Social", "congress": "🟡 Congress",
                               "regulatory": "🔴 Regulatory",
                               "clinical": "🟢 Clinical"}[c],
    )
    chamber = st.sidebar.selectbox("Chamber (congress)", ["All", "House", "Senate"])
    min_score = st.sidebar.slider("Min signal score", 0, 100, 0)
    min_engagement = st.sidebar.number_input("Min engagement", 0, 10000, 0)
    keyword = st.sidebar.text_input("Free-text filter")
    if st.sidebar.button("🔄 Refresh data"):
        _collect_cached.clear()
        st.rerun()

    raw_items, errors = _collect_cached(hours, demo)
    items = [IntelItem.from_dict(d) for d in raw_items]

    filtered = items
    if category:
        filtered = [i for i in filtered if i.category in category]
    filtered = filter_items(
        filtered,
        chamber=None if chamber == "All" else chamber,
        min_score=float(min_score),
        min_engagement=int(min_engagement),
        keyword=keyword or None,
    )

    bookmarked_ids = {b.id for b in load_bookmarks()}

    tab_digest, tab_all, tab_saved, tab_config = st.tabs(
        ["📋 Daily Digest", "📡 All Signals", "🔖 Bookmarks", "⚙️ Keywords"]
    )

    with tab_digest:
        st.subheader("Top 10 — past %dh" % hours)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total signals", len(items))
        c2.metric("🔵 Social", sum(1 for i in items if i.category == "social"))
        c3.metric("🟡 Congress", sum(1 for i in items if i.category == "congress"))
        c4.metric("🔴 Regulatory",
                  sum(1 for i in items if i.category == "regulatory"))
        for item in daily_digest(filtered, top_n=10):
            _render_item(item, settings, bookmarked_ids, ctx="digest")

    with tab_all:
        st.subheader(f"All signals ({len(filtered)})")
        csv_data = to_csv(filtered, settings.user_timezone)
        st.download_button(
            "⬇️ Export CSV",
            csv_data.encode("utf-8"),
            file_name=f"asthma_intel_{datetime.now():%Y%m%d_%H%M}.csv",
            mime="text/csv",
        )
        for item in filtered:
            _render_item(item, settings, bookmarked_ids, ctx="all")

    with tab_saved:
        bookmarks = load_bookmarks()
        st.subheader(f"Saved items ({len(bookmarks)})")
        if bookmarks:
            st.download_button(
                "⬇️ Export bookmarks CSV",
                to_csv(bookmarks, settings.user_timezone).encode("utf-8"),
                file_name="asthma_intel_bookmarks.csv",
                mime="text/csv",
            )
        for item in bookmarks:
            _render_item(item, settings, bookmarked_ids, ctx="saved")

    with tab_config:
        st.subheader("Keyword groups")
        st.caption(f"Stored in `{KEYWORDS_PATH}` — edit below and save.")
        groups = load_keywords()
        edited = st.text_area(
            "keywords.json",
            value=json.dumps(groups, indent=2),
            height=400,
        )
        if st.button("💾 Save keywords"):
            try:
                parsed = json.loads(edited)
                assert isinstance(parsed, dict)
                KEYWORDS_PATH.parent.mkdir(parents=True, exist_ok=True)
                KEYWORDS_PATH.write_text(json.dumps(parsed, indent=2))
                _collect_cached.clear()
                st.success("Saved. Data will refresh with the new keywords.")
            except (json.JSONDecodeError, AssertionError):
                st.error("Invalid JSON — expected an object of keyword lists.")

    if errors:
        with st.expander(f"⚠️ Source notes ({len(errors)})"):
            for err in errors:
                st.caption(f"· {err}")

    st.markdown("---")
    st.caption(f"⚠️ {DISCLAIMER}")


main()

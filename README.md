# Severe Asthma Biologics Intelligence

A daily-briefing tool for **Severe Asthma Biologics Managers** — aggregates competitive,
regulatory, and legislative signals about biologic therapies for severe asthma
(dupilumab/Dupixent, mepolizumab/Nucala, benralizumab/Fasenra, tezepelumab/Tezspire,
omalizumab/Xolair) from social media, the U.S. Congress, FDA/EMA/CMS feeds, and PubMed.

> ⚠️ **This tool is for professional monitoring purposes only. Consult medical/legal
> teams before acting on any signals.**

*(This repository also hosts the original [Prompt Library & Builder](#prompt-library--builder-legacy-app) Streamlit app — see the bottom of this file.)*

---

## Features

| Module | Source | Auth needed |
|---|---|---|
| 🔵 Social listening | Reddit (r/Asthma, r/medicine) via public JSON | none (optional script app) |
| 🔵 Social listening | Twitter/X API v2 recent search | `TWITTER_BEARER_TOKEN` |
| 🟡 Congress listening | congress.gov bills + committee hearings (HELP, E&C, Finance) | `CONGRESS_API_KEY` (free) |
| 🔴 Regulatory | FDA press releases + MedWatch, EMA news, CMS newsroom RSS | none |
| 🟢 Clinical | PubMed E-utilities (severe/eosinophilic asthma × biologics) | none (optional `NCBI_API_KEY`) |

Every item is normalized, deduplicated, timestamped in your timezone, tagged with
matched keywords, given a **sentiment** (keyword heuristic) and a **signal-strength
score (0–100)** combining engagement, recency, and keyword density.

- **Daily Digest** — top 10 items across all sources from the past 24 h
- **Filtering** — category, chamber (House/Senate), date window, min score, min engagement, free text
- **Bookmarking** — save items to a persistent list
- **Export** — CSV or PDF
- **Email digest** — optional SMTP daily summary
- **Alert mode** — background polling with desktop notifications for high-signal items
- **Caching + backoff** — responses cached for `CACHE_TTL_MINUTES` (default 30), exponential backoff on 429/5xx, stale-cache fallback so a briefing never dies on one flaky API

## Project layout

```
asthma_intel/
├── __init__.py          # version + disclaimer
├── config.py            # .env loader, keyword groups, Settings
├── models.py            # IntelItem — the normalized signal record
├── http.py              # cached GET with exponential backoff
├── scoring.py           # sentiment heuristics + signal score
├── aggregator.py        # parallel fan-out, dedupe, filters, digest, bookmarks
├── exporters.py         # CSV / PDF export
├── emailer.py           # SMTP digest
├── alerts.py            # desktop notifications
├── demo.py              # bundled sample data (offline demo mode)
└── sources/
    ├── base.py          # BaseSource — error containment + enrichment
    ├── reddit.py        # 🔵 r/Asthma + r/medicine
    ├── twitter.py       # 🔵 X API v2 recent search
    ├── congress.py      # 🟡 congress.gov bills + hearings
    ├── regulatory.py    # 🔴 FDA / EMA / CMS RSS
    └── pubmed.py        # 🟢 NCBI E-utilities
cli.py                   # CLI entrypoint
intel_app.py             # Streamlit dashboard
config/keywords.json     # editable keyword groups
tests/test_core.py       # offline unit tests (22)
.env.example             # credential template
```

## Setup

```bash
git clone <this-repo> && cd prompt-library-streamlit
pip install -r requirements.txt
cp .env.example .env      # then fill in your keys (see below)
```

### Getting API keys

- **congress.gov** (free, ~1 min): request a key at <https://api.congress.gov/sign-up/>,
  put it in `.env` as `CONGRESS_API_KEY`. Without it the Congress module is skipped.
- **Twitter/X** (paid tiers): create a project at <https://developer.twitter.com>,
  copy the *Bearer Token* into `TWITTER_BEARER_TOKEN`. Without it the X module is
  skipped and Reddit/RSS provide social coverage.
- **Reddit** — works out of the box via public JSON endpoints. For higher rate
  limits create a *script* app at <https://www.reddit.com/prefs/apps> and set
  `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET`.
- **PubMed** — works without a key; an `NCBI_API_KEY`
  (<https://www.ncbi.nlm.nih.gov/account/settings/>) raises the rate limit.
- **SMTP** (optional, for `--email`): any SMTP relay; set `SMTP_HOST/PORT/USER/PASSWORD/FROM/TO`.

Credentials live **only** in `.env` (git-ignored) — never hardcode them.

## Usage

### CLI briefing

```bash
python cli.py                          # daily digest: top 10, past 24 h
python cli.py --all --hours 72         # everything from the past 3 days
python cli.py --category congress      # 🟡 congress items only
python cli.py --chamber senate         # senate bills/hearings only
python cli.py --keyword Dupixent       # free-text filter
python cli.py --min-score 50           # only high-signal items
python cli.py --source reddit --source pubmed   # restrict sources
python cli.py --export briefing.csv    # export view to CSV
python cli.py --export briefing.pdf    # export view to PDF
python cli.py --email                  # send SMTP digest
python cli.py --alert --interval 15    # background loop + desktop notifications
python cli.py --bookmark <item-id>     # save an item (ids shown in output)
python cli.py --bookmarks              # list saved items
python cli.py --json                   # machine-readable output
python cli.py --demo                   # offline demo — no keys or network needed
```

### Web dashboard

```bash
streamlit run intel_app.py
```

Tabs: **📋 Daily Digest** (top-10 + category metrics), **📡 All Signals** (with CSV
export), **🔖 Bookmarks**, **⚙️ Keywords** (edit keyword groups in the browser —
persisted to `config/keywords.json`). Sidebar filters: look-back window, category,
chamber, min score/engagement, free text. A **Demo mode** toggle runs entirely on
bundled sample data.

### Keyword configuration

Edit `config/keywords.json` (or the ⚙️ Keywords tab). Four default groups ship
pre-loaded: `biologics_drugs`, `disease_clinical`, `policy_payer`, `regulatory`.

### Tests

```bash
python -m unittest discover tests     # 22 offline tests, no network needed
```

## Sample output (demo mode)

```
══════════════════════════════════════════════════════════════════════════════
  SEVERE ASTHMA BIOLOGICS — INTELLIGENCE BRIEFING
  10 item(s) · timezone US/Eastern
══════════════════════════════════════════════════════════════════════════════

🔵 [ 90.1] Six months on Tezspire — my experience with severe asthma
   reddit · u/breathe_easy_demo · 2026-07-10 22:33 EDT · sentiment ▼ negative · engagement 214
   keywords: tezepelumab, Tezspire, severe asthma, FeNO, prior authorization
   After years of prednisone bursts and two hospitalizations a year, my pulmonologist…
   https://www.reddit.com/r/Asthma/demo_tezspire
   id: 24bae4c00fd15c0a

🔵 [ 87.4] Benralizumab real-world remission data thread
   twitter · @demo_pulmo · 2026-07-10 19:33 EDT · sentiment ▲ positive · engagement 356
   keywords: benralizumab, Fasenra, biologic, eosinophilic asthma
   New real-world cohort: 41% of severe eosinophilic asthma patients on benralizumab…
   https://x.com/demo_pulmo/status/1
   ...

──────────────────────────────────────────────────────────────────────────────
  This tool is for professional monitoring purposes only. Consult medical/legal
  teams before acting on any signals.

  Briefing completed in 0.4s
```

## Design notes

- **Modular sources** — each source subclasses `BaseSource`; failures are contained
  per source and surfaced as notes, so a briefing always completes (<60 s target).
- **Graceful fallback** — missing credentials skip a module instead of crashing;
  rate-limited endpoints back off exponentially and fall back to stale cache.
- **PII** — raw social content is only held in the per-session TTL cache
  (`data/cache/`, git-ignored) and is never persisted beyond it unless you
  explicitly bookmark or export an item.

---

## Prompt Library & Builder (legacy app)

The original Streamlit prompt-library app still works:

```bash
streamlit run app.py
```

Files: `app.py`, `patterns.csv`, `prompts.csv`.

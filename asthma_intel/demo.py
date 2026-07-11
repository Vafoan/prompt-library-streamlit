"""Bundled sample data so the app can be demoed offline / without API keys."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .config import all_keywords
from .models import IntelItem
from .scoring import enrich


def demo_items() -> list[IntelItem]:
    now = datetime.now(timezone.utc)
    keywords = all_keywords()
    raw = [
        IntelItem(
            source="reddit", category="social",
            title="Six months on Tezspire — my experience with severe asthma",
            content=(
                "After years of prednisone bursts and two hospitalizations a year, "
                "my pulmonologist started me on tezepelumab (Tezspire). Six months "
                "in, zero exacerbations and my FeNO dropped from 68 to 21. Prior "
                "authorization took 5 weeks though, which felt endless."
            ),
            url="https://www.reddit.com/r/Asthma/demo_tezspire",
            author="u/breathe_easy_demo",
            timestamp=now - timedelta(hours=5),
            engagement=214,
            extra={"subreddit": "r/Asthma"},
        ),
        IntelItem(
            source="reddit", category="social",
            title="Insurer forcing step therapy before approving Dupixent",
            content=(
                "My insurance denied dupilumab until I fail two inhaled "
                "corticosteroid/LABA combos. Doctor says my eosinophil count "
                "already justifies a biologic. Anyone appealed a step therapy "
                "denial successfully?"
            ),
            url="https://www.reddit.com/r/Asthma/demo_dupixent_step",
            author="u/wheezy_and_angry",
            timestamp=now - timedelta(hours=11),
            engagement=87,
            extra={"subreddit": "r/Asthma"},
        ),
        IntelItem(
            source="twitter", category="social",
            title="Benralizumab real-world remission data thread",
            content=(
                "New real-world cohort: 41% of severe eosinophilic asthma patients "
                "on benralizumab (Fasenra) met clinical remission criteria at 2 "
                "years. Impressive durability for an anti-IL-5R biologic. #ATS2026"
            ),
            url="https://x.com/demo_pulmo/status/1",
            author="@demo_pulmo",
            timestamp=now - timedelta(hours=8),
            engagement=356,
        ),
        IntelItem(
            source="congress.gov", category="congress",
            title="HR1234: Safe Step Act — limits on step therapy protocols",
            content=(
                "Latest action (2026-07-08): Referred to the House Committee on "
                "Energy and Commerce. Requires group health plans to provide a "
                "clear exceptions process for step therapy (fail-first) protocols, "
                "directly affecting biologic access for severe asthma patients."
            ),
            url="https://www.congress.gov/bill/119th-congress/house-bill/1234",
            author="House",
            timestamp=now - timedelta(hours=30),
            extra={"bill_number": "HR1234", "chamber": "House",
                   "last_action_date": "2026-07-08"},
        ),
        IntelItem(
            source="congress.gov", category="congress",
            title="Hearing: Lowering Patient Costs for Biologic Therapies",
            content=(
                "Senate HELP — Scheduled hearing on biosimilar competition, "
                "interchangeable biologic designation, and PBM formulary practices."
            ),
            url="https://www.congress.gov/committee-meeting/119th-congress/senate-event/demo",
            author="Senate HELP",
            timestamp=now + timedelta(hours=48),
            extra={"chamber": "Senate", "committees": ["Senate HELP"]},
        ),
        IntelItem(
            source="fda_press", category="regulatory",
            title="FDA approves label update for tezepelumab: new self-administration option",
            content=(
                "FDA approved a label update for Tezspire (tezepelumab) adding a "
                "single-use pre-filled pen for at-home self-administration in "
                "severe asthma patients 12 and older."
            ),
            url="https://www.fda.gov/news-events/demo-tezspire-label",
            author="FDA",
            timestamp=now - timedelta(hours=20),
            extra={"agency": "FDA"},
        ),
        IntelItem(
            source="ema_news", category="regulatory",
            title="EMA CHMP positive opinion: dupilumab new indication",
            content=(
                "CHMP adopted a positive opinion recommending an expanded "
                "indication for Dupixent (dupilumab). Approval decision expected "
                "within 67 days."
            ),
            url="https://www.ema.europa.eu/en/demo-dupilumab-chmp",
            author="EMA",
            timestamp=now - timedelta(hours=44),
            extra={"agency": "EMA"},
        ),
        IntelItem(
            source="pubmed", category="clinical",
            title=(
                "Comparative effectiveness of anti-TSLP vs anti-IL-5 biologics in "
                "severe eosinophilic asthma: a retrospective cohort"
            ),
            content="Journal of Allergy and Clinical Immunology — Comparative Study",
            url="https://pubmed.ncbi.nlm.nih.gov/demo1/",
            author="Chen L, Rodriguez M, Okafor A",
            timestamp=now - timedelta(hours=15),
            extra={"pmid": "demo1"},
        ),
        IntelItem(
            source="cms_news", category="regulatory",
            title="CMS proposes specialty pharmacy transparency rules affecting biologics",
            content=(
                "Proposed rule would require Part D plans to report specialty "
                "pharmacy reimbursement and copay accumulator practices, with "
                "implications for biologic therapies including severe asthma mAbs."
            ),
            url="https://www.cms.gov/newsroom/demo-specialty-transparency",
            author="CMS",
            timestamp=now - timedelta(hours=50),
            extra={"agency": "CMS"},
        ),
        IntelItem(
            source="reddit", category="social",
            title="Xolair shortage at my specialty pharmacy?",
            content=(
                "Specialty pharmacy said my omalizumab (Xolair) shipment is "
                "delayed 3 weeks due to a supply issue. Anyone else seeing a "
                "shortage? Worried about an exacerbation without it."
            ),
            url="https://www.reddit.com/r/Asthma/demo_xolair_shortage",
            author="u/allergic_to_everything",
            timestamp=now - timedelta(hours=3),
            engagement=45,
            extra={"subreddit": "r/Asthma"},
        ),
    ]
    return [enrich(item, keywords) for item in raw]

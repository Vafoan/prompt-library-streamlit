"""Configuration: .env loading, keyword groups, app settings."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
CACHE_DIR = DATA_DIR / "cache"
BOOKMARKS_PATH = DATA_DIR / "bookmarks.json"
KEYWORDS_PATH = CONFIG_DIR / "keywords.json"

DEFAULT_KEYWORDS: dict[str, list[str]] = {
    "biologics_drugs": [
        "dupilumab", "Dupixent", "mepolizumab", "Nucala", "benralizumab",
        "Fasenra", "tezepelumab", "Tezspire", "omalizumab", "Xolair",
        "IL-5", "IL-4", "IL-13", "TSLP", "IgE", "biologic", "mAb",
    ],
    "disease_clinical": [
        "severe asthma", "eosinophilic asthma", "T2 asthma",
        "asthma exacerbation", "FeNO", "eosinophil count", "spirometry",
        "FEV1", "step-up therapy",
    ],
    "policy_payer": [
        "prior authorization", "step therapy", "formulary", "Part B vs Part D",
        "biosimilar", "interchangeable biologic", "CMS", "IRA drug pricing",
        "specialty pharmacy", "copay accumulator",
    ],
    "regulatory": [
        "FDA biologics", "EMA biologics", "new indication", "BLA", "351(k)",
        "biosimilar approval", "REMS", "label update", "post-market",
    ],
}


def load_dotenv(path: Path | None = None) -> None:
    """Minimal .env loader (stdlib only). Existing env vars win."""
    env_path = path or PROJECT_ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_keywords(path: Path | None = None) -> dict[str, list[str]]:
    """Load keyword groups from config/keywords.json, falling back to defaults."""
    kw_path = path or KEYWORDS_PATH
    if kw_path.exists():
        try:
            data = json.loads(kw_path.read_text())
            if isinstance(data, dict) and data:
                return {str(k): [str(t) for t in v] for k, v in data.items()}
        except (json.JSONDecodeError, TypeError):
            pass
    return {k: list(v) for k, v in DEFAULT_KEYWORDS.items()}


def all_keywords(groups: dict[str, list[str]] | None = None) -> list[str]:
    groups = groups or load_keywords()
    seen: dict[str, None] = {}
    for terms in groups.values():
        for t in terms:
            seen.setdefault(t, None)
    return list(seen)


@dataclass
class Settings:
    congress_api_key: str = ""
    twitter_bearer_token: str = ""
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "asthma-biologics-intel/1.0"
    ncbi_api_key: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_to: str = ""
    cache_ttl_minutes: int = 30
    user_timezone: str = "US/Eastern"
    alert_threshold: int = 60
    min_engagement: int = 0
    keywords: dict[str, list[str]] = field(default_factory=load_keywords)

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()

        def _int(name: str, default: int) -> int:
            try:
                return int(os.environ.get(name, default))
            except ValueError:
                return default

        return cls(
            congress_api_key=os.environ.get("CONGRESS_API_KEY", ""),
            twitter_bearer_token=os.environ.get("TWITTER_BEARER_TOKEN", ""),
            reddit_client_id=os.environ.get("REDDIT_CLIENT_ID", ""),
            reddit_client_secret=os.environ.get("REDDIT_CLIENT_SECRET", ""),
            reddit_user_agent=os.environ.get(
                "REDDIT_USER_AGENT", "asthma-biologics-intel/1.0"
            ),
            ncbi_api_key=os.environ.get("NCBI_API_KEY", ""),
            smtp_host=os.environ.get("SMTP_HOST", ""),
            smtp_port=_int("SMTP_PORT", 587),
            smtp_user=os.environ.get("SMTP_USER", ""),
            smtp_password=os.environ.get("SMTP_PASSWORD", ""),
            smtp_from=os.environ.get("SMTP_FROM", ""),
            smtp_to=os.environ.get("SMTP_TO", ""),
            cache_ttl_minutes=_int("CACHE_TTL_MINUTES", 30),
            user_timezone=os.environ.get("USER_TIMEZONE", "US/Eastern"),
            alert_threshold=_int("ALERT_THRESHOLD", 60),
            min_engagement=_int("MIN_ENGAGEMENT", 0),
        )

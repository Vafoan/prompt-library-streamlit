"""HTTP layer: TTL file cache + exponential-backoff retries for rate limits."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import requests

from .config import CACHE_DIR

USER_AGENT = "asthma-biologics-intel/1.0 (professional monitoring tool)"
MAX_RETRIES = 3
BACKOFF_BASE_SECONDS = 2.0


def _cache_key(url: str, params: dict | None) -> str:
    basis = url + "|" + json.dumps(params or {}, sort_keys=True)
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()


def _cache_path(key: str) -> Path:
    return CACHE_DIR / f"{key}.json"


def _read_cache(key: str, ttl_minutes: int) -> dict | None:
    path = _cache_path(key)
    if not path.exists():
        return None
    try:
        entry = json.loads(path.read_text())
        if time.time() - entry["fetched_at"] <= ttl_minutes * 60:
            return entry["payload"]
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    return None


def _write_cache(key: str, payload: dict | str) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    _cache_path(key).write_text(
        json.dumps({"fetched_at": time.time(), "payload": payload})
    )


def cached_get(
    url: str,
    params: dict | None = None,
    headers: dict | None = None,
    ttl_minutes: int = 30,
    as_json: bool = True,
    timeout: int = 20,
):
    """GET with TTL cache and exponential backoff on 429/5xx.

    Returns parsed JSON (as_json=True) or response text. Raises
    requests.RequestException after exhausting retries with no cache.
    """
    key = _cache_key(url, params)
    cached = _read_cache(key, ttl_minutes)
    if cached is not None:
        return cached

    merged_headers = {"User-Agent": USER_AGENT}
    if headers:
        merged_headers.update(headers)

    last_exc: Exception | None = None
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(
                url, params=params, headers=merged_headers, timeout=timeout
            )
            if resp.status_code == 429 or resp.status_code >= 500:
                retry_after = resp.headers.get("Retry-After")
                delay = (
                    float(retry_after)
                    if retry_after and retry_after.isdigit()
                    else BACKOFF_BASE_SECONDS * (2 ** attempt)
                )
                time.sleep(min(delay, 30))
                last_exc = requests.HTTPError(
                    f"HTTP {resp.status_code} from {url}", response=resp
                )
                continue
            resp.raise_for_status()
            payload = resp.json() if as_json else resp.text
            _write_cache(key, payload)
            return payload
        except requests.RequestException as exc:
            last_exc = exc
            time.sleep(BACKOFF_BASE_SECONDS * (2 ** attempt))

    # Fall back to stale cache rather than failing the whole briefing.
    path = _cache_path(key)
    if path.exists():
        try:
            return json.loads(path.read_text())["payload"]
        except (json.JSONDecodeError, KeyError, OSError):
            pass
    raise last_exc  # type: ignore[misc]

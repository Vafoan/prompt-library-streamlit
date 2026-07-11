"""PubMed alerts via NCBI E-utilities (no key needed; key raises rate limit)."""

from __future__ import annotations

from datetime import datetime, timezone

from ..http import cached_get
from ..models import IntelItem
from .base import BaseSource

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
QUERY = (
    '("severe asthma"[Title/Abstract] OR "eosinophilic asthma"[Title/Abstract]) '
    "AND (dupilumab OR mepolizumab OR benralizumab OR tezepelumab OR omalizumab "
    'OR biologic*[Title/Abstract])'
)


class PubMedSource(BaseSource):
    name = "pubmed"
    category = "clinical"

    def available(self) -> bool:
        return True

    def _params(self, **kwargs) -> dict:
        if self.settings.ncbi_api_key:
            kwargs["api_key"] = self.settings.ncbi_api_key
        return kwargs

    def _fetch(self, since: datetime, limit: int) -> list[IntelItem]:
        days = max(1, (datetime.now(timezone.utc) - since).days or 1)
        search = cached_get(
            f"{EUTILS}/esearch.fcgi",
            params=self._params(
                db="pubmed",
                term=QUERY,
                reldate=days,
                datetype="pdat",
                retmax=min(limit, 30),
                retmode="json",
                sort="date",
            ),
            ttl_minutes=self.settings.cache_ttl_minutes,
        )
        ids = search.get("esearchresult", {}).get("idlist", [])
        if not ids:
            return []

        summary = cached_get(
            f"{EUTILS}/esummary.fcgi",
            params=self._params(db="pubmed", id=",".join(ids), retmode="json"),
            ttl_minutes=self.settings.cache_ttl_minutes,
        )
        result = summary.get("result", {})

        items: list[IntelItem] = []
        for pmid in ids:
            doc = result.get(pmid, {})
            if not doc:
                continue
            authors = [a.get("name", "") for a in doc.get("authors", [])[:3]]
            pubdate = doc.get("sortpubdate", "") or doc.get("pubdate", "")
            timestamp = None
            if pubdate:
                try:
                    timestamp = datetime.strptime(
                        pubdate[:10], "%Y/%m/%d"
                    ).replace(tzinfo=timezone.utc)
                except ValueError:
                    pass
            items.append(
                IntelItem(
                    source="pubmed",
                    category="clinical",
                    title=doc.get("title", ""),
                    content=(
                        f"{doc.get('fulljournalname', '')} — "
                        f"{doc.get('pubtype', [''])[0] if doc.get('pubtype') else ''}"
                    ),
                    url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    author=", ".join(a for a in authors if a),
                    timestamp=timestamp,
                    extra={"pmid": pmid, "journal": doc.get("fulljournalname", "")},
                )
            )
        return items

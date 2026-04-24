"""Core scanner: pull feeds, score entries, persist dedup state, emit items."""
from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import feedparser
import yaml

from .relevance import Scorer
from .state import State

log = logging.getLogger(__name__)

# Many regulator sites (Fed, BIS) return 403 to feedparser's default UA.
# Any non-empty, non-script-looking UA works.
USER_AGENT = "regscan/0.1 (RSS reader; +https://github.com/)"


@dataclass
class FeedItem:
    guid: str
    source: str
    source_tags: list[str]
    title: str
    link: str
    published: Optional[datetime]
    summary: str
    score: int = 0
    matched_keywords: list[str] = field(default_factory=list)

    @property
    def relevant(self) -> bool:
        return self.score > 0


@dataclass
class ScanConfig:
    feeds: list[dict]
    scorer: Scorer
    digest_dir: Path
    state_db: Path
    lookback_days: int = 14

    @classmethod
    def from_yaml(cls, path: str | Path) -> "ScanConfig":
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        rel = data.get("relevance", {}) or {}
        scorer = Scorer(
            keywords=rel.get("keywords", {}) or {},
            threshold=int(rel.get("threshold", 3)),
        )
        out = data.get("output", {}) or {}
        feeds = [f for f in (data.get("feeds") or []) if f.get("enabled", True)]
        return cls(
            feeds=feeds,
            scorer=scorer,
            digest_dir=Path(out.get("digest_dir", "./digests")),
            state_db=Path(out.get("state_db", "./state.sqlite")),
            lookback_days=int(out.get("lookback_days", 14)),
        )


def _stable_guid(entry, feed_url: str) -> str:
    """Derive a stable ID. Prefer entry id/guid, then link, then hashed title."""
    for key in ("id", "guid"):
        val = entry.get(key)
        if val:
            return str(val)
    link = entry.get("link")
    if link:
        return str(link)
    title = entry.get("title", "")
    h = hashlib.sha1(f"{feed_url}|{title}".encode("utf-8")).hexdigest()
    return f"sha1:{h}"


def _parse_published(entry) -> Optional[datetime]:
    for key in ("published_parsed", "updated_parsed"):
        t = entry.get(key)
        if t:
            try:
                return datetime(*t[:6], tzinfo=timezone.utc)
            except (TypeError, ValueError):
                continue
    return None


_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")


def _strip_html(s: str) -> str:
    """Cheap HTML stripping. Avoids a BeautifulSoup dependency for this use."""
    if not s:
        return ""
    return _WHITESPACE_RE.sub(" ", _HTML_TAG_RE.sub("", s)).strip()


def scan(cfg: ScanConfig) -> list[FeedItem]:
    """Pull all enabled feeds, score, dedupe, return new items (relevant and not).

    Items older than `lookback_days` on first sight are silently recorded as
    seen and skipped — this prevents a flood on first run.
    """
    state = State(cfg.state_db)
    cutoff = datetime.now(timezone.utc) - timedelta(days=cfg.lookback_days)
    new_items: list[FeedItem] = []

    for src in cfg.feeds:
        name = src["name"]
        url = src["url"]
        tags = src.get("tags", []) or []
        log.info("Fetching: %s", name)

        try:
            parsed = feedparser.parse(url, agent=USER_AGENT)
        except Exception as exc:  # feedparser rarely raises, but just in case
            log.warning("Feed fetch failed for %s: %s", name, exc)
            continue

        if parsed.bozo and not parsed.entries:
            log.warning("Feed error for %s: %s", name, parsed.get("bozo_exception"))
            continue

        for entry in parsed.entries:
            guid = _stable_guid(entry, url)
            if state.is_seen(guid):
                continue

            published = _parse_published(entry)
            title = (entry.get("title") or "").strip()
            summary = _strip_html(entry.get("summary") or entry.get("description") or "")

            # Old item we've never seen — record and skip without emitting.
            if published and published < cutoff:
                state.mark_seen(
                    guid, name, title, entry.get("link"),
                    published.isoformat(), 0,
                )
                continue

            score, matches = cfg.scorer.score(f"{title}\n{summary}")

            item = FeedItem(
                guid=guid,
                source=name,
                source_tags=list(tags),
                title=title,
                link=entry.get("link", "") or "",
                published=published,
                summary=summary,
                score=score,
                matched_keywords=matches,
            )
            new_items.append(item)

            state.mark_seen(
                guid, name, title, item.link,
                published.isoformat() if published else None,
                score,
            )

    return new_items

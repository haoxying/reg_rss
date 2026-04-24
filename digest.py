"""Markdown digest writer. Output is designed to be fed to Copilot."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .scanner import FeedItem


HEADER = """\
---
type: regulator-digest
generated: {timestamp}
item_count: {total}
relevant_count: {relevant}
---

# Regulator Feed Digest — {date}

{summary_line}

> **How to summarize:** open this file in VS Code and paste the prompt from
> `prompts/summarize-digest.md` into GitHub Copilot Chat. Alternatively,
> upload to SharePoint and ask M365 Copilot to summarize it for a CCR/PFE quant.

"""


def _truncate(s: str, limit: int = 600) -> str:
    s = s.strip()
    if len(s) <= limit:
        return s
    return s[:limit].rsplit(" ", 1)[0] + "…"


def _fmt_item(item: FeedItem) -> str:
    score_badge = f" **[score {item.score}]**" if item.score else ""
    kw_line = (
        f"- Matched: {', '.join(item.matched_keywords)}\n"
        if item.matched_keywords else ""
    )
    pub = item.published.strftime("%Y-%m-%d") if item.published else "—"
    tags = " ".join(f"`{t}`" for t in item.source_tags)
    link = item.link or "#"
    return (
        f"### [{item.title}]({link}){score_badge}\n"
        f"- Source: {item.source} {tags}\n"
        f"- Published: {pub}\n"
        f"{kw_line}"
        f"\n{_truncate(item.summary)}\n"
    )


def render(items: Iterable[FeedItem]) -> str:
    items = list(items)
    relevant = [i for i in items if i.relevant]
    other = [i for i in items if not i.relevant]

    now = datetime.now()
    if items:
        summary_line = (
            f"**{len(relevant)} relevant** out of **{len(items)} new** "
            f"items since last run."
        )
    else:
        summary_line = "No new items since last run."

    parts = [HEADER.format(
        timestamp=now.isoformat(timespec="seconds"),
        total=len(items),
        relevant=len(relevant),
        date=now.strftime("%Y-%m-%d"),
        summary_line=summary_line,
    )]

    if relevant:
        parts.append("## Relevant (flagged by keyword match)\n\n")
        # sort by score desc, then date desc
        relevant_sorted = sorted(
            relevant,
            key=lambda x: (x.score, x.published or datetime.min),
            reverse=True,
        )
        for item in relevant_sorted:
            parts.append(_fmt_item(item))
            parts.append("\n---\n\n")

    if other:
        by_source: dict[str, list[FeedItem]] = defaultdict(list)
        for item in other:
            by_source[item.source].append(item)
        parts.append("\n## Other new items (no keyword match)\n")
        for source in sorted(by_source):
            parts.append(f"\n### {source}\n\n")
            for item in by_source[source]:
                pub = item.published.strftime("%Y-%m-%d") if item.published else "—"
                link = item.link or "#"
                parts.append(f"- [{item.title}]({link}) — {pub}\n")

    return "".join(parts)


def write(items: Iterable[FeedItem], digest_dir: Path) -> Path:
    digest_dir.mkdir(parents=True, exist_ok=True)
    content = render(items)
    path = digest_dir / f"digest-{datetime.now().strftime('%Y-%m-%d')}.md"
    path.write_text(content, encoding="utf-8")
    return path

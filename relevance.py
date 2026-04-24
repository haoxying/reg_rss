"""Keyword-based relevance scoring.

Deliberately simple and explainable — any feed item that matches one or more
keywords accumulates weight. Items at or above `threshold` are flagged as
relevant in the digest. You can swap this out for embeddings or a local LLM
later; the public interface is just `score(text) -> (int, list[str])`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping


@dataclass
class Scorer:
    keywords: Mapping[str, int]
    threshold: int = 3

    _patterns: list[tuple[re.Pattern[str], int, str]] = field(
        init=False, repr=False, default_factory=list
    )

    def __post_init__(self) -> None:
        patterns: list[tuple[re.Pattern[str], int, str]] = []
        for kw, weight in self.keywords.items():
            # Use \b word boundaries only for clean alphanumeric tokens.
            # Multi-word terms and terms with punctuation (e.g. "SR 11-7",
            # "U.S. Bancorp") use substring matching to avoid regex surprises.
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", kw):
                pat = re.compile(rf"\b{re.escape(kw)}\b", re.IGNORECASE)
            else:
                pat = re.compile(re.escape(kw), re.IGNORECASE)
            patterns.append((pat, int(weight), kw))
        self._patterns = patterns

    def score(self, text: str) -> tuple[int, list[str]]:
        """Return (total_score, matched_keywords)."""
        if not text:
            return 0, []
        matched: list[str] = []
        total = 0
        for pat, weight, kw in self._patterns:
            if pat.search(text):
                matched.append(kw)
                total += weight
        return total, matched

    def is_relevant(self, text: str) -> tuple[bool, int, list[str]]:
        total, matches = self.score(text)
        return total >= self.threshold, total, matches

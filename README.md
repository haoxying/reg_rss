# regscan

A small Python tool that polls RSS feeds from the Fed, OCC, FDIC, BIS and
friends; flags items matching your domain keywords (CCR, PFE, SA-CCR, SR 11-7,
CCAR/DFAST, etc.); and emits a Markdown digest you feed to **GitHub Copilot
Chat** or **M365 Copilot** for summarization — no LLM API key required.

## Why this shape

You don't have an LLM API at work, but you do have Copilot. The pipeline keeps
those concerns cleanly separate:

1. **Python does the mechanical work** — fetch, dedupe, keyword-score, format.
   Deterministic, auditable, offline-ish. No secrets crossing the firewall.
2. **Copilot does the judgment work** — read the digest in VS Code (or
   SharePoint) and ask it to summarize, classify, draft updates, extract
   action items. No API key, no cost, already licensed.

The digest is plain Markdown with YAML frontmatter, so it also drops
straight into an Obsidian vault if you want it to live next to your
CCAR/DFAST regulatory KB.

## Install

```bash
pip install -r requirements.txt
```

## Run

```bash
python -m regscan --config sources.yaml -v
```

Output: `digests/digest-YYYY-MM-DD.md`.

First run respects `lookback_days` (default 14) so you don't get flooded with
months of old items. Subsequent runs only pull items you haven't seen before
(SQLite-backed dedup in `state.sqlite`).

## Schedule it

- **Mac (home):** cron
  ```
  0 8 * * 1-5  cd /path/to/regscan && /usr/bin/env python3 -m regscan --config sources.yaml
  ```
- **Windows (work PC):** Task Scheduler → Daily trigger → Action:
  `python.exe -m regscan --config sources.yaml` (set "Start in" to the
  project dir).

## Summarize with Copilot

### Option A — GitHub Copilot Chat in VS Code (home Mac or work PC)
1. Open `digests/digest-YYYY-MM-DD.md` in VS Code.
2. Open Copilot Chat. Attach the file: `#file:digest-YYYY-MM-DD.md`.
3. Paste the prompt from `prompts/summarize-digest.md`.

### Option B — GitHub Copilot **agent mode** (Cursor, or GH Copilot agent)
Point the agent at `digests/` and `prompts/summarize-digest.md` and let it
summarize each new digest as it's produced. The digest frontmatter
(`type: regulator-digest`) is there so an agent rule can target these files
unambiguously.

### Option C — M365 Copilot on work PC (grounded on SharePoint)
1. Have the scanner write to a folder synced with SharePoint (or copy the
   digest up manually).
2. In M365 Copilot: *"Summarize /Shared/RegDigests/digest-2026-04-22.md for
   a CCR/PFE quant, flagging anything that could change counterparty credit
   risk capital, PFE models, or SR 11-7 governance."*
3. Pair with ORACLE if that's where your CCR content lives — you can ask
   Copilot to cross-reference new digest items against existing ORACLE
   knowledge.

## Tuning

- **Add sources:** edit `sources.yaml`. Any valid RSS/Atom feed works;
  `feedparser` handles both. Set `enabled: false` on anything noisy.
- **Tune relevance:** edit `relevance.keywords` in `sources.yaml`. Weights
  are additive, case-insensitive; raise `threshold` if you get too many
  flags, lower it if too few.
- **Extend the scorer:** `regscan/relevance.py` is a single dataclass with a
  `score(text) -> (int, list[str])` method. Swap it for embeddings, a local
  Ollama model, or a cloud LLM later without touching the scanner.

## File map

```
regscan_project/
├── sources.yaml               # feeds + keywords config
├── requirements.txt
├── README.md
├── prompts/
│   └── summarize-digest.md    # paste into Copilot Chat
└── regscan/
    ├── __init__.py
    ├── __main__.py            # `python -m regscan`
    ├── scanner.py             # fetch + score + emit
    ├── relevance.py           # keyword scorer
    ├── state.py               # SQLite dedup
    └── digest.py              # markdown writer
```

## Known gotchas

- Fed and OCC feed URLs are verified against each regulator's own RSS index
  page. FDIC and BIS URLs are left `enabled: false` — verify in a browser
  once, then flip them on. (BIS in particular occasionally moves RSS paths.)
- The `lookback_days` filter only applies to items with a parseable
  published date. Items without one always pass through; this is deliberate.
- Work-PC firewalls sometimes block outbound to regulator domains. If so,
  run the scanner on your home Mac and sync the digests up to SharePoint
  for M365 Copilot.
- `feedparser` is lenient about malformed feeds (`bozo=True`). The scanner
  keeps going as long as at least one entry parsed; failures are logged
  but not fatal.

## Roadmap ideas (not implemented)

- Full-content fetch: some feeds give only a headline. Adding a second-stage
  `requests` fetch keyed on `link` would let the scorer see the full text
  and catch more matches. Easy win if precision matters.
- HTML-scrape fallback for sources without RSS (FRB enforcement action
  detail pages, etc.).
- Per-digest diff against the previous day so you can trivially track
  "what's new this week."
- Obsidian-vault-aware output mode that writes one note per item with
  wikilink cross-references into your existing CCAR/DFAST vault.

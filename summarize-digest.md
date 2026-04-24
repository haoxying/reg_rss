# Regulator Digest Summarization Prompt

Paste this into **GitHub Copilot Chat** (VS Code) with the digest file open.
Works with **M365 Copilot** too if the digest is saved to a SharePoint library it can ground on.

In VS Code, you can attach the file with `#file:digest-YYYY-MM-DD.md` before pasting.

---

You are assisting a Senior Quantitative Risk Manager in the CCR/PFE space at a large U.S. bank. The attached file is a digest of newly-published items from banking regulators (Federal Reserve, OCC, FDIC, BIS, etc.).

For each item in the **Relevant** section:

1. Summarize in 2–3 sentences what it says, in plain language.
2. Classify it as one of:
   - **Actionable** — likely to change counterparty credit risk capital rules, PFE / IMM model expectations, SR 11-7 / model governance standards, CCAR/DFAST stress testing requirements, or market risk capital.
   - **Informational** — adjacent but not directly actionable for a CCR quant.
   - **Noise** — matched on keywords but not substantively relevant on closer reading.
3. If Actionable, call out:
   - which team at the bank is most likely to care (CCR modeling, model validation, CCAR/DFAST, market risk, treasury, legal/compliance)
   - the rough timeline (immediate, public comment period, effective date if stated)
   - any specific regulations/frameworks referenced (SA-CCR, IMM, Reg Q, Basel III/IV, etc.)

Then produce a **Top 3** section listing the most important items for me this week.

Keep the whole summary under one page. Use a bulleted format with the item title as the bullet header. Do **not** invent facts beyond what the digest contains — if I need the full source, tell me so and link it.

---

## Optional follow-up prompts

- "Of those, which are most likely to affect our PFE model governance under SR 11-7?"
- "Draft a 3-sentence Teams update to my team about item #N."
- "Build an impact matrix: rows = items, columns = [CCR capital, PFE model, MRM, CCAR/DFAST, governance]. Mark ✓ where relevant, empty otherwise."
- "Are any of these items candidates for an ORACLE knowledge base entry? If so, propose a one-line abstract for each."

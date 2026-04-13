# Advisor Team Bot — Retrospective
**Date**: 2026-04-08
**Scope**: `advisor_team/` — Scout + Guardian agents + Telegram bot, end-to-end from design to live DB writes
**Facilitator**: Retro Facilitator Agent

---

## 1. Executive Summary

- **The full pipeline (Design → Review → Developer → Tester) worked**: one revision loop on design, one on implementation; all 13 AC passed before live testing began.
- **agno 2.5 broke most of the design assumptions**: `PostgresStorage`, `PostgresMemoryDb`, `agent_id=`, `storage=`, and `response_model=` with Ollama all failed at runtime — same class of issues as the prior Ollama retro, but not caught by the review gate.
- **`response_model=` with Ollama is a total failure mode**: it silences all LLM output. This was documented in the prior retro but not encoded into the design template or review checklist — the pattern recurred.
- **python-telegram-bot 22 removed `run_weekly`**: not caught in design or review; only found at runtime.
- **HTML parse mode is mandatory for any dynamic LLM text in Telegram**: Markdown parse mode is unsafe for model output and should never be used.
- **DB writes worked first time once the API fixes landed**: the underlying logic (psycopg async, schema, commit) was correct from the start.

---

## 2. What Worked Well

| Pattern | Why It Worked |
|:--------|:--------------|
| **Design → Review gate caught a real bug** | `Newspaper4kTools` doesn't exist — reviewer caught this before developer wrote code. One revision loop, then APPROVED. Saved an entire implementation/debug cycle. |
| **Tester caught 3 AC failures before live testing** | Syntax error in `bot.py`, missing domain context in drift detection, instruction-only budget enforcement — all found and fixed before bot was run. |
| **`shared.py` centralisation** | Single source for DB URL and connection factory. When `PostgresDb` API was found, one file change propagated everywhere. |
| **`_extract_json_str` / regex JSON parsing** | `raw[raw.find("{"):raw.rfind("}")+1]` handled Ollama's prose-prefixed and fenced JSON uniformly for both Scout and Guardian. No format-specific branching needed. |
| **Retry loop on 503 errors** | Guardian cloud model returns 503 under load. 3-attempt retry with 5s sleep absorbed transient failures without surfacing them to the user. |
| **`PSYCOPG_URL` stripping `+psycopg` prefix** | SQLAlchemy-style DSN is incompatible with raw psycopg. Single derivation at module load; all 9+ connect calls used the derived constant. No per-call URL manipulation. |
| **HTML parse mode + `_he()` escaping** | Once switched, all dynamic LLM text from both Scout and Guardian rendered safely regardless of model output content. Blanket `_he()` on every interpolated value is a 1-line-per-field cost that eliminates an entire failure class. |
| **DB schema pre-applied before bot run** | `apply_schema.py` hit first. Tables existed when bot tried to write. No deferred schema errors during live testing. |

---

## 3. Gotchas & Anti-Patterns

| Issue | Root Cause | Fix Applied | Prevention |
|:------|:-----------|:------------|:-----------|
| **`response_model=` silences Ollama entirely** | Agno structured output uses OpenAI function-calling format; Ollama cloud models return no `.content` | Removed `response_model=` from all agents; added JSON-only instructions + regex + manual `model_validate` | Add to design template: "Do not use `response_model=` with Ollama — use JSON instructions + `_extract_json_str`". Add to review checklist. |
| **`PostgresStorage` / `PostgresMemoryDb` removed in agno 2.5** | agno 2.5 consolidated to `PostgresDb` only | Replaced both with `PostgresDb`; updated `make_storage()` | Reviewer must query `mcp:agno-docs` for storage API before approving any plan that uses Postgres persistence. |
| **`storage=` kwarg removed, replaced by `db=`** | Same agno 2.5 API break | Renamed in all Agent constructors | Same — agno API must be verified at review time, not assumed. |
| **`agent_id=` kwarg removed, replaced by `id=`** | agno 2.5 API break | Renamed in all Agent constructors | Same — verify every constructor kwarg via docs before use. |
| **`temperature` kwarg on Ollama model** | Ollama wraps model params in `options={}` dict | `Ollama(id=..., options={"temperature": 0.3})` | Add to Ollama agent template: use `options={}` for all model parameters. |
| **`response_model=` on Guardian also silences output** | Same as Scout — same root cause recurred | Same fix | The pattern recurred because it wasn't caught at design/review. Must be a review gate item. |
| **`run_weekly` removed from python-telegram-bot v21+** | API change — not checked in design | Replaced with `run_daily(days=(6,))` | Reviewer should check PTB version compatibility for all job scheduler calls. |
| **Markdown parse mode fails on LLM output** | LLM text contains `*`, `_`, `[`, `)` — all Telegram Markdown specials | Switched all messages to `parse_mode="HTML"` + `_he()` on dynamic content | Default to HTML for any message containing model-generated text. Never use Markdown for dynamic content. |
| **`context` parameter missing from callback** | `assess_and_send_opportunity` was defined without the PTB `ContextTypes.DEFAULT_TYPE` param | Added param; updated call site | Callback signatures must include `(update, context)` — standard PTB pattern should be in agent template. |
| **`postgresql+psycopg://` prefix rejected by psycopg** | SQLAlchemy-style prefix is not valid for direct psycopg connections | Derived `PSYCOPG_URL` by stripping `+psycopg`; used everywhere | Document: raw psycopg requires plain `postgresql://`. Derive at module load, never inline. |
| **Weekly review still used `response_model=` after Scout fix** | Fix applied to Scout but not propagated to Guardian weekly review path | Same JSON parsing pattern applied | When fixing a pattern in one agent, immediately search all files for the same pattern. |

---

## 4. Pipeline Gate Analysis

| Gate | Caught in Review? | Caught in Test? | Caught at Runtime? | Notes |
|:-----|:-----------------|:----------------|:-------------------|:------|
| `Newspaper4kTools` doesn't exist | ✅ Yes | — | — | Gate working as intended |
| `response_model=` Ollama failure | ❌ No | ❌ No | ✅ Runtime | High-impact; known from prior retro; not in checklist |
| `PostgresStorage` removed | ❌ No | ❌ No | ✅ Runtime | agno docs not queried at review time |
| `storage=` / `agent_id=` kwarg errors | ❌ No | ❌ No | ✅ Runtime | Same root cause — agno API unverified |
| `run_weekly` removed | ❌ No | ❌ No | ✅ Runtime | PTB version not checked |
| Markdown parse mode breaks | ❌ No | ❌ No | ✅ Runtime | Not testable without live Telegram |
| DB writes correct | — | ❌ Partial* | ✅ Runtime | *Tester couldn't run live; logic was correct |

**Finding**: 5 of 7 bugs were runtime-only. All 5 were third-party API compatibility issues. The design/review gate is catching design-level errors (wrong tool names) but not API compatibility errors.

---

## 5. Recommendations

### R1 — Add Ollama constraint to review checklist (HIGH)
Every plan using Ollama must show `response_model=` is absent. Reviewer must reject any plan that uses it. This was in the prior retro but not encoded.

### R2 — Reviewer must query agno docs for every API (HIGH)
`mcp:agno-docs` calls are specified in the mode instructions but weren't being made for storage and Agent constructor params. Add explicit checklist items: "verified `Agent()` kwargs", "verified storage API", "verified model wrapper API".

### R3 — Ollama agent snippet in design template (MEDIUM)
Standard Ollama agent block:
```python
Ollama(id="model-name", options={"temperature": 0.3})
Agent(id="...", db=make_storage(), tools=[...])  # no response_model
```
Include JSON-only instruction pattern as standard boilerplate.

### R4 — Telegram HTML rule (MEDIUM)
Any bot that sends model output must default to `parse_mode="HTML"` with `_he()` on all interpolated values. Add to design template for any Telegram integration.

### R5 — Cross-file fix propagation check (LOW)
When a bug pattern is fixed in one file, grep the whole codebase for the same pattern before closing the fix. The `response_model=` bug was fixed in Scout but missed in Guardian's weekly review path.

### R6 — PTB version compatibility check in reviewer checklist (LOW)
For any python-telegram-bot usage, reviewer should verify job scheduler and handler API against the installed version. `run_weekly` → `run_daily(days=(...))` is a known breaking change in v21+.

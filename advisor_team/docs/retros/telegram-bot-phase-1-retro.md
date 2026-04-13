# Retro — Telegram Bot Phase 1 Implementation

**Date**: 2026-04-08  
**Scope**: Design → implementation → live testing of `scout.py`, `guardian.py`, `bot.py`  
**Status at retro**: Bot running live; Phase 1 acceptance criteria all passing; 2 post-launch bugs caught and fixed

---

## What Went Well

| Area | Detail |
|------|--------|
| Design review discipline | Two-pass design review caught real issues before a line of code was written (invalid `Newspaper4kTools()`, wrong `storage=` pattern) — saved runtime debugging |
| Separation of concerns | `scout.py` and `guardian.py` have no psycopg imports; all DB writes isolated to `bot.py` — this held under live testing |
| Schema design | `opportunities`, `priorities`, `focus_assessments` tables with status enums and audit timestamps survived Phase 1 without changes |
| Budget enforcement | `scout_call_log` counter caught in review before launch; well-implemented and working |
| Human approval gate | Telegram inline-button flow (Approve / Reject / Park) worked correctly from first live run |
| Test report coverage | 13 acceptance criteria, all statically verified before runtime — no surprises on core agent behaviour |

---

## What Went Wrong

| # | Issue | Root Cause | Impact |
|---|-------|-----------|--------|
| B1 | `Database error: missing "=" after "postgresql+psycopg://"` on priority approval | New `insert_priority()` function used `DB_URL` (SQLAlchemy format) instead of `PSYCOPG_URL` (psycopg native format) — pattern already established in file but not followed | User saw error in Telegram; required a code fix and bot restart |
| B2 | `bot.py` imported `Application, CommandHandler, CallbackQueryHandler` — `ConversationHandler` and `MessageHandler` not in original import | Imports not updated when new handlers were added | Would have caused `NameError` at startup if not caught before restart |
| B3 | Telegram command `/new-priority` is invalid | Telegram bot commands cannot contain hyphens; only alphanumeric + underscore | Command renamed to `/newpriority` — minor UX friction, not a blocker |

---

## Root Cause Analysis — B1 (URL Format Bug)

The file had a clear, named conversion pattern on line 33:
```python
PSYCOPG_URL = DB_URL.replace("postgresql+psycopg://", "postgresql://", 1)
```
Every pre-existing DB function used `PSYCOPG_URL`. The new `insert_priority()` was added in a separate edit pass and used `DB_URL` by mistake. The test report did not include a criterion validating the URL constant used in each DB function — only that DB writes were isolated to `bot.py`.

---

## Recommendations

### R1 — Add a URL-constant lint rule to the test checklist
**Problem**: B1 was a one-word typo (`DB_URL` vs `PSYCOPG_URL`) that no test criterion checked for.  
**Fix**: Add a standard acceptance criterion to any bot.py change that adds a DB function:  
> *All `psycopg.AsyncConnection.connect()` calls use `PSYCOPG_URL`, not `DB_URL`*

### R2 — Centralise DB connection so the wrong constant is structurally impossible
**Problem**: Having two URL constants (`DB_URL`, `PSYCOPG_URL`) in the same file creates a class of always-possible mistakes.  
**Fix**: Add a single `get_db_connection()` async helper to `shared.py` that returns a psycopg connection using the correct URL. All bot DB functions call the helper, not a raw constant. Eliminates the bug class entirely.

```python
# shared.py addition
import psycopg

async def get_db_connection():
    """Return a psycopg AsyncConnection using the correct URL format."""
    psycopg_url = DB_URL.replace("postgresql+psycopg://", "postgresql://", 1)
    return await psycopg.AsyncConnection.connect(psycopg_url)
```

### R3 — Validate Telegram command name constraints before implementation
**Problem**: Telegram commands must match `[a-z0-9_]+`; `/new-priority` was designed before this was checked.  
**Fix**: Add a one-line constraint note to the agent-specs template and phase plan template:  
> *Telegram command names: lowercase alphanumeric + underscore only. No hyphens.*

### R4 — Verify full import list when adding new handler types
**Problem**: `ConversationHandler` and `MessageHandler` were added to bot.py without updating the import block, risking a `NameError` at startup.  
**Fix**: Make import verification an explicit step in the implementation checklist — after adding a new handler class, grep the import block to confirm it's present before declaring done.

### R5 — Live smoke test protocol after any bot.py change
**Problem**: B1 only surfaced when the user triggered the approval button in live Telegram. A 60-second smoke test would have caught it before the user saw the error.  
**Fix**: Define a minimal live smoke test sequence to run after any bot.py restart:
1. `/start` → confirms bot responds and lists correct commands
2. `/priorities` → confirms DB read works
3. `/newpriority` → complete the flow through to confirmation button → confirms DB write works
4. `/scout` → skip or cancel → confirms no crash

---

## Pattern to Carry Forward into Phase 2

| Pattern | Detail |
|---------|--------|
| Two-pass design review | Keep — caught breaking issues before code was written |
| Centralise DB connection (R2) | Implement in `shared.py` before Phase 2 agents are built |
| Import verification step | Add to implementation checklist |
| Smoke test protocol (R5) | Run after every bot.py restart |
| Telegram command name constraints (R3) | Note in agent-specs template |

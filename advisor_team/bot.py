# Telegram Bot Handler — Phase 1
# Plan: advisor_team/docs/phase-plans/phase-1.md
# Created: 2026-04-07

from dotenv import load_dotenv

load_dotenv()  # reads variables from a .env file and sets them in os.environ

import os
import asyncio
from datetime import datetime, timedelta, timezone
from html import escape as _he
from urllib.parse import urlparse, urlunparse, parse_qs
from uuid import uuid4
import psycopg
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

import sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from shared import DB_URL, SCOUT_DAILY_BUDGET

# psycopg needs a plain postgresql:// URL, not the SQLAlchemy postgresql+psycopg:// form
PSYCOPG_URL = DB_URL.replace("postgresql+psycopg://", "postgresql://", 1)
from scout import scout, get_scout_instructions, OpportunityCard
from guardian import (
    guardian,
    get_guardian_instructions_opportunity_gate,
    get_guardian_instructions_weekly_review,
    FocusAssessment,
)


# Environment variables
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
USER_ID = "default"


def strip_utm_params(url: str) -> str:
    """Strip UTM parameters from URL."""
    if not url:
        return url
    parsed = urlparse(url)
    query_params = parse_qs(parsed.query)
    # Remove UTM parameters
    clean_params = {k: v for k, v in query_params.items() if not k.startswith("utm_")}
    # Reconstruct query string
    clean_query = "&".join([f"{k}={v[0]}" for k, v in clean_params.items()])
    return urlunparse(parsed._replace(query=clean_query))


async def get_priorities() -> list[dict]:
    """Fetch active priorities from database."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT id, title, description, rank, status
                FROM priorities
                WHERE user_id = %s AND status = 'active'
                ORDER BY rank ASC
                """,
                (USER_ID,),
            )
            rows = await cur.fetchall()
            return [
                {
                    "id": str(row[0]),
                    "title": row[1],
                    "description": row[2],
                    "rank": row[3],
                    "status": row[4],
                }
                for row in rows
            ]


async def get_existing_urls() -> set[str]:
    """Fetch existing opportunity URLs for deduplication."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT source_url FROM opportunities
                WHERE user_id = %s AND source_url IS NOT NULL
                """,
                (USER_ID,),
            )
            rows = await cur.fetchall()
            return {row[0] for row in rows}


async def get_recent_approvals(days: int = 30) -> list[dict]:
    """Fetch recent approved opportunities."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            cutoff = datetime.now(timezone.utc) - timedelta(days=days)
            await cur.execute(
                """
                SELECT id, title, description, approved_at
                FROM opportunities
                WHERE user_id = %s AND status = 'approved' AND approved_at >= %s
                ORDER BY approved_at DESC
                """,
                (USER_ID, cutoff),
            )
            rows = await cur.fetchall()
            return [
                {
                    "id": str(row[0]),
                    "title": row[1],
                    "description": row[2],
                    "approved_at": row[3].isoformat() if row[3] else None,
                }
                for row in rows
            ]


async def get_past_drift(days: int = 30) -> list[dict]:
    """Fetch past drift assessments."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            cutoff = datetime.now(timezone.utc) - timedelta(days=days)
            await cur.execute(
                """
                SELECT assessment_date, drift_detected, drift_details
                FROM focus_assessments
                WHERE user_id = %s AND drift_detected = TRUE AND created_at >= %s
                ORDER BY assessment_date DESC
                """,
                (USER_ID, cutoff),
            )
            rows = await cur.fetchall()
            return [
                {
                    "assessment_date": row[0].isoformat() if row[0] else None,
                    "drift_detected": row[1],
                    "drift_details": row[2],
                }
                for row in rows
            ]


async def insert_opportunity(card: OpportunityCard, status: str) -> str:
    """Insert opportunity into database. Returns opportunity_id."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            opp_id = str(uuid4())
            now = datetime.now(timezone.utc)
            await cur.execute(
                """
                INSERT INTO opportunities (
                    id, user_id, title, description, signal_strength,
                    time_to_mainstream_estimate, market_size_potential, key_players,
                    strategic_fit_score, source_url, discovered_at, status,
                    approved_at, approved_by, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    opp_id,
                    USER_ID,
                    card.title,
                    card.description,
                    card.signal_strength,
                    card.time_to_mainstream_estimate,
                    card.market_size_potential,
                    card.key_players,
                    card.strategic_fit_score,
                    card.source_url,
                    now,
                    status,
                    now if status == "approved" else None,
                    USER_ID if status == "approved" else None,
                    now,
                    now,
                ),
            )
            await conn.commit()
            return opp_id


async def insert_focus_assessment(
    assessment: FocusAssessment, opportunity_id: str | None = None
):
    """Insert focus assessment into database."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            assessment_id = str(uuid4())
            now = datetime.now(timezone.utc)
            await cur.execute(
                """
                INSERT INTO focus_assessments (
                    id, user_id, assessment_date, assessment_type, opportunity_id,
                    drift_detected, current_load_assessment, socratic_questions,
                    recommendation, strategic_fit_score, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    assessment_id,
                    USER_ID,
                    now.date(),
                    assessment.assessment_type,
                    opportunity_id,
                    assessment.drift_detected,
                    assessment.current_load_assessment,
                    assessment.socratic_questions,
                    assessment.recommendation,
                    assessment.strategic_fit_score,
                    now,
                ),
            )
            await conn.commit()


async def insert_idea_backlog(card: OpportunityCard, assessment: FocusAssessment):
    """Insert idea into backlog (parked)."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            idea_id = str(uuid4())
            now = datetime.now(timezone.utc)
            await cur.execute(
                """
                INSERT INTO idea_backlog (
                    id, user_id, title, description, source_url, signal_strength,
                    guardian_questions, parked_at, status, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    idea_id,
                    USER_ID,
                    card.title,
                    card.description,
                    card.source_url,
                    card.signal_strength,
                    assessment.socratic_questions,
                    now,
                    "parked",
                    now,
                    now,
                ),
            )
            await conn.commit()


async def insert_priority(title: str, description: str | None, rank: int):
    """Insert a new priority into the database."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            now = datetime.now(timezone.utc)
            await cur.execute(
                """
                INSERT INTO priorities (id, user_id, title, description, rank, status, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, 'active', %s, %s)
                """,
                (str(uuid4()), USER_ID, title, description, rank, now, now),
            )
            await conn.commit()


# ── Conversation states ────────────────────────────────────────────────────────
PRIORITY_TITLE, PRIORITY_DESCRIPTION, PRIORITY_RANK = range(3)


async def list_priorities_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all active priorities."""
    priorities = await get_priorities()
    if not priorities:
        await update.message.reply_text(
            "No active priorities yet. Use /newpriority to add one."
        )
        return
    lines = []
    for p in priorities:
        line = f"*{p['rank']}.* {p['title']}"
        if p["description"]:
            line += f"\n   _{p['description']}_"
        lines.append(line)
    await update.message.reply_text(
        "📋 *Active Priorities*\n\n" + "\n\n".join(lines),
        parse_mode="Markdown",
    )


async def new_priority_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start the guided new-priority flow."""
    priorities = await get_priorities()
    if priorities:
        existing = "\n".join([f"  {p['rank']}. {p['title']}" for p in priorities])
        intro = f"📋 *Your current priorities:*\n{existing}\n\n"
    else:
        intro = "You have no active priorities yet.\n\n"
    await update.message.reply_text(
        intro + "*Step 1 of 3 — Title*\n\nWhat is the name of this priority?\n\n"
        "_Example: 'Launch AI Foundations Course'_\n\n"
        "Send /cancel at any time to stop.",
        parse_mode="Markdown",
    )
    return PRIORITY_TITLE


async def priority_title_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Receive priority title, ask for description."""
    context.user_data["new_priority"] = {"title": update.message.text.strip()}
    await update.message.reply_text(
        "*Step 2 of 3 — Description*\n\n"
        "Describe this priority. What does pursuing it mean in practice? "
        "What would success look like?\n\n"
        "_Send /skip to leave this blank._",
        parse_mode="Markdown",
    )
    return PRIORITY_DESCRIPTION


async def priority_description_received(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    """Receive description, ask for rank."""
    text = update.message.text.strip()
    context.user_data["new_priority"]["description"] = (
        None if text.lower() == "/skip" else text
    )
    priorities = await get_priorities()
    if priorities:
        existing = "\n".join([f"  {p['rank']}. {p['title']}" for p in priorities])
        rank_hint = (
            f"*Your current priorities:*\n{existing}\n\n"
            f"Enter a rank number (1 = most important). "
            f"Existing items will not be re-ranked automatically."
        )
    else:
        rank_hint = "This will be your first priority. Enter *1*."
    await update.message.reply_text(
        f"*Step 3 of 3 — Rank*\n\n{rank_hint}",
        parse_mode="Markdown",
    )
    return PRIORITY_RANK


async def priority_rank_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Receive rank, show confirmation with Approve/Cancel buttons."""
    try:
        rank = int(update.message.text.strip())
    except ValueError:
        await update.message.reply_text("Please enter a whole number (e.g. 1, 2, 3).")
        return PRIORITY_RANK

    p = context.user_data["new_priority"]
    p["rank"] = rank

    desc_line = f"\n*Description*: {p['description']}" if p.get("description") else ""
    summary = (
        f"📋 *New Priority — Confirm*\n\n"
        f"*Title*: {p['title']}{desc_line}\n"
        f"*Rank*: {rank}\n"
        f"*Status*: active"
    )
    keyboard = [
        [
            InlineKeyboardButton("✅ Add Priority", callback_data="priority_confirm"),
            InlineKeyboardButton("❌ Cancel", callback_data="priority_cancel"),
        ]
    ]
    await update.message.reply_text(
        summary,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )
    return ConversationHandler.END


async def new_priority_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /cancel during the new-priority conversation."""
    context.user_data.pop("new_priority", None)
    await update.message.reply_text("❌ Priority creation cancelled.")
    return ConversationHandler.END


async def get_scout_call_count_today() -> int:
    """Get today's Exa call count for Scout."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            today = datetime.now(timezone.utc).date()
            await cur.execute(
                """
                SELECT COALESCE(SUM(call_count), 0)
                FROM scout_call_log
                WHERE user_id = %s AND call_date = %s
                """,
                (USER_ID, today),
            )
            row = await cur.fetchone()
            return int(row[0]) if row else 0


async def increment_scout_call_count(count: int):
    """Increment today's Exa call count for Scout."""
    async with await psycopg.AsyncConnection.connect(PSYCOPG_URL) as conn:
        async with conn.cursor() as cur:
            today = datetime.now(timezone.utc).date()
            await cur.execute(
                """
                INSERT INTO scout_call_log (id, user_id, call_date, call_count, created_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (user_id, call_date) 
                DO UPDATE SET call_count = scout_call_log.call_count + EXCLUDED.call_count
                """,
                (str(uuid4()), USER_ID, today, count, datetime.now(timezone.utc)),
            )
            await conn.commit()


async def scout_run(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Trigger a Scout run manually."""
    await update.message.reply_text("🔍 Starting Scout run...")

    # Budget enforcement: Check remaining calls
    current_count = await get_scout_call_count_today()
    remaining = SCOUT_DAILY_BUDGET - current_count

    if remaining <= 0:
        await update.message.reply_text(
            f"⚠️ Daily Scout budget exhausted ({current_count}/{SCOUT_DAILY_BUDGET} calls used).\n"
            f"Budget resets tomorrow."
        )
        return

    await update.message.reply_text(
        f"📊 Budget: {remaining}/{SCOUT_DAILY_BUDGET} calls remaining today"
    )

    # Fetch priorities and existing URLs
    priorities = await get_priorities()
    print(f"[Scout] Loaded {len(priorities)} priorities from DB")
    existing_urls = await get_existing_urls()
    print(f"[Scout] {len(existing_urls)} existing URLs loaded for dedup")

    # Generate Scout instructions with runtime priorities
    instructions = get_scout_instructions(priorities, remaining)  # Use remaining budget

    # Add deduplication instruction
    if existing_urls:
        existing_urls_text = "\n".join([f"- {url}" for url in list(existing_urls)[:20]])
        instructions += f"\n\nEXISTING URLS (skip these):\n{existing_urls_text}"

    # Run Scout — no response_model forcing (Ollama silences output when forced)
    print("[Scout] Calling LLM — this may take several minutes...")
    try:
        scout_response = scout.run(instructions, stream=False)
        print(f"[Scout] LLM returned. Response type: {type(scout_response)}")

        # Extract opportunity cards
        import json as _json, re as _re

        if isinstance(scout_response, list):
            cards = scout_response
        else:
            raw = getattr(scout_response, "content", None)
            print(f"[Scout] .content type: {type(raw)}")
            print(f"[Scout] .content full value:\n{raw}")
            cards = []
            if isinstance(raw, list):
                cards = raw
            elif isinstance(raw, str) and raw.strip():
                # Extract JSON array — works whether model wraps it in ```json or not
                json_str = raw.strip()
                # Strip markdown code fences if present
                match = _re.search(
                    r"```(?:json)?\s*(\[.*?\])\s*```", json_str, _re.DOTALL
                )
                if match:
                    json_str = match.group(1)
                else:
                    # Find the outermost [...] array
                    start = json_str.find("[")
                    end = json_str.rfind("]")
                    if start != -1 and end != -1:
                        json_str = json_str[start : end + 1]
                try:
                    parsed = _json.loads(json_str)
                    if isinstance(parsed, list):
                        cards = [OpportunityCard(**item) for item in parsed]
                        print(f"[Scout] Parsed {len(cards)} cards from JSON")
                    elif isinstance(parsed, dict) and "opportunities" in parsed:
                        cards = [
                            OpportunityCard(**item) for item in parsed["opportunities"]
                        ]
                        print(f"[Scout] Parsed {len(cards)} cards from JSON dict")
                    else:
                        print(f"[Scout] Unexpected JSON shape: {type(parsed)}")
                except Exception as parse_err:
                    print(
                        f"[Scout] JSON parse failed: {parse_err}\nRaw: {json_str[:300]}"
                    )
            else:
                print("[Scout] content was empty")

        print(f"[Scout] Extracted {len(cards)} opportunity cards")
        if not cards:
            await update.message.reply_text("ℹ️ No opportunities found in this scan.")
            return

        # Process each opportunity card
        for i, card in enumerate(cards[:5]):  # Max 5 per run
            print(f"[Scout] Processing card {i+1}: {card.title!r}")
            # Check deduplication
            clean_url = strip_utm_params(card.source_url) if card.source_url else None
            if clean_url and clean_url in existing_urls:
                print(f"[Scout] Skipping duplicate URL: {clean_url}")
                continue  # Skip duplicate

            # Update URL to cleaned version
            if clean_url:
                card.source_url = clean_url

            # Run Guardian assessment
            await assess_and_send_opportunity(update, context, card, priorities)

        # Increment call counter (estimate 3-5 calls per run)
        estimated_calls = min(len(cards) + 2, remaining)  # Conservative estimate
        await increment_scout_call_count(estimated_calls)

        await update.message.reply_text(
            f"✅ Scout run complete. Processed {len(cards)} opportunities.\n"
            f"📊 Estimated {estimated_calls} calls used."
        )

    except Exception as e:
        await update.message.reply_text(f"❌ Scout run failed: {str(e)}")


async def assess_and_send_opportunity(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    card: OpportunityCard,
    priorities: list[dict],
):
    """Assess opportunity with Guardian and send to Telegram."""
    # Fetch Guardian context
    recent_approvals = await get_recent_approvals(days=30)
    past_drift = await get_past_drift(days=30)

    # Generate Guardian instructions
    guardian_instructions = get_guardian_instructions_opportunity_gate(
        priorities, recent_approvals, past_drift
    )

    # Add opportunity card to instructions
    guardian_instructions += (
        f"\n\nOPPORTUNITY TO ASSESS:\n{card.model_dump_json(indent=2)}"
    )

    # Run Guardian
    print(f"[Guardian] Assessing: {card.title!r}")
    try:
        import json as _json, re as _re, asyncio as _asyncio

        # Retry up to 2 times on transient errors (e.g. 503)
        assessment_response = None
        for attempt in range(3):
            try:
                assessment_response = guardian.run(guardian_instructions, stream=False)
                break
            except Exception as run_err:
                if attempt < 2:
                    print(
                        f"[Guardian] Attempt {attempt+1} failed: {run_err} — retrying in 5s"
                    )
                    await _asyncio.sleep(5)
                else:
                    raise

        raw = getattr(assessment_response, "content", None)
        print(f"[Guardian] Raw response:\n{raw}")

        # Extract JSON object from response
        assessment = None
        # Only attempt parse if response looks like JSON (not an HTTP error string)
        if isinstance(raw, str) and raw.strip() and ("{" in raw or "```" in raw):
            json_str = raw.strip()
            match = _re.search(r"```(?:json)?\s*(\{.*?\})\s*```", json_str, _re.DOTALL)
            if match:
                json_str = match.group(1)
            else:
                start = json_str.find("{")
                end = json_str.rfind("}")
                if start != -1 and end != -1:
                    json_str = json_str[start : end + 1]
            try:
                parsed = _json.loads(json_str)
                assessment = FocusAssessment(**parsed)
                print(
                    f"[Guardian] Assessment complete. Recommendation: {assessment.recommendation}"
                )
            except Exception as parse_err:
                print(
                    f"[Guardian] JSON parse failed: {parse_err}\nRaw: {json_str[:300]}"
                )

        if assessment is None:
            await update.message.reply_text(
                f"⚠️ Guardian failed to parse assessment for: {card.title}"
            )
            return

        # Prepare message (HTML — escapes special chars in dynamic content)
        questions_text = "\n".join(
            [f"• {_he(q)}" for q in assessment.socratic_questions]
        )

        message = (
            f"<b>🔍 New Opportunity</b>\n\n"
            f"<b>{_he(card.title)}</b>\n"
            f"{_he(card.description)}\n\n"
            f"<b>Signal</b>: {_he(card.signal_strength)} | <b>Fit Score</b>: {card.strategic_fit_score}/10\n"
            f"<b>Source</b>: {_he(card.source_url or 'N/A')}\n\n"
            f"———\n"
            f"<b>🤔 Guardian Assessment</b>\n\n"
            f"<b>Load</b>: {_he(assessment.current_load_assessment)} | <b>Drift</b>: {'⚠️ Yes' if assessment.drift_detected else '✅ No'}\n"
            f"<b>Recommendation</b>: {_he(assessment.recommendation)}\n\n"
            f"<b>Questions to consider:</b>\n{questions_text}\n\n"
            f"<b>Reasoning</b>: {_he(assessment.reasoning[:300])}..."
        )

        # Create buttons with callback data containing card and assessment
        callback_data_prefix = str(uuid4())[:8]
        context.application.bot_data[callback_data_prefix] = {
            "card": card.model_dump(),
            "assessment": assessment.model_dump(),
        }

        keyboard = [
            [
                InlineKeyboardButton(
                    "✅ Approve", callback_data=f"approve_{callback_data_prefix}"
                ),
                InlineKeyboardButton(
                    "❌ Reject", callback_data=f"reject_{callback_data_prefix}"
                ),
                InlineKeyboardButton(
                    "📦 Park", callback_data=f"park_{callback_data_prefix}"
                ),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            text=message, reply_markup=reply_markup, parse_mode="HTML"
        )

    except Exception as e:
        await update.message.reply_text(f"❌ Guardian assessment failed: {str(e)}")


async def weekly_review(context: ContextTypes.DEFAULT_TYPE):
    """Sunday weekly review (scheduled job)."""
    priorities = await get_priorities()
    recent_approvals = await get_recent_approvals(days=7)

    instructions = get_guardian_instructions_weekly_review(priorities, recent_approvals)

    # Run Guardian weekly review
    try:
        import json as _json2, re as _re2

        review_response = guardian.run(instructions, stream=False)
        raw_review = getattr(review_response, "content", None)
        assessment = None
        if (
            isinstance(raw_review, str)
            and raw_review.strip()
            and ("{" in raw_review or "```" in raw_review)
        ):
            js = raw_review.strip()
            m = _re2.search(r"```(?:json)?\s*(\{.*?\})\s*```", js, _re2.DOTALL)
            if m:
                js = m.group(1)
            else:
                s, e = js.find("{"), js.rfind("}")
                if s != -1 and e != -1:
                    js = js[s : e + 1]
            try:
                assessment = FocusAssessment(**_json2.loads(js))
            except Exception as pe:
                print(f"[Guardian weekly] parse failed: {pe}")
        if assessment is None:
            await context.bot.send_message(
                chat_id=TELEGRAM_CHAT_ID,
                text="⚠️ Weekly review failed to parse Guardian response.",
            )
            return

        # Format message (HTML)
        questions_text = "\n".join(
            [f"• {_he(q)}" for q in assessment.socratic_questions]
        )

        message = (
            f"<b>📊 Weekly Focus Review</b>\n\n"
            f"<b>Drift Detected</b>: {'⚠️ Yes' if assessment.drift_detected else '✅ No'}\n"
            f"<b>Attention Load</b>: {_he(assessment.current_load_assessment)}\n"
            f"<b>Strategic Coherence</b>: {assessment.strategic_fit_score}/10\n\n"
            f"<b>Questions for reflection:</b>\n{questions_text}\n\n"
            f"<b>Analysis</b>: {_he(assessment.reasoning[:500])}..."
        )

        # Create acknowledgment button with assessment data
        callback_id = str(uuid4())[:8]
        context.application.bot_data[callback_id] = {
            "assessment": assessment.model_dump(),
            "type": "weekly_review",
        }

        keyboard = [
            [InlineKeyboardButton("👍 Noted", callback_data=f"weekly_{callback_id}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await context.bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text=message,
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
    except Exception as e:
        await context.bot.send_message(
            chat_id=TELEGRAM_CHAT_ID, text=f"❌ Weekly review failed: {str(e)}"
        )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button presses."""
    query = update.callback_query
    await query.answer()

    data = query.data

    # Handle new-priority confirmation
    if data in ("priority_confirm", "priority_cancel"):
        if data == "priority_cancel":
            context.user_data.pop("new_priority", None)
            await query.edit_message_text("❌ Priority creation cancelled.")
            return
        p = context.user_data.get("new_priority")
        if not p:
            await query.edit_message_text(
                "❌ Session expired. Please run /newpriority again."
            )
            return
        try:
            await insert_priority(p["title"], p.get("description"), p["rank"])
            context.user_data.pop("new_priority", None)
            await query.edit_message_text(
                f"✅ *Priority added*: {p['title']} (Rank {p['rank']})",
                parse_mode="Markdown",
            )
        except Exception as e:
            await query.edit_message_text(f"❌ Database error: {str(e)}")
        return

    # Handle weekly review acknowledgment
    if data.startswith("weekly_"):
        callback_id = data.replace("weekly_", "")
        bot_data = context.application.bot_data.get(callback_id)
        if bot_data and bot_data.get("type") == "weekly_review":
            assessment_data = bot_data["assessment"]
            assessment = FocusAssessment(**assessment_data)
            # Insert weekly review assessment to DB
            await insert_focus_assessment(assessment, opportunity_id=None)
            del context.application.bot_data[callback_id]
        await query.edit_message_text(text="✅ Weekly review acknowledged.")
        return

    # Parse action and callback_id for opportunity buttons
    parts = data.split("_", 1)
    if len(parts) != 2:
        await query.edit_message_text(text=f"❌ Invalid callback data: {data}")
        return

    action, callback_id = parts

    # Retrieve stored card and assessment
    bot_data = context.application.bot_data.get(callback_id)
    if not bot_data:
        await query.edit_message_text(
            text="❌ Session expired. Please run /scout again."
        )
        return

    card_data = bot_data["card"]
    assessment_data = bot_data["assessment"]

    # Reconstruct objects
    card = OpportunityCard(**card_data)
    assessment = FocusAssessment(**assessment_data)

    try:
        if action == "approve":
            # Insert opportunity as approved
            opp_id = await insert_opportunity(card, status="approved")
            # Insert focus assessment
            assessment.opportunity_id = opp_id
            await insert_focus_assessment(assessment, opportunity_id=opp_id)
            await query.edit_message_text(
                text=f"✅ <b>Approved</b>: {_he(card.title)}\n\nOpportunity added to your active opportunities.",
                parse_mode="HTML",
            )

        elif action == "reject":
            # Insert opportunity as rejected
            opp_id = await insert_opportunity(card, status="rejected")
            # Insert focus assessment
            assessment.opportunity_id = opp_id
            await insert_focus_assessment(assessment, opportunity_id=opp_id)
            await query.edit_message_text(
                text=f"❌ <b>Rejected</b>: {_he(card.title)}\n\nOpportunity recorded as rejected.",
                parse_mode="HTML",
            )

        elif action == "park":
            # Insert into idea backlog
            await insert_idea_backlog(card, assessment)
            await query.edit_message_text(
                text=f"📦 <b>Parked</b>: {_he(card.title)}\n\nIdea saved to backlog for future review.",
                parse_mode="HTML",
            )

        else:
            await query.edit_message_text(text=f"❌ Unknown action: {action}")

        # Clean up bot_data
        del context.application.bot_data[callback_id]

    except Exception as e:
        await query.edit_message_text(text=f"❌ Database error: {str(e)}")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler."""
    await update.message.reply_text(
        "👋 Strategic Innovation Advisor Bot\n\n"
        "Commands:\n"
        "/scout - Run opportunity scout\n"
        "/priorities - View active priorities\n"
        "/newpriority - Add a new priority\n"
        "/status - Check system status"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Status command handler."""
    priorities = await get_priorities()
    await update.message.reply_text(
        f"✅ System online\n"
        f"Active priorities: {len(priorities)}\n"
        f"Scout daily budget: {SCOUT_DAILY_BUDGET}"
    )


def main():
    """Run the bot."""
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN not set")

    if not TELEGRAM_CHAT_ID:
        raise ValueError("TELEGRAM_CHAT_ID not set")

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # /newpriority — guided conversation flow
    new_priority_conv = ConversationHandler(
        entry_points=[CommandHandler("newpriority", new_priority_start)],
        states={
            PRIORITY_TITLE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, priority_title_received)
            ],
            PRIORITY_DESCRIPTION: [
                CommandHandler("skip", priority_description_received),
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND, priority_description_received
                ),
            ],
            PRIORITY_RANK: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, priority_rank_received)
            ],
        },
        fallbacks=[CommandHandler("cancel", new_priority_cancel)],
    )
    application.add_handler(new_priority_conv)

    # Command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("scout", scout_run))
    application.add_handler(CommandHandler("status", status))
    application.add_handler(CommandHandler("priorities", list_priorities_command))

    # Button callback handler
    application.add_handler(CallbackQueryHandler(button_callback))

    # Schedule weekly review (Sunday 9 AM)
    import datetime

    application.job_queue.run_daily(
        weekly_review,
        time=datetime.time(hour=9, minute=0),
        days=(6,),  # Sunday=6
    )

    print("🤖 Bot started")
    application.run_polling()


if __name__ == "__main__":
    main()

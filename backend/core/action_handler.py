from __future__ import annotations

import re
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)

# ── intent patterns (Arabic + English) ──

SKILL_PATTERNS = re.compile(
    r"(create|make|generate|اصنع|أنشئ|إنشاء|صنع|توليد)\s*(a\s*)?skill|"
    r"skill\s*(that|to|التي|يقوم|يعمل)",
    re.IGNORECASE,
)

INDEX_RAG_PATTERNS = re.compile(
    r"(index|scan|فهرسة|مسح|افهرس|امسح)\s*(directory|folder|path|مجلد|مسار|ملفات)|"
    r"(rag\s*)?index",
    re.IGNORECASE,
)

SEARCH_RAG_PATTERNS = re.compile(
    r"(search|find|look\s*up|ابحث|بحث|اعثر)\s*(for|في|عن|في\s*الملفات|في\s*المستندات)|"
    r"search\s*(documents|files|rag|المستندات|الملفات)",
    re.IGNORECASE,
)

RAG_STATUS_PATTERNS = re.compile(
    r"(rag|فهرس|المستندات|الملفات)\s*(status|state|حالة|كم|كم عدد)",
    re.IGNORECASE,
)

RULE_PATTERNS = re.compile(
    r"(create|make|add|أنشئ|اصنع|أضف|إنشاء|صنع|إضافة)\s*(a\s*)?rule|"
    r"(if|عندما|إذا|لو|كلما)\s*.*(then|ف|يقوم|أرسل|نبه|notify|alert|send|tell|remind|notify|alert|message)|"
    r"rule\s*(to|that|لـ|لكي)",
    re.IGNORECASE,
)

EVENT_PATTERNS = re.compile(
    r"(create|add|schedule|new|أنشئ|أضف|جدول|إنشاء|إضافة|جدولة)\s*(an?\s*)?(event|meeting|appointment|موعد|حدث|اجتماع|لقاء)|"
    r"^\s*(meeting|موعد|اجتماع|لقاء|appointment|event)\s|"
    r"(tomorrow|غداً|next|اليوم|this)\s+(at|في|الساعة)\s+\d|"
    r"remind\s*me|ذكرني|تذكير",
    re.IGNORECASE,
)

EMAIL_CHECK_PATTERNS = re.compile(
    r"(check|fetch|get|تحقق|افحص|اجلب|جلب|عرض|اقرأ)\s+(my\s*)?(email|emails|inbox|البريد|الإيميل|الرسائل|رسائل)\b|"
    r"(any\s+)?new\s+(email|emails|mail|رسائل|بريد)\b",
    re.IGNORECASE,
)

EMAIL_SUMMARIZE_PATTERNS = re.compile(
    r"(summarize|summary|لخص|تليخيص|ملخص)\s*(my\s*)?(email|emails|inbox|البريد|الإيميل|الرسائل)",
    re.IGNORECASE,
)

TODAY_PATTERNS = re.compile(
    r"(what'?s?\s*|what\s+do\s+i\s+have|عندي|ماذا\s+لدي|جدولي)\s*(today|اليوم|my\s*day)|"
    r"today'?s?\s*(schedule|events|plan|جدول|مواعيد)",
    re.IGNORECASE,
)


async def handle_action(message: str, session: AsyncSession) -> Optional[str]:
    """Check message for actionable intents and execute. Returns response or None."""
    message_lower = message.lower().strip()

    # ── 1. Skill creation ──
    if SKILL_PATTERNS.search(message):
        return await _handle_skill(message, session)

    # ── 2. RAG index ──
    if INDEX_RAG_PATTERNS.search(message):
        return await _handle_rag_index(message)

    # ── 3. RAG search ──
    if SEARCH_RAG_PATTERNS.search(message):
        return await _handle_rag_search(message)

    # ── 4. RAG status ──
    if RAG_STATUS_PATTERNS.search(message):
        return await _handle_rag_status()

    # ── 5. Rule creation ──
    if RULE_PATTERNS.search(message):
        return await _handle_rule(message, session)

    # ── 6. Event creation ──
    if EVENT_PATTERNS.search(message):
        return await _handle_event(message, session)

    # ── 7. Email check ──
    if EMAIL_CHECK_PATTERNS.search(message):
        return await _handle_email_check(session)

    # ── 8. Email summary ──
    if EMAIL_SUMMARIZE_PATTERNS.search(message):
        return await _handle_email_summary(session)

    # ── 9. Today's summary ──
    if TODAY_PATTERNS.search(message):
        return await _handle_today(session)

    return None


# ── Handlers ──


async def _handle_skill(message: str, session: AsyncSession) -> str:
    from backend.skills.skills_registry import SkillsRegistry
    from litellm import acompletion

    config = AppConfig()
    model_id, api_key = config.get_best_model()
    if not api_key:
        return "❌ No LLM configured. Set an API key (OPENAI_API_KEY, GOOGLE_API_KEY, or ANTHROPIC_API_KEY) in .env."

    registry = SkillsRegistry(config)

    # Extract skill name and description from message using LLM
    try:
        response = await acompletion(
            model=model_id,
            messages=[{
                "role": "system",
                "content": (
                    "Extract a skill name and description from the user's request. "
                    "Return ONLY valid JSON: {\"name\": \"skill_name\", \"description\": \"short description\"}\n"
                    "Name must be snake_case, max 30 chars, no spaces."
                ),
            }, {
                "role": "user",
                "content": message,
            }],
            api_key=api_key,
            temperature=0.1, max_tokens=300,
        )
        text = response.choices[0].message.content or ""
        import re
        m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if m:
            text = m.group(1).strip()
        text = text.strip()
        import json
        parsed = json.loads(text)
        name = parsed.get("name", "").strip()
        desc = parsed.get("description", "").strip()
        if not name or not desc:
            return "❌ Could not understand the skill you want. Please specify a name and what it should do."
    except Exception as e:
        logger.warning("skill_parse_failed", error=str(e))
        return "❌ Could not parse skill request."

    # Generate using LLM
    prompt = f"""You are a skill generator. Given a user's description, generate Python code for a skill.
The skill must inherit from SkillBase and implement an async execute method.
Return ONLY valid Python code, no markdown.

Skill name: {name}
Description: {desc}

The code should follow this structure:
from backend.skills.skill_base import SkillBase

class {name.capitalize()}Skill(SkillBase):
    name = "{name}"
    description = "{desc}"
    version = "1.0.0"
    author = "ai-generated"

    async def execute(self, **kwargs) -> str:
        # Your implementation here
        return "result"
"""
    try:
        response = await acompletion(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
            api_key=api_key,
            temperature=0.3, max_tokens=2000,
        )
        code = response.choices[0].message.content or ""
        import re
        m = re.search(r"```(?:python)?\s*([\s\S]*?)```", code)
        if m:
            code = m.group(1).strip()
        code = code.strip()
        result = await registry.generate_and_install(name, desc, code)
        if not result:
            return f"❌ Failed to install skill '{name}'."
        return f"✅ Skill '{name}' created and installed!\n\n{desc}"
    except Exception as e:
        logger.error("skill_generation_failed", error=str(e))
        return f"❌ Failed to generate skill: {str(e)}"


async def _handle_rag_index(message: str) -> str:
    from backend.core.local_rag import LocalRAG

    config = AppConfig()
    rag = LocalRAG(config)

    # Try to extract a directory path from the message
    # Look for patterns like "C:\path" or "/path" or just a word after "index/folder"
    path_match = re.search(
        r'[A-Za-z]:[\\/][\w\\/\- .]+|/[\\/\w][\w\\/\- .]*',
        message,
    )
    if not path_match:
        return "❌ Please specify a directory path to index (e.g., 'index my folder at C:\\Documents')."

    directory = path_match.group(0).strip()
    try:
        count = rag.index_directory(directory)
        if count == 0:
            return f"ℹ️ No supported files found in {directory}. Supported: .txt, .md, .pdf, .docx, .csv, .json, .py, .js, .ts, .html, .css"
        return f"✅ Indexed {count} file(s) from {directory}.\nYou can now search them with 'search for ...'"
    except Exception as e:
        logger.error("rag_index_failed", error=str(e))
        return f"❌ Failed to index {directory}: {str(e)}"


async def _handle_rag_search(message: str) -> str:
    from backend.core.local_rag import LocalRAG

    config = AppConfig()
    rag = LocalRAG(config)

    # Extract query after "search for" / "find" / "look up" etc.
    query = message
    for prefix in [
        r"search\s+(documents|files|rag|المستندات|الملفات)\s+(for\s+)?",
        r"search\s+for\s+",
        r"find\s+",
        r"look\s+up\s+",
        r"ابحث\s+عن\s+",
        r"ابحث\s+في\s+(الملفات|المستندات)\s+",
        r"بحث\s+",
        r"اعثر\s+على\s+",
    ]:
        query = re.sub(prefix, "", query, flags=re.IGNORECASE).strip()

    if not query or len(query) < 2:
        return "❌ Please provide a search query (e.g., 'search for project notes')."

    try:
        results = rag.search(query, top_k=5)
        if not results:
            return f"🔍 No results found for '{query}'.\nTry indexing a directory first with 'index folder at C:\\...'"
        lines = [f"📄 **Result {i+1}**" for i in range(len(results))]
        for i, r in enumerate(results):
            source = r.get("metadata", {}).get("filename", r.get("metadata", {}).get("source", f"doc_{i}"))
            snippet = (r.get("content") or r.get("text") or "")[:200]
            score = r.get("similarity", 0)
            lines.append(f"  📁 {source}")
            lines.append(f"  {snippet}")
            if score:
                lines.append(f"  (relevance: {score*100:.0f}%)")
            lines.append("")
        return "\n".join(lines).strip()
    except Exception as e:
        logger.error("rag_search_failed", error=str(e))
        return f"❌ Search failed: {str(e)}"


async def _handle_rag_status() -> str:
    from backend.core.local_rag import LocalRAG

    rag = LocalRAG()
    # Use a dummy search to check if vector store has data
    try:
        results = rag.search("", top_k=1)
        count = len(results)
        return f"📊 RAG system is active.\nDocuments indexed: {count} total.\nUse 'index folder at C:\\...' to add more documents, or 'search for ...' to find information."
    except Exception:
        return "📊 RAG system is active.\nNo documents indexed yet. Use 'index folder at C:\\...' to start."


async def _handle_rule(message: str, session: AsyncSession) -> str:
    from backend.core.rules_engine import RulesEngine
    from backend.models.rules import Rule

    engine = RulesEngine()
    parsed = await engine.parse_rule(message)
    if not parsed:
        return "❌ Could not parse a rule from your message. Try: 'If I get email from my boss, notify me'"

    rule = Rule(
        user_id="default_user",
        name=parsed.get("name", ""),
        condition=parsed.get("condition", ""),
        action=parsed.get("action", ""),
        description=parsed.get("description", ""),
        trigger_type=parsed.get("trigger_type", "scheduled"),
        trigger_config=parsed.get("trigger_config", ""),
    )
    session.add(rule)
    await session.commit()

    return (
        f"✅ Rule created: {rule.name or rule.condition}\n"
        f"   Trigger: {rule.trigger_type}\n"
        f"   Condition: {rule.condition}\n"
        f"   Action: {rule.action}\n"
        f"Active and running now."
    )


async def _handle_event(message: str, session: AsyncSession) -> str:
    from backend.core.calendar_service import CalendarService
    from backend.repositories.memory_repo import EventRepository

    config = AppConfig()
    service = CalendarService(config)
    repo = EventRepository(session)

    parsed = await service.parse_natural_language_event(message)
    if not parsed:
        return "❌ Could not parse an event from your message. Try: 'Meeting tomorrow at 3pm'"

    from datetime import datetime, timezone
    start = parsed.get("start_time")
    if start and isinstance(start, str):
        start = datetime.fromisoformat(start.replace("Z", "+00:00"))
    end = parsed.get("end_time")
    if end and isinstance(end, str):
        end = datetime.fromisoformat(end.replace("Z", "+00:00"))

    if not parsed.get("title"):
        return "❌ Event title is required."
    if not start:
        return "❌ Event start time is required."
    if end and end <= start:
        return "❌ Event end time must be after start time."

    conflicts = await repo.find_overlapping(start, end, user_id="default_user")

    event = await repo.create(
        user_id="default_user",
        title=parsed.get("title", "Untitled"),
        description=parsed.get("description", ""),
        start_time=start or datetime.now(timezone.utc),
        end_time=end,
        is_all_day=parsed.get("is_all_day", False),
        location=parsed.get("location", ""),
    )

    parts = [f"✅ Created event: **{event.title}**"]
    if event.start_time:
        try:
            if isinstance(event.start_time, str):
                dt = datetime.fromisoformat(event.start_time.replace("Z", "+00:00"))
            else:
                dt = event.start_time
            parts.append(f"   📅 {dt.strftime('%A, %Y-%m-%d at %H:%M')}")
        except Exception:
            parts.append(f"   📅 {event.start_time}")
    if event.location:
        parts.append(f"   📍 {event.location}")
    if conflicts:
        conflict_names = ", ".join(c.title for c in conflicts)
        parts.append(f"")
        parts.append(f"⚠️ **Conflict warning:** This event overlaps with: {conflict_names}. Created anyway.")
    return "\n".join(parts)


async def _handle_email_check(session: AsyncSession) -> str:
    config = AppConfig()
    if not config.EMAIL_IMAP_USER or not config.EMAIL_IMAP_PASSWORD:
        return "ℹ️ Email not configured. Set EMAIL_IMAP_USER and EMAIL_IMAP_PASSWORD in .env"

    from backend.core.email_service import EmailService
    from backend.repositories.email_repo import EmailRepository

    service = EmailService(config)
    repo = EmailRepository(session)

    try:
        results = await service.check_and_classify(repo)
        if not results:
            return "📬 No new emails found."
        lines = [f"📬 Fetched {len(results)} email(s):"]
        for r in results:
            tag = "🔴" if r.get("classification") == "urgent" else "🟡" if r.get("classification") == "important" else "⚪"
            subject = r.get("subject", "No subject")[:60]
            sender = r.get("from_name") or r.get("from_address") or "Unknown"
            lines.append(f"  {tag} {subject} — {sender}")
        return "\n".join(lines)
    except Exception as e:
        logger.error("email_check_failed", error=str(e))
        return f"❌ Failed to check email: {str(e)}"


async def _handle_email_summary(session: AsyncSession) -> str:
    from backend.repositories.email_repo import EmailRepository
    from backend.core.email_service import EmailService

    config = AppConfig()
    repo = EmailRepository(session)
    service = EmailService(config)

    try:
        emails = await repo.list(limit=10)
        if not emails:
            return "📭 No emails in inbox."

        lines = [f"📋 Last {len(emails)} emails:"]
        urgent = important = general = 0
        for e in emails:
            if e.classification == "urgent":
                urgent += 1
            elif e.classification == "important":
                important += 1
            else:
                general += 1
            tag = "🔴" if e.classification == "urgent" else "🟡" if e.classification == "important" else "⚪"
            summary = e.summary or (e.body_text or "")[:80]
            lines.append(f"  {tag} **{e.subject or 'No subject'}**")
            lines.append(f"     {summary}")
        lines.append("")
        lines.append(f"Summary: {urgent} urgent, {important} important, {general} general")
        return "\n".join(lines)
    except Exception as e:
        logger.error("email_summary_failed", error=str(e))
        return f"❌ Failed to summarize emails: {str(e)}"


async def _handle_today(session: AsyncSession) -> str:
    from backend.repositories.memory_repo import EventRepository
    from datetime import datetime, timezone

    repo = EventRepository(session)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    events = await repo.list(user_id="default_user", from_date=today, to_date=today)

    if not events:
        return "📅 No events scheduled for today."

    parts = [f"📅 Your schedule for **{datetime.now(timezone.utc).strftime('%A, %Y-%m-%d')}**:"]
    parts.append(f"   You have {len(events)} event(s):")
    for e in events:
        time_str = ""
        if e.start_time:
            try:
                dt = datetime.fromisoformat(str(e.start_time).replace("Z", "+00:00"))
                time_str = dt.strftime(" at %H:%M")
            except Exception:
                time_str = f" at {e.start_time}"
        loc = f" at {e.location}" if e.location else ""
        parts.append(f"   • **{e.title}**{time_str}{loc}")
    return "\n".join(parts)

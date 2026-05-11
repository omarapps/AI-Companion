from __future__ import annotations

import json
import time
import re
from datetime import datetime, timezone
from typing import Optional

from litellm import acompletion

from backend.config import AppConfig
from backend.repositories.memory_repo import FactRepository, TaskRepository, EventRepository, PreferenceRepository, ExtractionLogRepository
from backend.repositories.conversation_repo import ConversationRepository
from backend.utils.logger import get_logger

logger = get_logger(__name__)

EXTRACTION_SYSTEM_PROMPT = """You are a memory extraction assistant. Analyze the conversation below and extract structured information. Return ONLY valid JSON.

Extract the following categories:
1. **facts**: Personal information about the user (name, job, family, interests, etc.)
2. **tasks**: Action items, todos, or commitments the user mentioned
3. **events**: Appointments, meetings, deadlines, or scheduled activities
4. **preferences**: User preferences about how they want the system to behave

For each item, assign a confidence score (0.0 to 1.0):
- 1.0 = User explicitly stated this
- 0.8 = Strongly implied
- 0.6 = Reasonably inferred

Rules:
- Only extract NEW information from this conversation
- Do NOT hallucinate or infer beyond what is said
- Support Arabic and English text
- If no new information found, return empty arrays

Return format:
{
  "facts": [{"category": "...", "key": "...", "value": "...", "confidence": 0.9}],
  "tasks": [{"title": "...", "description": "...", "priority": "medium", "due_date": null, "confidence": 0.8}],
  "events": [{"title": "...", "start_time": "...", "end_time": null, "location": null, "confidence": 0.9}],
  "preferences": [{"domain": "...", "key": "...", "value": "...", "confidence": 0.7}]
}"""

MEMORY_COMMAND_PATTERNS = [
    (r"تذكر\s+(?:أن|إن)\s+(.+)", "remember"),
    (r"احفظ\s+(.+)", "remember"),
    (r"انس\s+(?:أن\s+)?(.+)", "forget"),
    (r"احذف\s+(?:معلومة|حقيقة)\s*(.+)", "forget"),
    (r"ماذا\s+تعرف\s+عني", "list_facts"),
    (r"ما\s+(?:هي\s+)?المهام\s+(?:المفتوحة|الحالية)", "list_tasks"),
    (r"remember\s+that\s+(.+)", "remember"),
    (r"forget\s+(?:that\s+)?(.+)", "forget"),
    (r"what\s+do\s+you\s+know\s+about\s+me", "list_facts"),
]


class ExtractionEngine:
    def __init__(self, session, config: Optional[AppConfig] = None):
        self.session = session
        self.config = config or AppConfig()
        self.fact_repo = FactRepository(session)
        self.task_repo = TaskRepository(session)
        self.event_repo = EventRepository(session)
        self.pref_repo = PreferenceRepository(session)
        self.log_repo = ExtractionLogRepository(session)
        self.conv_repo = ConversationRepository(session)

    async def extract(self, messages: list[dict], source_message_id: str, user_id: str = "default_user") -> dict:
        start = time.time()
        result = {"facts": [], "tasks": [], "events": [], "preferences": []}

        if not messages:
            return result

        formatted = "\n".join(f"{m['role']}: {m['content'][:500]}" for m in messages[-4:])

        existing_facts = await self.fact_repo.list(user_id)
        known_context = json.dumps(
            [{"category": f.category, "key": f.key, "value": f.value} for f in existing_facts],
            ensure_ascii=False,
        )

        try:
            model_id, api_key = self.config.get_best_model()
            if not api_key:
                return []
            response = await acompletion(
                model=model_id,
                messages=[
                    {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Known facts:\n{known_context}\n\nConversation:\n{formatted}\n\nExtract any NEW information."},
                ],
                api_key=api_key,
                temperature=0.1,
                max_tokens=1000,
            )

            content = response.choices[0].message.content
            parsed = self._parse_response(content)
            duration = int((time.time() - start) * 1000)

            if parsed:
                await self._save_extracted(parsed, source_message_id, user_id)
                await self.log_repo.log(
                    source_message_id=source_message_id,
                    extraction_type="full",
                    extracted_data=json.dumps(parsed, ensure_ascii=False),
                    model_used="gpt-4o-mini",
                    duration_ms=duration,
                )
                result = parsed

        except Exception as e:
            logger.warning("extraction_failed", error=str(e))

        return result

    async def _save_extracted(self, data: dict, source_message_id: str, user_id: str) -> None:
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        source_summary = f"Learned from conversation on {today_str}"

        for f in data.get("facts", []):
            if f.get("confidence", 0) >= 0.6:
                existing = await self.fact_repo.find_existing(user_id, f["category"], f["key"])
                if existing:
                    if f["confidence"] >= existing.confidence and existing.value != f["value"]:
                        await self.fact_repo.update(existing.id, {"value": f["value"], "confidence": f["confidence"]})
                else:
                    await self.fact_repo.create(
                        user_id=user_id, category=f["category"], key=f["key"],
                        value=f["value"], confidence=f.get("confidence", 0.8),
                        source_message_id=source_message_id,
                        source_summary=source_summary,
                    )

        for t in data.get("tasks", []):
            if t.get("confidence", 0) >= 0.6 and t.get("title"):
                await self.task_repo.create(
                    user_id=user_id, title=t["title"],
                    description=t.get("description"),
                    priority=t.get("priority", "medium"),
                    due_date=datetime.fromisoformat(t["due_date"]) if t.get("due_date") else None,
                    source_message_id=source_message_id,
                    source_summary=source_summary,
                )

        for e in data.get("events", []):
            if e.get("confidence", 0) >= 0.6 and e.get("title") and e.get("start_time"):
                await self.event_repo.create(
                    user_id=user_id, title=e["title"],
                    start_time=datetime.fromisoformat(e["start_time"]),
                    end_time=datetime.fromisoformat(e["end_time"]) if e.get("end_time") else None,
                    location=e.get("location"),
                    source_message_id=source_message_id,
                    source_summary=source_summary,
                )

        for p in data.get("preferences", []):
            if p.get("confidence", 0) >= 0.6 and p.get("key"):
                await self.pref_repo.set(
                    user_id=user_id, domain=p.get("domain", "general"),
                    key=p["key"], value=p.get("value", ""),
                    source_message_id=source_message_id,
                )

    @staticmethod
    def _parse_response(content: str) -> Optional[dict]:
        try:
            json_match = re.search(r"\{.*\}", content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return json.loads(content)
        except (json.JSONDecodeError, AttributeError):
            return None

    @staticmethod
    def detect_memory_command(message: str) -> Optional[dict]:
        for pattern, action in MEMORY_COMMAND_PATTERNS:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                try:
                    content = match.group(1).strip()
                except IndexError:
                    content = ""
                return {"action": action, "content": content}
        return None

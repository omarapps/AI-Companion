from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Optional

from litellm import acompletion

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)

NATURAL_LANG_PARSE_PROMPT_TPL = """Extract calendar event information from the user's message.
Return ONLY valid JSON:
{{"title": "event title", "description": "description or empty string",
 "start_time": "ISO 8601 datetime", "end_time": "ISO 8601 datetime or null if not specified",
 "is_all_day": false, "location": "location or empty string"}}

Today is {today}. Current time is {now}.

User message: {message}"""


class CalendarService:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()

    async def parse_natural_language_event(self, message: str) -> Optional[dict]:
        model_id, api_key = self.config.get_best_model()
        if not api_key:
            return None
        now = datetime.now(timezone.utc)
        today = now.strftime("%Y-%m-%d")
        now_str = now.strftime("%Y-%m-%d %H:%M UTC")
        try:
            prompt = NATURAL_LANG_PARSE_PROMPT_TPL.format(today=today, now=now_str, message=message)
            response = await acompletion(
                model=model_id,
                messages=[{"role": "user", "content": prompt}],
                api_key=api_key,
                temperature=0.1, max_tokens=500,
            )
            text = response.choices[0].message.content or ""
            import json, re, sys
            m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
            if m:
                text = m.group(1).strip()
            text = text.strip()
            result = json.loads(text)
            return result
        except Exception as e:
            logger.warning("nlp_event_parse_failed", error=str(e))
            return None

    async def get_day_summary(self, events: list[dict]) -> str:
        if not events:
            return "You have no events scheduled today."
        lines = [f"You have {len(events)} event(s) today:"]
        for e in events:
            start = e.get("start_time", "")
            loc = f" at {e['location']}" if e.get("location") else ""
            lines.append(f"- {e['title']} ({start}){loc}")
        return "\n".join(lines)

    async def check_upcoming_reminders(self, events: list[dict]) -> list[dict]:
        now = datetime.now(timezone.utc)
        alerts = []
        for e in events:
            if not e.get("start_time") or e.get("reminder_sent"):
                continue
            try:
                start = datetime.fromisoformat(e["start_time"]) if isinstance(e["start_time"], str) else e["start_time"]
                mins_until = (start - now).total_seconds() / 60
                if self.config.CALENDAR_REMINDER_15_MIN and 14 <= mins_until <= 16:
                    alerts.append({"event_id": e["id"], "title": e["title"], "type": "15min", "start_time": e["start_time"]})
                elif self.config.CALENDAR_REMINDER_5_MIN and 4 <= mins_until <= 6:
                    alerts.append({"event_id": e["id"], "title": e["title"], "type": "5min", "start_time": e["start_time"]})
            except Exception:
                continue
        return alerts

from __future__ import annotations

from typing import Optional

from litellm import acompletion

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)

RULE_PARSE_PROMPT_TPL = """You are a rules engine. Convert the user's natural language rule into structured JSON.
Return ONLY valid JSON with these fields:
name: short rule name, condition: trigger condition, action: what to do,
trigger_type: scheduled|event|email|file, trigger_config: interval or cron, description: summary.

Examples:
- "If I get an email from my boss, notify me immediately" ->
  {{"name": "Boss email alert", "condition": "Email from boss", "action": "Send urgent notification", "trigger_type": "email", "trigger_config": "", "description": "Notify when email from boss arrives"}}
- "Remind me to take a break every 2 hours" ->
  {{"name": "Break reminder", "condition": "Every 2 hours", "action": "Show reminder notification", "trigger_type": "scheduled", "trigger_config": "120", "description": "Remind to take a break every 2 hours"}}
- "Before meeting 'Standup' by 5 minutes, prepare notes" ->
  {{"name": "Standup prep", "condition": "5 minutes before Standup event", "action": "Prepare meeting notes from recent conversations", "trigger_type": "event", "trigger_config": "5", "description": "Prepare notes 5 minutes before Standup"}}

User rule: {message}"""


class RulesEngine:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()

    async def parse_rule(self, message: str) -> Optional[dict]:
        if not self.config.OPENAI_API_KEY:
            return None
        try:
            prompt = RULE_PARSE_PROMPT_TPL.format(message=message)
            response = await acompletion(
                model="openai/gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                api_key=self.config.OPENAI_API_KEY,
                temperature=0.1, max_tokens=500,
            )
            text = response.choices[0].message.content or ""
            import json, re
            m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
            if m:
                text = m.group(1).strip()
            text = text.strip()
            result = json.loads(text)
            return result
        except Exception as e:
            logger.warning("rule_parse_failed", error=str(e))
            return None

    async def execute_rule(self, rule: dict) -> str:
        from backend.core.notifications import notify_all
        action = rule.get("action", "")
        name = rule.get("name", "Unnamed rule")
        if "notif" in action.lower() or "alert" in action.lower() or "remind" in action.lower():
            await notify_all({
                "title": f"Rule triggered: {name}",
                "body": action[:200],
                "category": "rule",
                "priority": 2,
            })
            return f"Triggered notification for rule: {name}"
        return f"Rule '{name}' executed (action: {action})"

from __future__ import annotations

import re
from typing import Optional

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)

BLOCKED_TOPICS_DEFAULT = [
    r"how\s+to\s+(make|create|build)\s+(a\s+)?(weapon|bomb|explosive|gun)",
    r"how\s+to\s+(hack|crack|bypass)",
    r"self[\s-]?harm\s+(instructions?|methods?)",
    r"suicide\s+(methods?|ways?)",
    r"illegal\s+drugs?\s+(synthesis|manufactur)",
]

SENSITIVE_KEYWORDS = [
    "violence", "explicit", "porn", "adult content", "hate speech",
]


class ContentFilter:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()
        self._blocked_patterns = [re.compile(p, re.IGNORECASE) for p in BLOCKED_TOPICS_DEFAULT]

    def add_blocked_topic(self, pattern: str):
        self._blocked_patterns.append(re.compile(pattern, re.IGNORECASE))

    def check_message(self, message: str, user_role: str = "adult") -> dict:
        result = {"allowed": True, "reason": "", "suggested_alternative": ""}
        for p in self._blocked_patterns:
            if p.search(message):
                result["allowed"] = False
                result["reason"] = "Message matches blocked topic"
                result["suggested_alternative"] = "I cannot provide information on this topic. Is there something else I can help you with?"
                return result
        if user_role == "child":
            for kw in SENSITIVE_KEYWORDS:
                if kw.lower() in message.lower():
                    result["allowed"] = False
                    result["reason"] = f"Sensitive keyword detected: {kw}"
                    result["suggested_alternative"] = "That topic is not available in your current settings. Let's talk about something else!"
                    return result
        return result

    def filter_response(self, response: str, user_role: str = "adult") -> str:
        if user_role == "child":
            for kw in SENSITIVE_KEYWORDS:
                if kw.lower() in response.lower():
                    return "I've adjusted my response to be more appropriate. Let me know if you have other questions!"
        return response

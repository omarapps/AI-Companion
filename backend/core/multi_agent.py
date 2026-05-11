from __future__ import annotations

import json
from typing import Optional

from litellm import acompletion

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)

AGENT_DEFINITIONS = {
    "researcher": {
        "name": "Researcher Agent",
        "system_prompt": "You are a research assistant. Search the web and summarize findings. Be thorough and cite sources.",
    },
    "coder": {
        "name": "Coder Agent",
        "system_prompt": "You are a senior software engineer. Write clean, well-documented code. Explain your approach.",
    },
    "writer": {
        "name": "Writer Agent",
        "system_prompt": "You are a professional writer. Create clear, engaging, and well-structured content.",
    },
    "summarizer": {
        "name": "Summarizer Agent",
        "system_prompt": "You are a summarization expert. Condense information while preserving key points.",
    },
}


class MultiAgentOrchestrator:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()
        self.agents = AGENT_DEFINITIONS

    async def route(self, message: str) -> tuple[str, str]:
        if not self.config.OPENAI_API_KEY:
            return "general", "No LLM configured"
        try:
            prompt = f"""Analyze this user request and determine which agent should handle it.
Return ONLY one word: researcher, coder, writer, summarizer, or general.

User request: {message}"""
            response = await acompletion(
                model="openai/gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                api_key=self.config.OPENAI_API_KEY,
                temperature=0.1, max_tokens=50,
            )
            text = response.choices[0].message.content or ""
            text = text.strip().lower()
            if text in self.agents:
                return text, self.agents[text]["system_prompt"]
            return "general", ""
        except Exception as e:
            logger.warning("agent_routing_failed", error=str(e))
            return "general", ""

    async def execute(self, message: str, context: Optional[list] = None) -> str:
        agent_name, system_prompt = await self.route(message)
        if not system_prompt:
            return ""
        try:
            messages = [{"role": "system", "content": system_prompt}]
            if context:
                for msg in context[-10:]:
                    messages.append(msg)
            messages.append({"role": "user", "content": message})
            response = await acompletion(
                model="openai/gpt-4o-mini",
                messages=messages,
                api_key=self.config.OPENAI_API_KEY,
                temperature=0.3, max_tokens=2000,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.warning("agent_execution_failed", agent=agent_name, error=str(e))
            return ""

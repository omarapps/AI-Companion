from __future__ import annotations

import json as _json
import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator, Optional

from litellm import acompletion
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import AppConfig
from backend.core.action_handler import handle_action
from backend.core.llm_router import LLMRouter
from backend.core.prompt_builder import build_messages
from backend.core.smart_router import SmartRouter
from backend.core.stream_handler import sse_stream, format_sse
from backend.database import get_session_maker
from backend.exceptions import ValidationError, AllProvidersDownError
from backend.memory.memory_service import MemoryService
from backend.memory.extraction_engine import ExtractionEngine
from backend.memory.vector_store import VectorStore
from backend.models.chat import ChatRequest, ChatResponse
from backend.repositories.conversation_repo import ConversationRepository
from backend.utils.logger import get_logger

logger = get_logger(__name__)

FACT_PARSE_PROMPT = """Extract a single fact from the user's request. Return ONLY valid JSON:
{"category": "personal|work|health|education|preferences", "key": "short key", "value": "the value", "confidence": 1.0}
If unclear, use category "personal"."""


class ChatService:
    def __init__(self):
        self.config = AppConfig()
        self.router = LLMRouter(self.config)
        self._vector_store = None

    @property
    def vector_store(self):
        if self._vector_store is None:
            self._vector_store = VectorStore(self.config)
        return self._vector_store

    async def handle_memory_command(self, message: str, memory_service: MemoryService, conv_id: str, msg_id: str) -> Optional[str]:
        cmd = ExtractionEngine.detect_memory_command(message)
        if not cmd:
            return None

        action = cmd["action"]
        content = cmd["content"]

        if action == "remember":
            try:
                model_id, api_key = self.config.get_best_model()
                if not api_key:
                    return None
                response = await acompletion(
                    model=model_id,
                    messages=[
                        {"role": "system", "content": FACT_PARSE_PROMPT},
                        {"role": "user", "content": content},
                    ],
                    api_key=api_key,
                    temperature=0.1, max_tokens=200,
                )
                text = response.choices[0].message.content
                # Strip markdown fences
                text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                fact = _json.loads(text)
                await memory_service.add_fact(
                    user_id="default_user",
                    category=fact.get("category", "personal"),
                    key=fact.get("key", content),
                    value=fact.get("value", ""),
                    confidence=fact.get("confidence", 1.0),
                )
                return f"✅ تم الحفظ: {fact.get('key', '')} = {fact.get('value', '')}"
            except Exception as e:
                logger.warning("memory_command_parse_failed", error=str(e))
                return None

        if action == "forget":
            facts = await memory_service.get_facts()
            deleted = 0
            content_lower = content.lower()
            for f in facts:
                if (
                    content_lower in f["key"].lower()
                    or content_lower in f["value"].lower()
                    or any(w in f["key"].lower() for w in content_lower.split())
                    or any(w in f["value"].lower() for w in content_lower.split())
                ):
                    await memory_service.delete_fact(f["id"])
                    deleted += 1
            return f"✅ Deleted {deleted} fact(s) about: {content}"

        if action == "list_facts":
            try:
                facts = await memory_service.get_facts()
                if not facts:
                    return "I don't have any stored information about you yet."
                lines = []
                for f in facts:
                    if f.get("value"):
                        lines.append(f"{f['key']}: {f['value']}")
                    else:
                        lines.append(f"{f['key']}")
                return "Here's what I know about you:\n" + "\n".join(lines)
            except Exception as e:
                logger.error("list_facts_failed", error=str(e))
                return "I have some information stored but couldn't retrieve it right now."

        if action == "list_tasks":
            tasks = await memory_service.get_tasks()
            if not tasks:
                return "No pending tasks."
            lines = [f"[{t['priority']}] {t['title']}" for t in tasks]
            return "Current tasks:\n" + "\n".join(lines)

        return None

    async def stream_chat(
        self, request: ChatRequest, session: AsyncSession
    ) -> AsyncGenerator[str, None]:
        if len(request.message) > self.config.MAX_MESSAGE_LENGTH:
            raise ValidationError(message=f"Message exceeds max length")

        model = request.model
        temperature = request.options.temperature or self.config.DEFAULT_TEMPERATURE
        max_tokens = request.options.max_tokens or self.config.DEFAULT_MAX_TOKENS

        conv_repo = ConversationRepository(session)
        conv = await conv_repo.get_or_create_active()

        msg = await conv_repo.save_message(
            conv_id=conv.id, role="user", content=request.message, user_id="default_user",
        )

        memory_service = MemoryService(session)
        cmd_response = await self.handle_memory_command(request.message, memory_service, conv.id, msg.id)
        if cmd_response:
            await conv_repo.save_message(
                conv_id=conv.id, role="assistant", content=cmd_response, user_id="default_user",
            )
            yield format_sse("token", {"content": cmd_response, "index": 0})
            yield format_sse("done", {"total_tokens": {"input": 0, "output": 1}, "model": "memory"})
            return

        action_response = await handle_action(request.message, session)
        if action_response:
            await conv_repo.save_message(
                conv_id=conv.id, role="assistant", content=action_response, user_id="default_user",
            )
            yield format_sse("token", {"content": action_response, "index": 0})
            yield format_sse("done", {"total_tokens": {"input": 0, "output": 1}, "model": "action"})
            return

        # Smart route: auto-select best model when not specified
        if not model:
            has_image = bool(request.attachments and any(a.type == "image" for a in request.attachments))
            suggested, task_type = SmartRouter().suggest_model(request.message, has_image=has_image)
            model = suggested.id

        memory_ctx = await memory_service.get_context_for_prompt(conv.id, current_message=request.message)

        yield format_sse("memory", {
            "memories_used": len(memory_ctx.user_facts) + len(memory_ctx.active_tasks) + len(memory_ctx.relevant_memories),
            "facts_injected": len(memory_ctx.user_facts),
            "tasks_injected": len(memory_ctx.active_tasks),
        })

        history = [{"role": m["role"], "content": m["content"]} for m in memory_ctx.recent_messages]
        messages = build_messages(request.message, history, memory_ctx, model)

        logger.info("chat_stream_started", model=model, conv_id=conv.id)

        token_generator = self.router.route(
            messages, model=model, temperature=temperature, max_tokens=max_tokens,
        )

        collected_tokens = []
        async for event in sse_stream(token_generator, model=model, provider="unknown"):
            yield event
            if event.startswith("event: token"):
                data = _json.loads(event.split("data: ", 1)[1])
                collected_tokens.append(data.get("content", ""))

        full_response = "".join(collected_tokens)
        if full_response:
            maker = get_session_maker(self.config)
            async with maker() as write_session:
                write_repo = ConversationRepository(write_session)
                await write_repo.save_message(
                    conv_id=conv.id, role="assistant", content=full_response,
                    model=model, user_id="default_user",
                )
                extractor = ExtractionEngine(write_session, self.config)
                await extractor.extract(
                    [
                        {"role": "user", "content": request.message},
                        {"role": "assistant", "content": full_response},
                    ],
                    msg.id,
                )
            if VectorStore.should_embed(request.message):
                self.vector_store.add_memory(
                    memory_id=f"mem_{msg.id}",
                    text=f"User: {request.message}\nAssistant: {full_response[:200]}",
                    metadata={
                        "conversation_id": conv.id,
                        "message_ids": [msg.id],
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "importance": VectorStore.calculate_importance(request.message + full_response),
                    },
                )

    async def complete_chat(self, request: ChatRequest, session: AsyncSession) -> ChatResponse:
        if len(request.message) > self.config.MAX_MESSAGE_LENGTH:
            raise ValidationError(message=f"Message exceeds max length")

        model = request.model
        temperature = request.options.temperature or self.config.DEFAULT_TEMPERATURE
        max_tokens = request.options.max_tokens or self.config.DEFAULT_MAX_TOKENS

        # Smart route: auto-select best model when not specified
        if not model:
            has_image = bool(request.attachments and any(a.type == "image" for a in request.attachments))
            suggested, task_type = SmartRouter().suggest_model(request.message, has_image=has_image)
            model = suggested.id

        conv_repo = ConversationRepository(session)
        conv = await conv_repo.get_or_create_active()

        msg = await conv_repo.save_message(
            conv_id=conv.id, role="user", content=request.message, user_id="default_user",
        )

        memory_service = MemoryService(session)
        try:
            cmd_response = await self.handle_memory_command(request.message, memory_service, conv.id, msg.id)
            if cmd_response:
                await conv_repo.save_message(
                    conv_id=conv.id, role="assistant", content=cmd_response, user_id="default_user",
                )
                return ChatResponse(
                    id=f"msg_{uuid.uuid4().hex[:12]}",
                    content=cmd_response, model="memory", provider="memory",
                    usage={}, created_at=datetime.now(timezone.utc),
                )
        except Exception as e:
            logger.error("memory_command_handler_failed", error=str(e), message=request.message)

        try:
            action_response = await handle_action(request.message, session)
            if action_response:
                await conv_repo.save_message(
                    conv_id=conv.id, role="assistant", content=action_response, user_id="default_user",
                )
                return ChatResponse(
                    id=f"msg_{uuid.uuid4().hex[:12]}",
                    content=action_response, model="action", provider="action",
                    usage={}, created_at=datetime.now(timezone.utc),
                )
        except Exception as e:
            logger.error("action_handler_failed", error=str(e), message=request.message)

        memory_ctx = await memory_service.get_context_for_prompt(conv.id, current_message=request.message)
        history = [{"role": m["role"], "content": m["content"]} for m in memory_ctx.recent_messages]
        messages = build_messages(request.message, history, memory_ctx, model)

        logger.info("chat_complete_started", model=model, conv_id=conv.id)

        provider_name = None
        content = ""
        usage = {}
        chain = [model] + [m for m in self.config.FALLBACK_CHAIN.split(",") if m != model]

        for candidate_model in chain:
            pname = self.router._get_model_provider(candidate_model)
            if not pname or pname not in self.router.providers:
                continue
            provider = self.router.providers[pname]
            try:
                result = await provider.complete(messages, candidate_model, temperature=temperature, max_tokens=max_tokens)
                content = result["content"]
                usage = result.get("usage", {})
                model = result.get("model", candidate_model)
                provider_name = pname
                break
            except Exception:
                continue

        if not content:
            raise AllProvidersDownError("All providers failed")

        await conv_repo.save_message(
            conv_id=conv.id, role="assistant", content=content,
            model=model, provider=provider_name, user_id="default_user",
        )
        extractor = ExtractionEngine(session, self.config)
        await extractor.extract(
            [{"role": "user", "content": request.message}, {"role": "assistant", "content": content}],
            msg.id,
        )

        return ChatResponse(
            id=f"msg_{uuid.uuid4().hex[:12]}",
            content=content, model=model, provider=provider_name or "unknown",
            usage=usage, created_at=datetime.now(timezone.utc),
        )

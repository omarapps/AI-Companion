from __future__ import annotations

import re
from enum import Enum

from backend.core.model_registry import ModelRegistry, get_model_registry
from backend.models.llm import ModelInfo


class TaskType(str, Enum):
    reasoning = "reasoning"
    code = "code"
    creative = "creative"
    fast = "fast"
    vision = "vision"
    multilingual = "multilingual"
    instruction = "instruction"
    image_generation = "image_generation"
    general = "general"


class TaskAnalyzer:
    REASONING_PATTERNS = [
        r"\b(why|explain|reason|logic|proof|calculate|solve|math)",
        r"\b(equation|analysis|analyze|compare|contrast|evaluate|hypothesis)",
        r"\b(how\s+(does|do|can|would|should|could))",
        r"\b(what\s+is\s+the\s+(difference|relationship|connection))",
    ]

    CODE_PATTERNS = [
        r"\b(code|function|bug|debug|python|javascript|typescript)",
        r"\b(program|algorithm|implement|refactor|compile|syntax|api)",
        r"\b(endpoint|variable|class|import|async|await)",
        r"\b(write\s+(a|an|the)\s+(function|program|script))",
        r"\b(how\s+to\s+(implement|write|code|program|build))",
        r"```\w*",
    ]

    CREATIVE_PATTERNS = [
        r"\b(story|poem|creative|write a|draft|imagine|fiction|novel)",
        r"\b(essay|narrative|character|plot|brainstorm)",
    ]

    MULTILINGUAL_PATTERNS = [
        r"[\u0600-\u06FF]",  # Arabic
        r"[\u4E00-\u9FFF]",  # CJK
        r"[\u0400-\u04FF]",  # Cyrillic
        r"[\u3040-\u309F]",  # Hiragana
        r"[\uAC00-\uD7AF]",  # Hangul
    ]

    INSTRUCTION_PATTERNS = [
        r"\b(how\s+to|steps|guide|tutorial|help\s+me)",
        r"\b(walk\s+me\s+through|instructions|directions)",
    ]

    @classmethod
    def analyze(cls, message: str, has_image: bool = False) -> TaskType:
        if has_image:
            return TaskType.vision

        if cls._count_matches(message, cls.CODE_PATTERNS) >= 2:
            return TaskType.code

        if cls._count_matches(message, cls.REASONING_PATTERNS) >= 2:
            return TaskType.reasoning

        if cls._count_matches(message, cls.CREATIVE_PATTERNS) >= 1:
            return TaskType.creative

        if cls._count_matches(message, cls.INSTRUCTION_PATTERNS) >= 1:
            return TaskType.instruction

        if cls._has_multilingual(message):
            return TaskType.multilingual

        if len(message.strip()) < 80:
            return TaskType.fast

        return TaskType.general

    @classmethod
    def _count_matches(cls, message: str, patterns: list[str]) -> int:
        count = 0
        for p in patterns:
            if re.search(p, message, re.IGNORECASE):
                count += 1
        return count

    @classmethod
    def _has_multilingual(cls, message: str) -> bool:
        for p in cls.MULTILINGUAL_PATTERNS:
            if re.search(p, message):
                return True
        return False


class SmartRouter:
    def __init__(self, registry: ModelRegistry | None = None):
        self.registry = registry or get_model_registry()

    def suggest_model(
        self,
        message: str,
        preferred_provider: str | None = None,
        has_image: bool = False,
    ) -> tuple[ModelInfo, TaskType]:
        task_type = TaskAnalyzer.analyze(message, has_image)

        capability = task_type.value
        if task_type == TaskType.general:
            model = self.registry.get_default()
        else:
            model = self.registry.get_best_for_capability(capability, preferred_provider)

        if model is None:
            model = self.registry.get_default()

        return model, task_type

    def get_suggestion_reason(self, task_type: TaskType, model: ModelInfo) -> str:
        reasons = {
            TaskType.reasoning: f"Complex reasoning detected — using {model.name} for optimal analytical performance",
            TaskType.code: f"Code-related query detected — using {model.name} for best code generation quality",
            TaskType.creative: f"Creative task detected — using {model.name} for enhanced creativity",
            TaskType.fast: f"Quick query — using {model.name} for fast response times",
            TaskType.vision: f"Image analysis — using {model.name} for vision capabilities",
            TaskType.multilingual: f"Multilingual query — using {model.name} for language support",
            TaskType.instruction: f"Instruction-following task — using {model.name} for precise execution",
            TaskType.image_generation: f"Image generation — using {model.name}",
            TaskType.general: f"General query — using default {model.name}",
        }
        return reasons.get(task_type, f"Using {model.name} for your query")

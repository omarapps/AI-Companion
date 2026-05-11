from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class SkillBase(ABC):
    name: str = ""
    description: str = ""
    version: str = "1.0.0"
    author: str = "system"

    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        pass

    def get_manifest(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "author": self.author,
            "class": self.__class__.__name__,
        }

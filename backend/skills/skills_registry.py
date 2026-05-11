from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
from typing import Optional

from backend.config import AppConfig
from backend.skills.skill_base import SkillBase
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class SkillsRegistry:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()
        self._skills: dict[str, SkillBase] = {}
        self._skills_dir = Path(__file__).parent / "installed"

    def get_skills_dir(self) -> Path:
        self._skills_dir.mkdir(parents=True, exist_ok=True)
        return self._skills_dir

    def register(self, skill: SkillBase):
        self._skills[skill.name] = skill
        logger.info("skill_registered", name=skill.name)

    def unregister(self, name: str):
        self._skills.pop(name, None)
        logger.info("skill_unregistered", name=name)

    def get_skill(self, name: str) -> Optional[SkillBase]:
        return self._skills.get(name)

    def list_skills(self) -> list[dict]:
        return [s.get_manifest() for s in self._skills.values()]

    def generate_skill_code(self, name: str, description: str, logic: str) -> str:
        return f'''from backend.skills.skill_base import SkillBase

class {name.capitalize()}Skill(SkillBase):
    name = "{name}"
    description = "{description}"
    version = "1.0.0"
    author = "ai-generated"

    async def execute(self, **kwargs) -> str:
        {logic}
'''

    async def install_skill(self, name: str, code: str) -> bool:
        try:
            skills_dir = self.get_skills_dir()
            file_path = skills_dir / f"{name}.py"
            file_path.write_text(code)

            spec = importlib.util.spec_from_file_location(f"backend.skills.installed.{name}", str(file_path))
            if not spec or not spec.loader:
                return False
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and issubclass(attr, SkillBase) and attr is not SkillBase:
                    self.register(attr())
                    return True
            return False
        except Exception as e:
            logger.error("skill_install_failed", name=name, error=str(e))
            return False

    async def generate_and_install(self, name: str, description: str, logic: str) -> Optional[str]:
        code = self.generate_skill_code(name, description, logic)
        success = await self.install_skill(name, code)
        return code if success else None

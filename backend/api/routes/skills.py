from __future__ import annotations

from fastapi import APIRouter, HTTPException
from litellm import acompletion

from backend.config import AppConfig
from backend.skills.skills_registry import SkillsRegistry

router = APIRouter()
registry = SkillsRegistry()

SKILL_GENERATION_PROMPT = """You are a skill generator. Given a user's description, generate Python code for a skill.
The skill must inherit from SkillBase and implement an async execute method.
Return ONLY valid Python code, no markdown.

Skill name: {name}
Description: {description}

The code should follow this structure:
from backend.skills.skill_base import SkillBase

class SkillNameSkill(SkillBase):
    name = "skill_name"
    description = "description"
    version = "1.0.0"
    author = "ai-generated"

    async def execute(self, **kwargs) -> str:
        # Your implementation here
        return "result"
"""


@router.get("/api/skills")
async def list_skills():
    return {"skills": registry.list_skills(), "total": len(registry.list_skills())}


@router.post("/api/skills/generate")
async def generate_skill(body: dict):
    name = body.get("name", "")
    description = body.get("description", "")
    if not name or not description:
        raise HTTPException(status_code=400, detail="Name and description required")
    config = AppConfig()
    if not config.OPENAI_API_KEY:
        raise HTTPException(status_code=503, detail="No LLM configured")
    try:
        prompt = SKILL_GENERATION_PROMPT.format(name=name, description=description)
        response = await acompletion(
            model="openai/gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            api_key=config.OPENAI_API_KEY,
            temperature=0.3, max_tokens=2000,
        )
        code = response.choices[0].message.content or ""
        import re
        m = re.search(r"```(?:python)?\s*([\s\S]*?)```", code)
        if m:
            code = m.group(1).strip()
        code = code.strip()
        result = await registry.generate_and_install(name, description, code)
        if not result:
            raise HTTPException(status_code=500, detail="Failed to install skill")
        return {"name": name, "code": code, "message": f"Skill '{name}' created and installed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/api/skills/{skill_name}")
async def delete_skill(skill_name: str):
    registry.unregister(skill_name)
    return {"deleted": True}

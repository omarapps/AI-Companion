from backend.skills.skill_base import SkillBase

class Hello_world_skillSkill(SkillBase):
    name = "hello_world_skill"
    description = "A skill that outputs 'Hello, World!'"
    version = "1.0.0"
    author = "ai-generated"

    async def execute(self, **kwargs) -> str:
        from backend.skills.skill_base import SkillBase

class Hello_world_skillSkill(SkillBase):
    name = "hello_world_skill"
    description = "A skill that outputs 'Hello, World!'"
    version = "1.0.0"
    author = "ai-generated"

    async def execute(self, **kwargs) -> str:
        return "Hello, World!"

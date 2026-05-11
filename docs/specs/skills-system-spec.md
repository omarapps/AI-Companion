# Skills System Specification — Phase 6

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09

---

## 1. Skills Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    Skills Runtime                         │
│                                                          │
│  ┌─────────────────────────────────────────────────────┐ │
│  │              Skill Registry                         │ │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐           │ │
│  │  │ weather  │ │ currency │ │ news     │  ...       │ │
│  │  │ skill    │ │ skill    │ │ skill    │           │ │
│  │  └──────────┘ └──────────┘ └──────────┘           │ │
│  └──────────────────────┬──────────────────────────────┘ │
│                         │                                │
│  ┌──────────────────────▼──────────────────────────────┐ │
│  │              Skill Executor                         │ │
│  │  • Load manifest → Validate → Execute               │ │
│  │  • Sandboxed subprocess                             │ │
│  │  • Permission checks before execution               │ │
│  │  • Timeout enforcement                              │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
│  ┌─────────────────────────────────────────────────────┐ │
│  │              Skill Generator (LLM)                  │ │
│  │  • Parse user request → Generate manifest + code     │ │
│  │  • Validate generated code                          │ │
│  │  • Test execution in sandbox                        │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

---

## 2. Skill Structure

Each skill lives in `backend/skills/{skill_id}/`:

```
skills/
├── weather/
│   ├── manifest.json        # Skill metadata and config
│   ├── skill.py             # Main execution logic
│   ├── requirements.txt     # Python dependencies (optional)
│   └── README.md            # Documentation
├── currency_converter/
│   ├── manifest.json
│   ├── skill.py
│   └── requirements.txt
└── _template/
    ├── manifest.json
    └── skill.py
```

### 2.1 Manifest Format

```json
{
  "id": "weather",
  "name": "Weather Lookup",
  "name_ar": "حالة الطقس",
  "version": "1.0.0",
  "description": "Get current weather for any city",
  "author": "system",
  "created_at": "2026-05-09T00:00:00Z",
  "status": "active",
  
  "triggers": {
    "keywords": ["weather", "طقس", "حرارة", "جو"],
    "patterns": ["what's the weather in *", "كيف الجو في *"],
    "intent": "weather_lookup"
  },
  
  "inputs": [
    {
      "name": "city",
      "type": "string",
      "required": true,
      "description": "City name"
    }
  ],
  
  "outputs": {
    "type": "text",
    "schema": {
      "temperature": "number",
      "condition": "string",
      "humidity": "number"
    }
  },
  
  "permissions_required": ["web.search"],
  "timeout_seconds": 30,
  "max_memory_mb": 100,
  
  "dependencies": ["requests"],
  
  "safety": {
    "network_access": true,
    "file_access": false,
    "command_execution": false,
    "requires_api_key": "WEATHER_API_KEY"
  }
}
```

### 2.2 Skill Base Class

```python
from abc import ABC, abstractmethod
from typing import Any

class BaseSkill(ABC):
    def __init__(self, config: dict):
        self.config = config
    
    @abstractmethod
    async def execute(self, inputs: dict) -> dict:
        """Execute the skill with given inputs. Return structured output."""
        pass
    
    async def validate_inputs(self, inputs: dict) -> bool:
        """Validate inputs against manifest schema."""
        return True
    
    def get_description(self) -> str:
        """Return skill description for LLM context."""
        return self.config.get("description", "")

# Example: Weather Skill
class WeatherSkill(BaseSkill):
    async def execute(self, inputs: dict) -> dict:
        city = inputs["city"]
        api_key = self.config.get("api_key")
        
        async with aiohttp.ClientSession() as session:
            resp = await session.get(
                f"https://api.openweathermap.org/data/2.5/weather",
                params={"q": city, "appid": api_key, "units": "metric", "lang": "ar"}
            )
            data = await resp.json()
        
        return {
            "temperature": data["main"]["temp"],
            "condition": data["weather"][0]["description"],
            "humidity": data["main"]["humidity"],
            "city": city,
            "summary": f"الطقس في {city}: {data['weather'][0]['description']}, الحرارة {data['main']['temp']}°C"
        }
```

---

## 3. LLM-Based Skill Generation

```python
SKILL_GENERATION_PROMPT = """
Create a Python skill for the following user request:

Request: "{user_request}"

Generate TWO files:

1. manifest.json — following the standard schema with:
   - id, name, description, triggers, inputs, outputs
   - permissions_required, safety settings
   
2. skill.py — a Python class extending BaseSkill with:
   - execute() method implementing the logic
   - Proper error handling
   - Return structured output dict

Available imports: aiohttp, json, datetime, os, re
Available APIs: Any public REST API
DO NOT use: subprocess, os.system, eval, exec, __import__

Return JSON: {"manifest": {...}, "code": "..."}
"""

async def generate_skill(user_request: str) -> tuple[dict, str]:
    result = await llm_router.complete(
        messages=[{"role": "user", "content": SKILL_GENERATION_PROMPT.format(
            user_request=user_request
        )}],
        model="gpt-4o",  # Need strong model for code generation
    )
    
    parsed = json.loads(result.content)
    
    # Validate generated code
    await validate_skill_code(parsed["code"])
    
    return parsed["manifest"], parsed["code"]
```

### 3.1 Code Validation

```python
FORBIDDEN_PATTERNS = [
    r"subprocess\.", r"os\.system", r"os\.popen",
    r"eval\(", r"exec\(", r"__import__\(",
    r"open\(.*(w|a)", r"shutil\.rmtree",
    r"importlib", r"ctypes",
]

async def validate_skill_code(code: str) -> bool:
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, code):
            raise SkillValidationError(f"Forbidden pattern: {pattern}")
    
    # AST parse to check for dangerous constructs
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in ALLOWED_MODULES:
                    raise SkillValidationError(f"Forbidden import: {alias.name}")
    
    return True
```

---

## 4. Skill Executor

```python
class SkillExecutor:
    async def run(self, skill_id: str, inputs: dict, user: User) -> dict:
        manifest = await self.registry.get_manifest(skill_id)
        
        # Permission check
        for perm in manifest.get("permissions_required", []):
            resource, action = perm.split(".")
            result = await permission_guard.check(user, resource, action)
            if not result.allowed:
                raise PermissionDeniedError(f"Skill requires: {perm}")
        
        # Load and execute with timeout
        skill_class = self.registry.load_skill(skill_id)
        skill = skill_class(config=manifest)
        
        try:
            result = await asyncio.wait_for(
                skill.execute(inputs),
                timeout=manifest.get("timeout_seconds", 30)
            )
            
            # Audit log
            await audit.log(user.id, AuditAction.TOOL_USE, details={
                "skill": skill_id, "status": "success"
            })
            
            return result
        except asyncio.TimeoutError:
            raise SkillTimeoutError(f"Skill {skill_id} timed out")
```

---

## 5. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/skills` | List all skills |
| GET | `/api/skills/{id}` | Get skill details |
| POST | `/api/skills` | Install/create a skill |
| POST | `/api/skills/generate` | Generate skill from NL request |
| DELETE | `/api/skills/{id}` | Remove skill |
| POST | `/api/skills/{id}/toggle` | Enable/disable |
| POST | `/api/skills/{id}/execute` | Execute skill manually |
| GET | `/api/skills/{id}/logs` | Execution history |

---

## 6. Database Schema

```sql
CREATE TABLE skills (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    description     TEXT,
    version         TEXT DEFAULT '1.0.0',
    author          TEXT DEFAULT 'user',
    manifest        TEXT NOT NULL,       -- Full JSON manifest
    status          TEXT DEFAULT 'active',  -- active/disabled/error
    fire_count      INTEGER DEFAULT 0,
    last_executed   DATETIME,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE skill_execution_log (
    id              TEXT PRIMARY KEY,
    skill_id        TEXT NOT NULL REFERENCES skills(id),
    user_id         TEXT NOT NULL,
    inputs          TEXT,               -- JSON
    outputs         TEXT,               -- JSON
    success         BOOLEAN DEFAULT 1,
    error           TEXT,
    duration_ms     INTEGER,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_skills_status ON skills(status);
CREATE INDEX idx_skill_log ON skill_execution_log(skill_id, created_at DESC);
```

---

## 7. Configuration

```bash
SKILLS_ENABLED=true
SKILLS_DIR=backend/skills
SKILLS_MAX_TIMEOUT=60
SKILLS_SANDBOX_ENABLED=true
SKILLS_AUTO_INSTALL_DEPS=false    # Require manual dep install
```

from __future__ import annotations

from backend.memory.extraction_engine import ExtractionEngine, MEMORY_COMMAND_PATTERNS


def test_detect_remember_command():
    result = ExtractionEngine.detect_memory_command("تذكر أن اسمي أحمد")
    assert result is not None
    assert result["action"] == "remember"
    assert result["content"] == "اسمي أحمد"

    result = ExtractionEngine.detect_memory_command("remember that I like Python")
    assert result is not None
    assert result["action"] == "remember"
    assert "Python" in result["content"]


def test_detect_forget_command():
    result = ExtractionEngine.detect_memory_command("انس أن عندي كلب")
    assert result is not None
    assert result["action"] == "forget"
    assert "كلب" in result["content"]

    result = ExtractionEngine.detect_memory_command("forget that I have a meeting")
    assert result is not None
    assert result["action"] == "forget"


def test_detect_list_facts_command():
    result = ExtractionEngine.detect_memory_command("ماذا تعرف عني")
    assert result is not None
    assert result["action"] == "list_facts"

    result = ExtractionEngine.detect_memory_command("what do you know about me")
    assert result is not None
    assert result["action"] == "list_facts"


def test_detect_list_tasks_command():
    result = ExtractionEngine.detect_memory_command("ما المهام المفتوحة")
    assert result is not None
    assert result["action"] == "list_tasks"


def test_no_command_for_normal_message():
    result = ExtractionEngine.detect_memory_command("Hello, how are you today?")
    assert result is None

    result = ExtractionEngine.detect_memory_command("Can you help me with my homework?")
    assert result is None


def test_parse_response_valid_json():
    content = '{"facts": [{"category": "personal", "key": "name", "value": "Ahmed", "confidence": 0.9}]}'
    result = ExtractionEngine._parse_response(content)
    assert result is not None
    assert len(result["facts"]) == 1
    assert result["facts"][0]["key"] == "name"


def test_parse_response_json_in_code_block():
    content = '```json\n{"tasks": [{"title": "Review code", "priority": "high"}], "events": []}\n```'
    result = ExtractionEngine._parse_response(content)
    assert result is not None
    assert len(result["tasks"]) == 1
    assert result["tasks"][0]["title"] == "Review code"


def test_parse_response_invalid():
    result = ExtractionEngine._parse_response("not json at all")
    assert result is None


def test_parse_response_empty():
    result = ExtractionEngine._parse_response('{"facts": [], "tasks": [], "events": [], "preferences": []}')
    assert result is not None
    assert len(result["facts"]) == 0

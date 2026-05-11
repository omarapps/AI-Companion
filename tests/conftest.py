from __future__ import annotations

from typing import AsyncGenerator, Generator
import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture
def client() -> Generator:
    with TestClient(app) as c:
        yield c

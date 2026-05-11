from __future__ import annotations

import socket
from typing import Optional

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class OfflineModeManager:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()
        self._offline = False
        self._last_check: Optional[bool] = None

    def _check_connectivity(self, host: str = "8.8.8.8", port: int = 53, timeout: int = 2) -> bool:
        try:
            socket.setdefaulttimeout(timeout)
            socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
            return True
        except (OSError, socket.error):
            return False

    def is_online(self) -> bool:
        result = self._check_connectivity()
        self._offline = not result
        if self._last_check is not None and self._last_check != result:
            if result:
                logger.info("connectivity_restored")
            else:
                logger.info("connectivity_lost")
        self._last_check = result
        return result

    def is_offline(self) -> bool:
        return not self.is_online()

    def get_recommended_model(self, preferred_model: str) -> str:
        if self.is_online():
            return preferred_model
        return "ollama/llama3"

    def get_recommended_provider(self) -> str:
        if self.is_online():
            return "openai"
        return "ollama"

from __future__ import annotations

import json
from typing import Optional

from fastapi import WebSocket
from plyer import notification as toast

from backend.utils.logger import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)
        logger.info("websocket_connected", total=len(self.active))

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)
        logger.info("websocket_disconnected", total=len(self.active))

    async def broadcast(self, payload: dict):
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def send_notification(self, ws: WebSocket, notification: dict):
        try:
            await ws.send_json({"type": "notification", "data": notification})
        except Exception:
            self.disconnect(ws)


manager = ConnectionManager()


def send_toast(title: str, message: str, timeout: int = 5):
    try:
        toast.notify(
            title=title,
            message=message,
            timeout=timeout,
            app_name="AI Companion",
        )
    except Exception as e:
        logger.warning("toast_failed", error=str(e))


async def notify_all(notification: dict):
    payload = {"type": "notification", "data": notification}
    await manager.broadcast(payload)

    send_toast(notification.get("title", ""), notification.get("body", ""))

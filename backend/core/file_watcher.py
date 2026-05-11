from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    HAS_WATCHDOG = True
except ImportError:
    HAS_WATCHDOG = False
    Observer = None
    FileSystemEventHandler = object


class ChangeHandler(FileSystemEventHandler if HAS_WATCHDOG else object):
    def __init__(self, callback):
        self.callback = callback

    def on_modified(self, event):
        if not event.is_directory:
            self.callback("modified", event.src_path)

    def on_created(self, event):
        if not event.is_directory:
            self.callback("created", event.src_path)

    def on_deleted(self, event):
        if not event.is_directory:
            self.callback("deleted", event.src_path)


class FileWatcher:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()
        self._observer = None
        self._dirs = []

    def get_watched_dirs(self) -> list[str]:
        raw = self.config.WATCHED_DIRECTORIES
        if not raw:
            return []
        return [d.strip() for d in raw.split(",") if d.strip() and os.path.isdir(d.strip())]

    def get_watched_exts(self) -> set[str]:
        raw = self.config.WATCHED_EXTENSIONS
        if not raw:
            return set()
        return set(e.strip().lower() for e in raw.split(",") if e.strip())

    def should_watch(self, path: str) -> bool:
        exts = self.get_watched_exts()
        if not exts:
            return True
        return Path(path).suffix.lower() in exts

    def start(self, on_change):
        if not HAS_WATCHDOG:
            logger.warning("watchdog_not_installed")
            return
        if self._observer:
            return
        dirs = self.get_watched_dirs()
        if not dirs:
            return
        self._observer = Observer()
        handler = ChangeHandler(on_change)
        for d in dirs:
            self._observer.schedule(handler, d, recursive=True)
            self._dirs.append(d)
            logger.info("watching_directory", path=d)
        self._observer.start()

    def stop(self):
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=5)
            self._observer = None

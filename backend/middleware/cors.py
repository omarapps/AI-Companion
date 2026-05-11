from __future__ import annotations

from fastapi.middleware.cors import CORSMiddleware

from backend.config import AppConfig


def setup_cors(app, config: AppConfig) -> None:
    origins = [
        origin.strip()
        for origin in config.CORS_ORIGINS.split(",")
        if origin.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

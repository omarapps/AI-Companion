#!/usr/bin/env python3
"""First-time setup script for the Personal AI Companion."""

import os
import sys
from pathlib import Path

REQUIRED_DIRS = [
    "data/db",
    "data/logs",
    "data/uploads",
]


def main():
    project_root = Path(__file__).parent.parent

    print("Setting up Personal AI Companion...\n")

    # Create data directories
    for d in REQUIRED_DIRS:
        path = project_root / d
        path.mkdir(parents=True, exist_ok=True)
        print(f"  ✓ Created {d}")

    # Check .env
    env_file = project_root / ".env"
    env_example = project_root / ".env.example"
    if not env_file.exists() and env_example.exists():
        print("\n  ⚠ No .env file found.")
        print(f"  Run: cp {env_example} {env_file}")
        print("  Then edit .env with your API keys.\n")
    elif env_file.exists():
        print("  ✓ .env file exists")
    else:
        print("  ⚠ No .env.example found")

    print("\nSetup complete!")


if __name__ == "__main__":
    main()

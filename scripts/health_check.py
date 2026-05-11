#!/usr/bin/env python3
"""Health check script for the Personal AI Companion."""

import sys
import urllib.request
import json

BASE_URL = "http://localhost:8000"


def check_health() -> bool:
    try:
        req = urllib.request.Request(f"{BASE_URL}/api/health")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            status = data.get("status")
            version = data.get("version")
            providers = data.get("providers", {})
            print(f"Status: {status}")
            print(f"Version: {version}")
            print(f"Uptime: {data.get('uptime_seconds', 0):.1f}s")
            print("\nProviders:")
            for name, info in providers.items():
                s = info.get("status", "unknown")
                print(f"  {name}: {s}")
            return status == "healthy"
    except Exception as e:
        print(f"Health check failed: {e}")
        return False


def check_models() -> bool:
    try:
        req = urllib.request.Request(f"{BASE_URL}/api/models")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            models = data.get("models", [])
            default = data.get("default_model")
            print(f"\nAvailable Models ({len(models)}):")
            for m in models:
                default_mark = " ★" if m["id"] == default else ""
                print(f"  {m['id']} ({m['provider']}){default_mark}")
            return True
    except Exception as e:
        print(f"Models check failed: {e}")
        return False


if __name__ == "__main__":
    print(f"Checking {BASE_URL}...\n")
    healthy = check_health()
    models_ok = check_models()
    print(f"\n{'='*40}")
    print(f"Health: {'✅ OK' if healthy else '❌ FAILED'}")
    print(f"Models: {'✅ OK' if models_ok else '❌ FAILED'}")
    sys.exit(0 if (healthy and models_ok) else 1)

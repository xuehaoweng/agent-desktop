import json
from pathlib import Path

APP_NAME = "AI Agent"
DB_PATH = Path.home() / ".ai-agent" / "conversations.db"
CONFIG_PATH = Path.home() / ".ai-agent" / "config.json"

DEFAULT_CONFIG = {
    "api_base": "http://localhost:11434/v1",
    "api_key": "",
    "model": "llama3",
    "temperature": 0.7,
    "stream": True,
    "use_mock": True,
    "enable_tools": False,
    "appearance_mode": "System",
}


def ensure_dirs():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def load_config() -> dict:
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            stored = json.load(f)
            merged = DEFAULT_CONFIG.copy()
            merged.update(stored)
            return merged
    return DEFAULT_CONFIG.copy()


def save_config(cfg: dict):
    ensure_dirs()
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

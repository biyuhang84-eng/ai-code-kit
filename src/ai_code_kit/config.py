from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".ai-code-kit"
CONFIG_FILE = CONFIG_DIR / "profiles.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "active": "whitewhale",
    "profiles": {
        "official-anthropic": {
            "protocol": "anthropic",
            "base_url": "https://api.anthropic.com",
            "openai_base_url": "",
            "api_key": "YOUR_OFFICIAL_ANTHROPIC_KEY",
            "default_model": "claude-sonnet-4-5",
        },
        "openrouter": {
            "protocol": "openai",
            "base_url": "https://openrouter.ai/api/v1",
            "openai_base_url": "https://openrouter.ai/api/v1",
            "api_key": "YOUR_OPENROUTER_KEY",
            "default_model": "gpt-5",
        },
        "whitewhale": {
            "protocol": "anthropic",
            "base_url": "https://api.whitewhale.chat",
            "openai_base_url": "https://api.whitewhale.chat/v1",
            "api_key": "YOUR_WHITEWHALE_KEY",
            "default_model": "claude-sonnet-4-5",
        },
    },
}


def init_config(force: bool = False) -> Path:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if CONFIG_FILE.exists() and not force:
        return CONFIG_FILE
    CONFIG_FILE.write_text(
        json.dumps(DEFAULT_CONFIG, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return CONFIG_FILE


def load_config() -> dict[str, Any]:
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            f"配置文件不存在: {CONFIG_FILE}，请先运行 `ai-code-kit init`。"
        )
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))


def save_config(data: dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def get_profile(name: str | None = None) -> tuple[str, dict[str, Any]]:
    cfg = load_config()
    target = name or cfg.get("active")
    profiles = cfg.get("profiles", {})
    if not target or target not in profiles:
        raise KeyError(f"未找到渠道配置: {target}")
    return target, profiles[target]

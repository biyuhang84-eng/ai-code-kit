from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

CLAUDE_DIR = Path.home() / ".claude"
CLAUDE_SETTINGS = CLAUDE_DIR / "settings.json"


def apply_claude_settings(base_url: str, api_key: str) -> tuple[Path, Path | None]:
    CLAUDE_DIR.mkdir(parents=True, exist_ok=True)
    backup_path: Path | None = None
    data: dict[str, Any] = {}

    if CLAUDE_SETTINGS.exists():
        backup_path = CLAUDE_DIR / "settings.json.bak"
        shutil.copy2(CLAUDE_SETTINGS, backup_path)
        try:
            data = json.loads(CLAUDE_SETTINGS.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}

    env_block = data.get("env")
    if not isinstance(env_block, dict):
        env_block = {}

    env_block["ANTHROPIC_BASE_URL"] = base_url.rstrip("/")
    env_block["ANTHROPIC_AUTH_TOKEN"] = api_key
    data["env"] = env_block

    tmp_file = CLAUDE_DIR / "settings.json.tmp"
    tmp_file.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp_file, CLAUDE_SETTINGS)
    return CLAUDE_SETTINGS, backup_path

from __future__ import annotations

import json
from pathlib import Path

from ai_code_kit import claude_settings, config, doctor
from ai_code_kit.bench import BenchResult, format_markdown


def test_config_init_and_get(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "profiles.json")
    path = config.init_config()
    assert path.exists()
    name, profile = config.get_profile("whitewhale")
    assert name == "whitewhale"
    assert profile["protocol"] == "anthropic"


def test_claude_settings_atomic_backup(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(claude_settings, "CLAUDE_DIR", tmp_path)
    monkeypatch.setattr(claude_settings, "CLAUDE_SETTINGS", tmp_path / "settings.json")
    (tmp_path / "settings.json").write_text(json.dumps({"theme": "dark"}), encoding="utf-8")

    target, bak = claude_settings.apply_claude_settings("https://api.whitewhale.chat/", "sk-test")
    assert bak is not None and bak.exists()
    saved = json.loads(target.read_text(encoding="utf-8"))
    assert saved["theme"] == "dark"
    assert saved["env"]["ANTHROPIC_BASE_URL"] == "https://api.whitewhale.chat"
    assert saved["env"]["ANTHROPIC_AUTH_TOKEN"] == "sk-test"


def test_doctor_detects_lowercase_proxy(monkeypatch) -> None:
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:7890")
    report = doctor.run_doctor("demo", {"protocol": "anthropic", "base_url": "https://api.whitewhale.chat", "api_key": "YOUR_KEY"})
    assert any("http_proxy" in line for line in report)


def test_format_markdown_table() -> None:
    md = format_markdown([BenchResult("whitewhale", "anthropic", "claude-sonnet-4-5", "200", 0.85, 3.2, 120, 51.0)])
    assert "| whitewhale | anthropic | `claude-sonnet-4-5` | OK |" in md

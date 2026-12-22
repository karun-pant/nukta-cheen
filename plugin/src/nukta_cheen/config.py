"""Local settings and API keys. Secrets stay outside the repository."""

from __future__ import annotations

import json
import os
from pathlib import Path

from nukta_cheen.paths import config_dir, write_private

DEFAULT_MODELS = {
    "ollama": "qwen3-vl:8b",
    "chatgpt": "",
    "openai": "gpt-4.1",
    "anthropic": "claude-sonnet-4-5",
    "compatible": "",
    "fake": "fake",
}


def settings_path() -> Path:
    return config_dir() / "settings.json"


def keys_path() -> Path:
    return config_dir() / "keys.json"


def default_provider() -> str:
    """Prefer an agentic chat system. Ollama is available, but it is not the default."""
    from nukta_cheen.providers.chatgpt import load_credentials

    record = load_credentials()
    if record and "chatgpt.tokens.use.direct" in record.get("scopes", []):
        return "chatgpt"
    keys = load_keys()
    if keys["anthropic"]:
        return "anthropic"
    if keys["openai"]:
        return "openai"
    return "chatgpt"


def load_settings() -> dict:
    path = settings_path()
    defaults = {
        "provider": os.environ.get("NUKTA_PROVIDER") or default_provider(),
        "model": os.environ.get("NUKTA_MODEL", ""),
        "compatible_base_url": os.environ.get("NUKTA_BASE_URL", ""),
    }
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        defaults.update({key: saved.get(key, defaults[key]) for key in defaults})
        if os.environ.get("NUKTA_PROVIDER"):
            defaults["provider"] = os.environ["NUKTA_PROVIDER"]
        if os.environ.get("NUKTA_MODEL"):
            defaults["model"] = os.environ["NUKTA_MODEL"]
    if not defaults["model"]:
        defaults["model"] = DEFAULT_MODELS.get(defaults["provider"], "")
    return defaults


def save_settings(settings: dict) -> None:
    write_private(settings_path(), json.dumps(settings, indent=2) + "\n")


def load_keys() -> dict:
    path = keys_path()
    saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {
        "openai": os.environ.get("OPENAI_API_KEY") or saved.get("openai", ""),
        "anthropic": os.environ.get("ANTHROPIC_API_KEY") or saved.get("anthropic", ""),
        "compatible": os.environ.get("NUKTA_API_KEY") or saved.get("compatible", ""),
    }


def save_key(kind: str, value: str, base_url: str = "") -> None:
    if kind not in {"openai", "anthropic", "compatible"}:
        raise ValueError("Key kind must be openai, anthropic, or compatible.")
    value = value.strip()
    if not value:
        raise ValueError("API key is empty.")
    saved = json.loads(keys_path().read_text(encoding="utf-8")) if keys_path().exists() else {}
    saved[kind] = value
    write_private(keys_path(), json.dumps(saved, indent=2) + "\n")
    if kind == "compatible" and base_url:
        settings = load_settings()
        settings["compatible_base_url"] = base_url.strip()
        save_settings(settings)

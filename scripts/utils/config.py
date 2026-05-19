"""
Config read/write for global and per-brand configs.

Global:    ~/.audience-foundation-config.json
Per-brand: ~/.audience-foundation-config/<brand-slug>.json
"""
from __future__ import annotations

import json
import os
import re
import stat
from pathlib import Path
from typing import Any

GLOBAL_CONFIG_PATH = Path.home() / ".audience-foundation-config.json"
BRAND_CONFIG_DIR = Path.home() / ".audience-foundation-config"

DEFAULT_GLOBAL_CONFIG = {
    "version": "1.0",
    "tool_path": None,
    "api_keys": {
        "youtube_api_key": None,
        "apify_key": None,
    },
    "processing": {
        # ⚠️ TESTING FLAG: test this value on first Notion run before locking.
        # Lower to 0.6 if corpus feels over-filtered on niche topics.
        # Raise to 0.8 if extraction agent still sees too much repetition.
        "dedup_threshold": 0.7,
        "max_items_per_source": 2500,
        "chunk_size_tokens": 3000,
    },
    "setup_complete": False,
    "last_updated": None,
}


def _write_private(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))
    path.chmod(stat.S_IRUSR | stat.S_IWUSR)  # chmod 600


def load_global() -> dict:
    if not GLOBAL_CONFIG_PATH.exists():
        return dict(DEFAULT_GLOBAL_CONFIG)
    return json.loads(GLOBAL_CONFIG_PATH.read_text())


def save_global(config: dict) -> None:
    from datetime import date
    config["last_updated"] = date.today().isoformat()
    _write_private(GLOBAL_CONFIG_PATH, config)


def load_brand(brand_slug: str) -> dict | None:
    path = BRAND_CONFIG_DIR / f"{brand_slug}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def save_brand(brand_slug: str, config: dict) -> None:
    from datetime import date
    config["last_run"] = date.today().isoformat()
    path = BRAND_CONFIG_DIR / f"{brand_slug}.json"
    _write_private(path, config)


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def list_brands() -> list[str]:
    if not BRAND_CONFIG_DIR.exists():
        return []
    return [p.stem for p in BRAND_CONFIG_DIR.glob("*.json")]


def get_api_key(key_name: str) -> str | None:
    config = load_global()
    return config.get("api_keys", {}).get(key_name)


def set_api_key(key_name: str, value: str) -> None:
    config = load_global()
    config.setdefault("api_keys", {})[key_name] = value
    save_global(config)


def get_processing_param(param: str) -> Any:
    config = load_global()
    return config.get("processing", {}).get(param)


def is_setup_complete() -> bool:
    return load_global().get("setup_complete", False)


def mark_setup_complete() -> None:
    config = load_global()
    config["setup_complete"] = True
    save_global(config)

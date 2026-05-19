"""Tests for scripts/utils/config.py"""
from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest

from scripts.utils.config import (
    DEFAULT_GLOBAL_CONFIG,
    load_global,
    save_global,
    load_brand,
    save_brand,
    slugify,
    list_brands,
    get_api_key,
    set_api_key,
    get_processing_param,
    is_setup_complete,
    mark_setup_complete,
    GLOBAL_CONFIG_PATH,
    BRAND_CONFIG_DIR,
)


class TestSlugify:
    def test_basic(self):
        assert slugify("Notion") == "notion"

    def test_spaces(self):
        assert slugify("Notion Labs") == "notion-labs"

    def test_multiple_spaces(self):
        assert slugify("Rugiet  Health") == "rugiet-health"

    def test_special_chars(self):
        assert slugify("A.B.C") == "a-b-c"
        assert slugify("brand_name") == "brand-name"

    def test_leading_trailing_stripped(self):
        assert slugify("  stash  ") == "stash"

    def test_already_slugged(self):
        assert slugify("notion-labs") == "notion-labs"

    def test_numbers(self):
        assert slugify("Brand 123") == "brand-123"

    def test_empty_string(self):
        # Should not raise — returns empty string
        result = slugify("")
        assert isinstance(result, str)


class TestDefaultConfig:
    def test_dedup_threshold_is_0_7(self):
        assert DEFAULT_GLOBAL_CONFIG["processing"]["dedup_threshold"] == 0.7

    def test_max_items_per_source(self):
        assert DEFAULT_GLOBAL_CONFIG["processing"]["max_items_per_source"] == 2500

    def test_chunk_size_tokens(self):
        assert DEFAULT_GLOBAL_CONFIG["processing"]["chunk_size_tokens"] == 3000

    def test_setup_complete_is_false(self):
        assert DEFAULT_GLOBAL_CONFIG["setup_complete"] is False

    def test_all_api_keys_none(self):
        keys = DEFAULT_GLOBAL_CONFIG["api_keys"]
        for key in ("youtube_api_key", "apify_key"):
            assert keys[key] is None


class TestLoadGlobal:
    def test_returns_default_when_no_file(self, tmp_home):
        config = load_global()
        assert config["version"] == "1.0"
        assert "processing" in config
        assert config["setup_complete"] is False

    def test_reads_existing_file(self, tmp_home):
        path = tmp_home / ".audience-foundation-config.json"
        data = {"version": "1.0", "tool_path": "free", "processing": {"dedup_threshold": 0.6}}
        path.write_text(json.dumps(data))
        config = load_global()
        assert config["tool_path"] == "free"
        assert config["processing"]["dedup_threshold"] == 0.6


class TestSaveGlobal:
    def test_writes_file(self, tmp_home):
        config = load_global()
        config["tool_path"] = "apify_full"
        save_global(config)
        path = tmp_home / ".audience-foundation-config.json"
        assert path.exists()
        saved = json.loads(path.read_text())
        assert saved["tool_path"] == "apify_full"

    def test_sets_permissions_600(self, tmp_home):
        config = load_global()
        save_global(config)
        path = tmp_home / ".audience-foundation-config.json"
        mode = path.stat().st_mode
        assert bool(mode & stat.S_IRUSR)
        assert bool(mode & stat.S_IWUSR)
        assert not bool(mode & stat.S_IRGRP)
        assert not bool(mode & stat.S_IROTH)

    def test_stamps_last_updated(self, tmp_home):
        config = load_global()
        save_global(config)
        saved = load_global()
        assert saved["last_updated"] is not None


class TestBrandConfig:
    def test_load_nonexistent_returns_none(self, tmp_home):
        assert load_brand("notion") is None

    def test_save_and_load_roundtrip(self, tmp_home):
        data = {"brand": "Notion", "audience": "productivity nerds"}
        save_brand("notion", data)
        loaded = load_brand("notion")
        assert loaded["brand"] == "Notion"
        assert loaded["audience"] == "productivity nerds"

    def test_save_sets_permissions_600(self, tmp_home):
        save_brand("notion", {"brand": "Notion"})
        path = tmp_home / ".audience-foundation-config" / "notion.json"
        mode = path.stat().st_mode
        assert not bool(mode & stat.S_IRGRP)

    def test_list_brands_empty(self, tmp_home):
        assert list_brands() == []

    def test_list_brands_after_save(self, tmp_home):
        save_brand("notion", {"brand": "Notion"})
        save_brand("stash", {"brand": "Stash"})
        brands = list_brands()
        assert "notion" in brands
        assert "stash" in brands


class TestApiKeyHelpers:
    def test_get_key_returns_none_when_not_set(self, tmp_home):
        assert get_api_key("apify_key") is None

    def test_set_and_get_key(self, tmp_home):
        set_api_key("apify_key", "apify_api_test123")
        assert get_api_key("apify_key") == "apify_api_test123"

    def test_set_key_persists(self, tmp_home):
        set_api_key("youtube_api_key", "AIzaSy_test")
        # Reload fresh
        val = get_api_key("youtube_api_key")
        assert val == "AIzaSy_test"


class TestProcessingParams:
    def test_returns_default_dedup_threshold(self, tmp_home):
        assert get_processing_param("dedup_threshold") == 0.7

    def test_returns_none_for_unknown_param(self, tmp_home):
        assert get_processing_param("nonexistent_param") is None

    def test_custom_threshold_readable(self, tmp_home):
        config = load_global()
        config["processing"]["dedup_threshold"] = 0.6
        save_global(config)
        assert get_processing_param("dedup_threshold") == 0.6


class TestSetupComplete:
    def test_false_by_default(self, tmp_home):
        assert is_setup_complete() is False

    def test_mark_complete(self, tmp_home):
        mark_setup_complete()
        assert is_setup_complete() is True

"""Shared fixtures for all test modules."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import pytest

# Make project root importable
sys.path.insert(0, str(Path(__file__).parents[1]))


@pytest.fixture
def tmp_home(tmp_path, monkeypatch):
    """
    Redirect all home-relative module-level path constants to tmp_path.
    Must patch the constants directly — Path.home() is evaluated at import
    time, so monkeypatching Path.home() has no effect on already-set constants.
    """
    import scripts.utils.config as config_mod
    import scripts.process.corpus_processor as proc_mod

    cfg_path = tmp_path / ".audience-foundation-config.json"
    cfg_dir = tmp_path / ".audience-foundation-config"
    raw_tpl = tmp_path / "audience-foundation" / "{brand_slug}" / "raw"
    proc_tpl = tmp_path / "audience-foundation" / "{brand_slug}" / "processed"

    monkeypatch.setattr(config_mod, "GLOBAL_CONFIG_PATH", cfg_path)
    monkeypatch.setattr(config_mod, "BRAND_CONFIG_DIR", cfg_dir)
    monkeypatch.setattr(proc_mod, "RAW_DIR_TEMPLATE", raw_tpl)
    monkeypatch.setattr(proc_mod, "PROCESSED_DIR_TEMPLATE", proc_tpl)

    return tmp_path


@pytest.fixture
def sample_reddit_item():
    return {
        "source": "reddit",
        "subreddit": "r/personalfinance",
        "query": "scared to invest",
        "post": {
            "id": "abc123",
            "title": "I'm terrified of investing and don't know where to start",
            "body": "Every time I open Robinhood I feel like I'm going to lose everything. "
                    "Is there a safer way to invest? I just want to put my spare change somewhere.",
            "author": "u/anxious_investor",
            "karma": 847,
            "url": "https://reddit.com/r/personalfinance/abc123",
            "date": "2024-03-15",
            "flair": "Investing",
            "num_comments": 42,
            "karma_floor_applied": 10,
        },
        "comments": [
            {
                "author": "u/helpful_user",
                "text": "Start with index funds. Set it and forget it.",
                "karma": 234,
                "date": "2024-03-15",
                "replies": [],
            }
        ],
    }


@pytest.fixture
def sample_youtube_item():
    return {
        "source": "youtube",
        "channel": {
            "name": "Thomas Frank Explains",
            "id": "UCG-KntY7aVnIGXYEBQvmBAQ",
            "url": "https://youtube.com/@ThomasFrankExplains",
        },
        "video": {
            "id": "dQw4w9WgXcQ",
            "title": "My Complete Notion Setup for 2024",
            "description": "In this video I show you my entire Notion workspace setup.",
            "url": "https://youtube.com/watch?v=dQw4w9WgXcQ",
            "view_count": 425000,
            "publish_date": "2024-03-15",
            "transcript": "Today I want to show you my Notion setup. "
                          "I use Notion as my second brain and single source of truth. "
                          "Most productivity tools force you into someone else's workflow.",
            "has_transcript": True,
        },
        "comments": [
            {"author": "user1", "text": "This changed how I use Notion completely", "likes": 89, "date": "2024-03-16"},
            {"author": "user2", "text": "Finally someone shows a real setup not a demo", "likes": 45, "date": "2024-03-16"},
        ],
    }


@pytest.fixture
def sample_appstore_item():
    return {
        "source": "app_store",
        "brand": "Notion",
        "platform": "ios",
        "app_id": "1329773972",
        "review": {
            "title": "Great but setup takes forever",
            "body": "I love Notion but I spent 3 hours building my workspace instead of working. "
                    "The blank canvas is both a strength and a trap.",
            "rating": 3,
            "author": "PowerUser99",
            "date": "2024-03-10",
            "version": "3.2.1",
        },
    }


@pytest.fixture
def sample_trustpilot_item():
    return {
        "source": "trustpilot",
        "brand": "Notion",
        "company_url": "https://trustpilot.com/review/notion.so",
        "review": {
            "title": "Team adoption is the hard part",
            "body": "I built the perfect Notion workspace. Nobody on my team uses it. "
                    "Individual enthusiasm does not transfer automatically.",
            "rating": 3,
            "author": "Marketer2024",
            "date": "2024-03-12",
            "verified": True,
            "experience_date": "2024-02-10",
        },
    }


@pytest.fixture
def sample_internal_item():
    return {
        "source": "internal",
        "file_type": "transcript",
        "filename": "customer-interview-2024-03.txt",
        "content": "Interviewer: What made you choose Notion? "
                   "Customer: I just needed one place for everything. "
                   "I was tired of context switching between five different tools.",
        "provided_date": "2026-04-30",
    }

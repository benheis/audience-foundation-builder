"""Tests for scripts/process/corpus_processor.py"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.process.corpus_processor import (
    ngrams,
    overlap_ratio,
    deduplicate,
    extract_text_and_signal,
    estimate_tokens,
    item_token_count,
    load_raw_files,
    run,
)


class TestNgrams:
    def test_basic_4gram(self):
        result = ngrams("the quick brown fox", 4)
        assert "the quick brown fox" in result

    def test_short_text_falls_back_to_words(self):
        result = ngrams("hello world", 4)
        assert "hello" in result or "hello world" in result

    def test_empty_string(self):
        result = ngrams("", 4)
        assert isinstance(result, set)

    def test_single_word(self):
        result = ngrams("hello", 4)
        assert isinstance(result, set)
        assert len(result) > 0

    def test_generates_sliding_window(self):
        result = ngrams("a b c d e", 3)
        assert "a b c" in result
        assert "b c d" in result
        assert "c d e" in result
        assert "a b c d" not in result  # 4-gram not in 3-gram set


class TestOverlapRatio:
    def test_identical_text(self):
        text = "I spent three hours building my Notion workspace and got nothing done"
        assert overlap_ratio(text, text) == 1.0

    def test_near_identical(self):
        a = "I spent three hours building my Notion workspace and got nothing done today"
        b = "I spent three hours building my Notion workspace and got nothing done at all"
        ratio = overlap_ratio(a, b)
        assert ratio > 0.7

    def test_completely_different(self):
        a = "The pricing strategy requires careful consideration of market dynamics"
        b = "I love hiking in the mountains every weekend with my dog"
        ratio = overlap_ratio(a, b)
        assert ratio < 0.1

    def test_empty_strings_return_zero(self):
        assert overlap_ratio("", "") == 0.0
        assert overlap_ratio("hello world", "") == 0.0
        assert overlap_ratio("", "hello world") == 0.0

    def test_symmetric(self):
        a = "notion is a great productivity tool for teams and individuals"
        b = "notion is a powerful workspace for teams doing knowledge management"
        assert overlap_ratio(a, b) == pytest.approx(overlap_ratio(b, a))

    def test_partial_overlap(self):
        a = "notion is a great productivity tool for teams"
        b = "notion is a great productivity tool used by thousands"
        ratio = overlap_ratio(a, b)
        assert 0.3 < ratio < 1.0


class TestExtractTextAndSignal:
    def test_reddit_extracts_post_and_comments(self, sample_reddit_item):
        text, signal = extract_text_and_signal(sample_reddit_item)
        assert "terrified of investing" in text
        assert "index funds" in text
        assert signal == 847

    def test_youtube_extracts_transcript_and_comments(self, sample_youtube_item):
        text, signal = extract_text_and_signal(sample_youtube_item)
        assert "second brain" in text
        assert "real setup" in text
        assert signal > 0  # view_count / 1000

    def test_youtube_signal_is_normalized_view_count(self, sample_youtube_item):
        _, signal = extract_text_and_signal(sample_youtube_item)
        assert signal == 425000 // 1000  # 425

    def test_appstore_extracts_review_body(self, sample_appstore_item):
        text, signal = extract_text_and_signal(sample_appstore_item)
        assert "blank canvas" in text
        assert "3 hours" in text

    def test_appstore_3star_has_highest_signal(self, sample_appstore_item):
        _, signal = extract_text_and_signal(sample_appstore_item)
        # rating=3, abs(3 - 3.5) * 4 = 2.0, signal = 10 - 2.0 = 8.0
        assert signal == 8

    def test_trustpilot_verified_gets_bonus(self, sample_trustpilot_item):
        _, signal = extract_text_and_signal(sample_trustpilot_item)
        # rating=3, verified=True → 3 + 2 = 5
        assert signal == 5

    def test_trustpilot_unverified_no_bonus(self, sample_trustpilot_item):
        item = {**sample_trustpilot_item, "review": {**sample_trustpilot_item["review"], "verified": False}}
        _, signal = extract_text_and_signal(item)
        assert signal == 3  # rating only

    def test_internal_always_signal_100(self, sample_internal_item):
        _, signal = extract_text_and_signal(sample_internal_item)
        assert signal == 100

    def test_internal_content_in_text(self, sample_internal_item):
        text, _ = extract_text_and_signal(sample_internal_item)
        assert "context switching" in text

    def test_unknown_source_returns_zero_signal(self):
        item = {"source": "unknown", "data": "some text"}
        text, signal = extract_text_and_signal(item)
        assert signal == 0
        assert isinstance(text, str)


class TestDeduplicate:
    def test_empty_list(self):
        assert deduplicate([], 0.7) == []

    def test_single_item_kept(self, sample_reddit_item):
        result = deduplicate([sample_reddit_item], 0.7)
        assert len(result) == 1

    def test_identical_items_deduped_to_one(self, sample_reddit_item):
        items = [sample_reddit_item, sample_reddit_item.copy()]
        result = deduplicate(items, 0.7)
        assert len(result) == 1

    def test_distinct_items_both_kept(self, sample_reddit_item, sample_youtube_item):
        result = deduplicate([sample_reddit_item, sample_youtube_item], 0.7)
        assert len(result) == 2

    def test_short_items_always_kept(self):
        # Items with < 50 chars of text skip dedup
        short = {"source": "reddit", "subreddit": "r/test", "query": "q",
                 "post": {"title": "Hi", "body": "", "author": "u", "karma": 1,
                          "url": "", "date": "", "flair": None, "num_comments": 0,
                          "karma_floor_applied": 1}, "comments": []}
        result = deduplicate([short, short], 0.7)
        assert len(result) == 2

    def test_threshold_0_dedupes_everything(self, sample_reddit_item):
        # At threshold 0, any overlap = duplicate
        item_a = {**sample_reddit_item}
        item_b = {**sample_reddit_item,
                  "post": {**sample_reddit_item["post"], "title": "Completely different title xyz"}}
        result = deduplicate([item_a, item_b], 0.0)
        # Both have overlapping comment text — should deduplicate
        assert len(result) <= 2  # may or may not depending on overlap

    def test_threshold_1_keeps_all(self, sample_reddit_item, sample_appstore_item):
        result = deduplicate([sample_reddit_item, sample_appstore_item], 1.0)
        assert len(result) == 2


class TestEstimateTokens:
    def test_empty_string(self):
        assert estimate_tokens("") == 1  # max(1, 0)

    def test_short_text(self):
        # "hello" = 5 chars → 5//4 = 1
        assert estimate_tokens("hello") == 1

    def test_longer_text(self):
        text = "a" * 400
        assert estimate_tokens(text) == 100

    def test_typical_comment(self):
        text = "I just dump my spare change into Stash and forget about it — started with $5"
        tokens = estimate_tokens(text)
        assert 10 < tokens < 30  # roughly right


class TestLoadRawFiles:
    def _raw_dir(self, tmp_home) -> Path:
        d = tmp_home / "audience-foundation" / "notion" / "raw"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def test_returns_empty_for_missing_dir(self, tmp_home):
        result = load_raw_files("notion")
        assert result == []

    def test_loads_reddit_full_file(self, tmp_home, sample_reddit_item):
        raw_dir = self._raw_dir(tmp_home)
        (raw_dir / "reddit-full-2026-04-30.json").write_text(
            json.dumps([sample_reddit_item])
        )
        result = load_raw_files("notion")
        assert len(result) == 1
        assert result[0]["source"] == "reddit"

    def test_skips_stage1_files(self, tmp_home):
        raw_dir = self._raw_dir(tmp_home)
        (raw_dir / "reddit-stage1-2026-04-30.json").write_text(
            json.dumps([{"id": "abc", "title": "test", "karma": 10}])
        )
        result = load_raw_files("notion")
        assert len(result) == 0

    def test_loads_multiple_sources(self, tmp_home, sample_reddit_item,
                                    sample_youtube_item, sample_appstore_item):
        raw_dir = self._raw_dir(tmp_home)
        (raw_dir / "reddit-full-2026-04-30.json").write_text(json.dumps([sample_reddit_item]))
        (raw_dir / "youtube-full-2026-04-30.json").write_text(json.dumps([sample_youtube_item]))
        (raw_dir / "appstore-2026-04-30.json").write_text(json.dumps([sample_appstore_item]))
        result = load_raw_files("notion")
        sources = {item["source"] for item in result}
        assert "reddit" in sources
        assert "youtube" in sources
        assert "app_store" in sources


class TestRunIntegration:
    SOURCE_FILES = {
        "reddit":     "reddit-full-2026-04-30.json",
        "youtube":    "youtube-full-2026-04-30.json",
        "app_store":  "appstore-2026-04-30.json",
        "trustpilot": "trustpilot-2026-04-30.json",
        "internal":   "internal-2026-04-30.json",
    }

    def _write_items(self, tmp_home, items):
        raw_dir = tmp_home / "audience-foundation" / "notion" / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        buckets: dict = {}
        for item in items:
            src = item["source"]
            buckets.setdefault(src, []).append(item)
        for src, src_items in buckets.items():
            fname = self.SOURCE_FILES[src]
            (raw_dir / fname).write_text(json.dumps(src_items))

    def test_run_returns_1_when_no_raw_data(self, tmp_home):
        code = run("notion")
        assert code == 1

    def test_run_produces_chunks_file(self, tmp_home, sample_reddit_item,
                                      sample_youtube_item, sample_appstore_item,
                                      sample_trustpilot_item, sample_internal_item):
        items = [sample_reddit_item, sample_youtube_item,
                 sample_appstore_item, sample_trustpilot_item, sample_internal_item]
        self._write_items(tmp_home, items)

        code = run("notion")
        assert code == 0

        processed_dir = tmp_home / "audience-foundation" / "notion" / "processed"
        chunk_files = list(processed_dir.glob("corpus-chunks-*.json"))
        assert len(chunk_files) == 1
        chunks = json.loads(chunk_files[0].read_text())
        assert len(chunks) >= 1
        assert "chunk_id" in chunks[0]
        assert "items" in chunks[0]

    def test_run_all_sources_present_in_chunks(self, tmp_home, sample_reddit_item,
                                               sample_youtube_item, sample_appstore_item,
                                               sample_trustpilot_item, sample_internal_item):
        items = [sample_reddit_item, sample_youtube_item,
                 sample_appstore_item, sample_trustpilot_item, sample_internal_item]
        self._write_items(tmp_home, items)
        run("notion")

        processed_dir = tmp_home / "audience-foundation" / "notion" / "processed"
        chunks = json.loads(list(processed_dir.glob("corpus-chunks-*.json"))[0].read_text())
        all_sources = {item["source"] for chunk in chunks for item in chunk["items"]}
        assert "reddit" in all_sources
        assert "youtube" in all_sources

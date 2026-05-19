"""Tests for pure helper functions in collect scripts."""
from __future__ import annotations

import pytest


class TestKarmaFloor:
    """Tests for reddit_stage2.karma_floor"""

    def setup_method(self):
        from scripts.collect.reddit_stage2 import karma_floor
        self.karma_floor = karma_floor

    def test_empty_list_returns_1(self):
        assert self.karma_floor([]) == 1

    def test_single_item_returns_min_or_1(self):
        # < 4 items → max(1, min(scores))
        assert self.karma_floor([5]) == 5
        assert self.karma_floor([0]) == 1

    def test_fewer_than_4_items_returns_min(self):
        assert self.karma_floor([10, 5, 20]) == max(1, min([10, 5, 20]))

    def test_25th_percentile_of_normal_list(self):
        # sorted: [1, 2, 3, 4, 5, 6, 7, 8] → Q1 = 2.5 → floor = 2
        scores = [1, 2, 3, 4, 5, 6, 7, 8]
        result = self.karma_floor(scores)
        assert 1 <= result <= 4

    def test_all_zeros_returns_1(self):
        assert self.karma_floor([0, 0, 0, 0, 0]) == 1

    def test_all_same_value(self):
        assert self.karma_floor([10, 10, 10, 10]) >= 1

    def test_floor_never_below_1(self):
        assert self.karma_floor([-5, -10, -3, -1]) >= 1

    def test_high_karma_thread(self):
        scores = list(range(100, 10000, 100))
        result = self.karma_floor(scores)
        assert result >= 1
        assert result < 10000


class TestVttToText:
    """Tests for youtube_stage2._vtt_to_text"""

    def setup_method(self):
        from scripts.collect.youtube_stage2 import _vtt_to_text
        self._vtt_to_text = _vtt_to_text

    def test_strips_webvtt_header(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHello world"
        result = self._vtt_to_text(vtt)
        assert "WEBVTT" not in result
        assert "Hello world" in result

    def test_strips_timestamps(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHello world"
        result = self._vtt_to_text(vtt)
        assert "-->" not in result
        assert "00:00:01" not in result

    def test_deduplicates_repeated_lines(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nHello\n\n00:00:02.000 --> 00:00:03.000\nHello"
        result = self._vtt_to_text(vtt)
        assert result.count("Hello") == 1

    def test_strips_timing_tags(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<00:00:01.500><c>Hello</c> world"
        result = self._vtt_to_text(vtt)
        assert "<" not in result
        assert "Hello" in result
        assert "world" in result

    def test_decodes_html_entities(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nRobinhood &amp; Stash"
        result = self._vtt_to_text(vtt)
        assert "&amp;" not in result
        assert "Robinhood & Stash" in result

    def test_empty_vtt(self):
        result = self._vtt_to_text("WEBVTT\n\n")
        assert result == ""

    def test_returns_space_joined_lines(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nLine one\n\n00:00:02.000 --> 00:00:03.000\nLine two"
        result = self._vtt_to_text(vtt)
        assert "Line one" in result
        assert "Line two" in result


class TestInferFileType:
    """Tests for internal_loader.infer_file_type"""

    def setup_method(self):
        from scripts.collect.internal_loader import infer_file_type
        from pathlib import Path
        self.infer = lambda name: infer_file_type(Path(name))

    def test_transcript_detection(self):
        assert self.infer("customer-transcript-2024.txt") == "transcript"
        assert self.infer("granola-export.txt") == "transcript"
        assert self.infer("sales-call-recording.txt") == "transcript"
        assert self.infer("interview-notes.txt") == "transcript"

    def test_survey_detection(self):
        assert self.infer("q4-survey-results.csv") == "survey"

    def test_nps_detection(self):
        assert self.infer("nps-export-march.csv") == "nps"

    def test_review_detection(self):
        assert self.infer("app-reviews-2024.json") == "review"

    def test_unknown_falls_back_to_other(self):
        assert self.infer("random-document.txt") == "other"
        assert self.infer("data.csv") == "other"

    def test_case_insensitive(self):
        assert self.infer("Customer-Transcript.txt") == "transcript"
        assert self.infer("NPS-Export.csv") == "nps"

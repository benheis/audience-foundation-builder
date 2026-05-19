#!/usr/bin/env python3
"""
YouTube Stage 2 — transcripts + comments for agent-selected video IDs.

For each selected video:
  - Pulls transcript via yt-dlp (handles both user-submitted and
    auto-generated captions; raw text, no timestamps)
  - Pulls top-level comments via YouTube Data API v3 (>5 likes)
  - Pulls full description + metadata

Output: ~/audience-foundation/<brand-slug>/raw/youtube-full-YYYY-MM-DD.json
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import load_brand, get_api_key
from scripts.utils.progress import section, ok, warn, error, progress


OUTPUT_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "raw"
COMMENTS_PER_VIDEO = 200
MIN_COMMENT_LIKES = 5


def fetch_transcript(video_id: str) -> str | None:
    """Pull transcript via yt-dlp as raw text (no timestamps)."""
    url = f"https://youtube.com/watch?v={video_id}"
    with tempfile.TemporaryDirectory() as tmp:
        output_template = str(Path(tmp) / "%(id)s.%(ext)s")
        result = subprocess.run(
            [
                "yt-dlp",
                "--write-auto-sub",
                "--write-sub",
                "--sub-format", "vtt",
                "--sub-lang", "en",
                "--skip-download",
                "--no-warnings",
                "-o", output_template,
                url,
            ],
            capture_output=True,
            text=True,
        )

        vtt_files = list(Path(tmp).glob("*.vtt"))
        if not vtt_files:
            return None

        raw = vtt_files[0].read_text(encoding="utf-8", errors="replace")
        return _vtt_to_text(raw)


def _vtt_to_text(vtt: str) -> str:
    """Strip VTT markup, deduplicate caption lines, return clean prose."""
    import re
    lines = vtt.splitlines()
    seen = set()
    text_lines = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("WEBVTT") or "-->" in line:
            continue
        # strip timing tags like <00:00:01.000>
        line = re.sub(r"<[^>]+>", "", line)
        line = re.sub(r"&amp;", "&", line)
        line = re.sub(r"&lt;", "<", line)
        line = re.sub(r"&gt;", ">", line)
        line = line.strip()
        if line and line not in seen:
            seen.add(line)
            text_lines.append(line)
    return " ".join(text_lines)


def fetch_comments(youtube, video_id: str) -> list[dict]:  # noqa: F821
    comments = []
    page_token = None

    while len(comments) < COMMENTS_PER_VIDEO:
        try:
            kwargs = dict(
                part="snippet",
                videoId=video_id,
                order="relevance",
                maxResults=min(100, COMMENTS_PER_VIDEO - len(comments)),
                textFormat="plainText",
            )
            if page_token:
                kwargs["pageToken"] = page_token

            resp = youtube.commentThreads().list(**kwargs).execute()
        except Exception as e:
            warn(f"Comment fetch failed for {video_id}: {e}")
            break

        for item in resp.get("items", []):
            top = item["snippet"]["topLevelComment"]["snippet"]
            likes = top.get("likeCount", 0)
            if likes < MIN_COMMENT_LIKES:
                continue
            comments.append({
                "author": top.get("authorDisplayName", ""),
                "text": top.get("textDisplay", ""),
                "likes": likes,
                "date": top.get("publishedAt", "")[:10],
            })

        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    return comments


def fetch_video_metadata(youtube, video_id: str) -> dict | None:
    try:
        resp = youtube.videos().list(
            part="snippet,statistics",
            id=video_id,
        ).execute()
        items = resp.get("items", [])
        if not items:
            return None
        item = items[0]
        snippet = item["snippet"]
        stats = item.get("statistics", {})
        return {
            "id": video_id,
            "title": snippet.get("title", ""),
            "description": snippet.get("description", ""),
            "channel_name": snippet.get("channelTitle", ""),
            "channel_id": snippet.get("channelId", ""),
            "url": f"https://youtube.com/watch?v={video_id}",
            "view_count": int(stats.get("viewCount", 0)),
            "publish_date": snippet.get("publishedAt", "")[:10],
        }
    except Exception as e:
        warn(f"Metadata fetch failed for {video_id}: {e}")
        return None


def run(brand_slug: str) -> int:
    section("YouTube Stage 2 — Fetching transcripts + comments")

    api_key = get_api_key("youtube_api_key")
    if not api_key:
        error("YouTube API key not configured.")
        return 1

    brand_config = load_brand(brand_slug)
    if not brand_config:
        error(f"No brand config found for '{brand_slug}'.")
        return 1

    selected_ids = brand_config.get("stage1_selections", {}).get("youtube_video_ids", [])
    if not selected_ids:
        error("No YouTube video IDs in stage1_selections. Complete the agent checkpoint first.")
        return 1

    from googleapiclient.discovery import build
    youtube = build("youtube", "v3", developerKey=api_key)

    results = []
    for i, video_id in enumerate(selected_ids):
        meta = fetch_video_metadata(youtube, video_id)
        if not meta:
            warn(f"Skipping {video_id} — could not fetch metadata.")
            continue

        transcript = fetch_transcript(video_id)
        if not transcript:
            warn(f"No transcript available for '{meta['title']}' — using title + description only.")

        comments = fetch_comments(youtube, video_id)

        # Output schema (nested — not flat):
        #   item["source"]               = "youtube"
        #   item["channel"]["name"]      = channel display name
        #   item["channel"]["id"]        = YouTube channel ID
        #   item["channel"]["url"]       = channel URL
        #   item["video"]["id"]          = video ID
        #   item["video"]["title"]       = video title
        #   item["video"]["description"] = full description text
        #   item["video"]["url"]         = watch URL
        #   item["video"]["view_count"]  = integer view count
        #   item["video"]["publish_date"] = "YYYY-MM-DD"
        #   item["video"]["transcript"]  = clean prose string or None
        #   item["video"]["has_transcript"] = bool
        #   item["comments"]             = list of {author, text, likes, date}
        results.append({
            "source": "youtube",
            "channel": {
                "name": meta["channel_name"],
                "id": meta["channel_id"],
                "url": f"https://youtube.com/channel/{meta['channel_id']}",
            },
            "video": {
                "id": meta["id"],
                "title": meta["title"],
                "description": meta["description"],
                "url": meta["url"],
                "view_count": meta["view_count"],
                "publish_date": meta["publish_date"],
                "transcript": transcript,
                "has_transcript": transcript is not None,
            },
            "comments": comments,
        })

        progress(
            "YouTube",
            f"{i+1}/{len(selected_ids)}",
            f"'{meta['title'][:50]}' → transcript={'yes' if transcript else 'no'}, "
            f"{len(comments)} comments",
        )

    output_dir = Path(str(OUTPUT_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"youtube-full-{date.today().isoformat()}.json"
    output_path.write_text(json.dumps(results, indent=2))

    total_comments = sum(len(r["comments"]) for r in results)
    has_transcripts = sum(1 for r in results if r["video"]["has_transcript"])
    ok(
        f"YouTube Stage 2 complete — {len(results)} videos "
        f"({has_transcripts} with transcripts), "
        f"{total_comments} comments → {output_path}"
    )
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python youtube_stage2.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

#!/usr/bin/env python3
"""
YouTube Stage 1 — video titles + view counts per confirmed creator.

For each confirmed creator, pulls their video list sorted by view count.
No transcripts, no comments — just enough metadata for the agent to
make relevance-based selection decisions.

Output: ~/audience-foundation/<brand-slug>/raw/youtube-stage1-YYYY-MM-DD.json
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import load_global, load_brand, get_api_key
from scripts.utils.progress import section, ok, warn, error, progress


OUTPUT_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "raw"
VIDEOS_PER_CREATOR = 50  # fetch top 50, agent selects from these
CUTOFF_MONTHS = 36       # only consider videos from last 3 years


def build_youtube_client(api_key: str):
    from googleapiclient.discovery import build
    return build("youtube", "v3", developerKey=api_key)


def get_channel_id(youtube, handle_or_url: str) -> str | None:
    """Resolve a channel handle/URL to a channel ID."""
    handle = handle_or_url.split("@")[-1].split("/")[0].strip()
    try:
        resp = youtube.search().list(
            part="snippet",
            q=f"@{handle}",
            type="channel",
            maxResults=1,
        ).execute()
        items = resp.get("items", [])
        if items:
            return items[0]["snippet"]["channelId"]
    except Exception as e:
        warn(f"Could not resolve channel for '{handle_or_url}': {e}")
    return None


def fetch_creator_videos(youtube, creator: dict) -> list[dict]:
    channel_url = creator.get("url", "")
    channel_name = creator.get("name", channel_url)

    channel_id = get_channel_id(youtube, channel_url)
    if not channel_id:
        warn(f"Skipping {channel_name} — could not resolve channel ID.")
        return []

    cutoff = datetime(
        date.today().year - (CUTOFF_MONTHS // 12),
        date.today().month,
        1,
        tzinfo=timezone.utc,
    ).isoformat().replace("+00:00", "Z")

    try:
        search_resp = youtube.search().list(
            part="id,snippet",
            channelId=channel_id,
            order="viewCount",
            type="video",
            publishedAfter=cutoff,
            maxResults=VIDEOS_PER_CREATOR,
        ).execute()
    except Exception as e:
        warn(f"Failed to fetch videos for {channel_name}: {e}")
        return []

    video_ids = [item["id"]["videoId"] for item in search_resp.get("items", [])]
    if not video_ids:
        return []

    try:
        details_resp = youtube.videos().list(
            part="snippet,statistics",
            id=",".join(video_ids),
        ).execute()
    except Exception as e:
        warn(f"Failed to fetch video details for {channel_name}: {e}")
        return []

    videos = []
    for item in details_resp.get("items", []):
        snippet = item["snippet"]
        stats = item.get("statistics", {})
        videos.append({
            "id": item["id"],
            "title": snippet.get("title", ""),
            "description": snippet.get("description", "")[:500],  # truncated for stage 1
            "channel_name": channel_name,
            "channel_id": channel_id,
            "channel_url": channel_url,
            "subscriber_count": creator.get("subscriber_count"),
            "publish_date": snippet.get("publishedAt", "")[:10],
            "view_count": int(stats.get("viewCount", 0)),
            "comment_count": int(stats.get("commentCount", 0)),
            "url": f"https://youtube.com/watch?v={item['id']}",
        })

    return sorted(videos, key=lambda v: v["view_count"], reverse=True)


def run(brand_slug: str) -> int:
    section("YouTube Stage 1 — Collecting video titles + view counts")

    api_key = get_api_key("youtube_api_key")
    if not api_key:
        error("YouTube API key not configured. Run setup_youtube.py first.")
        return 1

    brand_config = load_brand(brand_slug)
    if not brand_config:
        error(f"No brand config found for '{brand_slug}'. Run setup first.")
        return 1

    creators = brand_config.get("confirmed_creators", [])
    if not creators:
        error("No confirmed creators in brand config.")
        return 1

    youtube = build_youtube_client(api_key)

    all_videos = []
    for i, creator in enumerate(creators):
        name = creator.get("name", creator.get("url", f"creator-{i}"))
        videos = fetch_creator_videos(youtube, creator)
        all_videos.extend(videos)
        progress(
            "YouTube",
            f"{i+1}/{len(creators)}",
            f"{name} → {len(videos)} videos",
        )

    output_dir = Path(str(OUTPUT_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"youtube-stage1-{date.today().isoformat()}.json"
    output_path.write_text(json.dumps(all_videos, indent=2))

    ok(f"YouTube Stage 1 complete — {len(all_videos)} videos → {output_path}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python youtube_stage1.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

#!/usr/bin/env python3
"""
Reddit Stage 1 — post titles + karma per subreddit × query via Apify.

Uses automation-lab/reddit-scraper with includeComments=false for a fast,
low-cost metadata pass. The agent uses this output to decide which posts
are worth deep-pulling in Stage 2.

Output: ~/audience-foundation/<brand-slug>/raw/reddit-stage1-YYYY-MM-DD.json
"""

from __future__ import annotations

import json
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import get_api_key, load_brand
from scripts.utils.progress import section, ok, warn, error, progress

ACTOR_ID = "automation-lab/reddit-scraper"
OUTPUT_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "raw"
POSTS_PER_SOURCE = 100


def _parse_date(value: str | None) -> str:
    if not value:
        return ""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except Exception:
        return value[:10] if value else ""


def fetch_subreddit(client, subreddit: str, queries: list[str]) -> list[dict]:
    sub_name = subreddit.lstrip("r/").lstrip("/")
    results = []
    try:
        # Build search URLs for each query — one URL per (subreddit × query) pair
        search_urls = [
            f"https://www.reddit.com/r/{sub_name}/search/?q={q.replace(' ', '+')}&sort=top&t=year"
            for q in queries
        ]
        run = client.actor(ACTOR_ID).call(run_input={
            "urls": search_urls,
            "maxPostsPerSource": POSTS_PER_SOURCE,
            "includeComments": False,
        })
        for item in client.dataset(run["defaultDatasetId"]).iterate_items():
            results.append({
                "id": item.get("id") or item.get("postId", ""),
                "title": item.get("title", ""),
                "karma": item.get("score", 0),
                "url": item.get("url", ""),
                "date": _parse_date(item.get("createdAt")),
                "flair": item.get("flair") or item.get("category", ""),
                "subreddit": f"r/{sub_name}",
                "num_comments": item.get("numberOfComments") or item.get("commentCount", 0),
            })
    except Exception as e:
        warn(f"Failed to fetch r/{sub_name}: {e}")
    return results


def run(brand_slug: str) -> int:
    section("Reddit Stage 1 — Collecting post titles + karma")

    apify_key = get_api_key("apify_key")
    if not apify_key:
        error("Apify API key not configured. Run scripts/setup/setup_apify.py first.")
        return 1

    brand_config = load_brand(brand_slug)
    if not brand_config:
        error(f"No brand config found for '{brand_slug}'. Run setup first.")
        return 1

    subreddits = brand_config.get("confirmed_subreddits", [])
    queries = brand_config.get("search_queries", [])

    if not subreddits:
        error("No subreddits confirmed in brand config.")
        return 1
    if not queries:
        error("No search queries in brand config.")
        return 1

    from apify_client import ApifyClient
    client = ApifyClient(apify_key)

    all_posts = []
    for i, subreddit in enumerate(subreddits):
        posts = fetch_subreddit(client, subreddit, queries)
        all_posts.extend(posts)
        progress(
            "Reddit",
            f"{i + 1}/{len(subreddits)}",
            f"{subreddit} → {len(posts)} posts",
        )

    output_dir = Path(str(OUTPUT_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"reddit-stage1-{date.today().isoformat()}.json"
    output_path.write_text(json.dumps(all_posts, indent=2))

    ok(f"Reddit Stage 1 complete — {len(all_posts)} posts → {output_path}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python reddit_stage1.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

#!/usr/bin/env python3
"""
Reddit Stage 2 — full posts + comments for agent-selected post IDs via Apify.

Uses automation-lab/reddit-scraper with includeComments=true. Applies the
same karma floor post-processing as the previous PRAW implementation — 25th
percentile of a thread's comment karma scores, minimum 1.

Output: ~/audience-foundation/<brand-slug>/raw/reddit-full-YYYY-MM-DD.json
"""

from __future__ import annotations

import json
import sys
from datetime import date, datetime
from pathlib import Path
from statistics import quantiles

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import get_api_key, load_brand
from scripts.utils.progress import section, ok, warn, error, progress

ACTOR_ID = "automation-lab/reddit-scraper"
OUTPUT_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "raw"
MAX_COMMENTS_PER_POST = 200
COMMENT_DEPTH = 3


def karma_floor(karma_scores: list[int]) -> int:
    """25th percentile of a comment thread's karma scores, minimum 1."""
    if not karma_scores:
        return 1
    if len(karma_scores) < 4:
        return max(1, min(karma_scores))
    return max(1, int(quantiles(karma_scores, n=4)[0]))


def _parse_date(value: str | None) -> str:
    if not value:
        return ""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except Exception:
        return value[:10] if value else ""


def _build_comment_tree(raw_comments: list[dict], floor: int) -> list[dict]:
    """
    Apify returns comments as a flat list with depth and parentId fields.
    Reconstruct one level of replies (depth==1 items grouped under depth==0 parents).
    Applies karma floor filter before building the tree.
    """
    by_id: dict[str, dict] = {}
    top_level: list[dict] = []

    for c in raw_comments:
        score = c.get("score", 0)
        if score < floor:
            continue
        entry = {
            "author": c.get("author", "[deleted]"),
            "text": c.get("body", ""),
            "karma": score,
            "date": _parse_date(c.get("createdAt")),
            "replies": [],
        }
        cid = c.get("id") or c.get("commentId", "")
        by_id[cid] = entry

        if c.get("depth", 0) == 0:
            top_level.append(entry)

    for c in raw_comments:
        if c.get("depth", 0) != 1:
            continue
        score = c.get("score", 0)
        if score < floor:
            continue
        parent_id = c.get("parentId", "")
        if parent_id in by_id:
            by_id[parent_id]["replies"].append({
                "author": c.get("author", "[deleted]"),
                "text": c.get("body", ""),
                "karma": score,
                "date": _parse_date(c.get("createdAt")),
            })

    return top_level


def _load_stage1_url_map(brand_slug: str) -> dict[str, str]:
    """Return {post_id: full_url} from the most recent Stage 1 output file."""
    raw_dir = Path.home() / "audience-foundation" / brand_slug / "raw"
    files = sorted(raw_dir.glob("reddit-stage1-*.json"), reverse=True)
    if not files:
        return {}
    posts = json.loads(files[0].read_text())
    return {p["id"]: p["url"] for p in posts if p.get("url")}


def fetch_posts(client, post_ids: list[str], brand_slug: str) -> list[dict]:
    url_map = _load_stage1_url_map(brand_slug)
    urls = [url_map.get(pid, f"https://www.reddit.com/comments/{pid}/") for pid in post_ids]
    try:
        run = client.actor(ACTOR_ID).call(run_input={
            "urls": urls,
            "includeComments": True,
            "maxCommentsPerPost": MAX_COMMENTS_PER_POST,
            "commentDepth": COMMENT_DEPTH,
        })
        return list(client.dataset(run["defaultDatasetId"]).iterate_items())
    except Exception as e:
        error(f"Apify actor run failed: {e}")
        return []


def group_items_by_post(raw_items: list[dict]) -> dict[str, dict]:
    """
    The actor returns posts and comments as flat separate items (type: post/comment).
    Group comments under their parent post keyed by post id.
    """
    posts = {}
    comments_by_post: dict[str, list[dict]] = {}

    for item in raw_items:
        if item.get("type") == "post":
            posts[item["id"]] = item
        elif item.get("type") == "comment":
            pid = item.get("postId", "")
            comments_by_post.setdefault(pid, []).append(item)

    return {pid: {"post": post, "comments": comments_by_post.get(pid, [])}
            for pid, post in posts.items()}


def build_output_item(post: dict, raw_comments: list[dict]) -> dict:
    all_karma = [c.get("score", 0) for c in raw_comments]
    floor = karma_floor(all_karma)

    subreddit_raw = post.get("subreddit", "")
    subreddit = f"r/{subreddit_raw}" if not subreddit_raw.startswith("r/") else subreddit_raw

    return {
        "source": "reddit",
        "subreddit": subreddit,
        "query": None,
        "post": {
            "id": post.get("id", ""),
            "title": post.get("title", ""),
            "body": post.get("selfText") or post.get("body", ""),
            "author": post.get("author", "[deleted]"),
            "karma": post.get("score", 0),
            "url": post.get("url", ""),
            "date": _parse_date(post.get("createdAt")),
            "flair": post.get("linkFlairText") or post.get("flair", ""),
            "num_comments": post.get("numComments") or post.get("numberOfComments", 0),
            "karma_floor_applied": floor,
        },
        "comments": _build_comment_tree(raw_comments, floor),
    }


def run(brand_slug: str) -> int:
    section("Reddit Stage 2 — Fetching full posts + comments")

    apify_key = get_api_key("apify_key")
    if not apify_key:
        error("Apify API key not configured. Run scripts/setup/setup_apify.py first.")
        return 1

    brand_config = load_brand(brand_slug)
    if not brand_config:
        error(f"No brand config found for '{brand_slug}'.")
        return 1

    selected_ids = brand_config.get("stage1_selections", {}).get("reddit_post_ids", [])
    if not selected_ids:
        error("No Reddit post IDs in stage1_selections. Complete the agent checkpoint first.")
        return 1

    from apify_client import ApifyClient
    client = ApifyClient(apify_key)

    progress("Reddit", "fetching", f"pulling {len(selected_ids)} posts via Apify...")
    raw_items = fetch_posts(client, selected_ids, brand_slug)

    if not raw_items:
        warn("No data returned from Apify actor run.")
        return 1

    grouped = group_items_by_post(raw_items)
    results = []
    for i, (post_id, data) in enumerate(grouped.items()):
        out = build_output_item(data["post"], data["comments"])
        results.append(out)
        progress(
            "Reddit",
            f"{i + 1}/{len(grouped)}",
            f"post {post_id} → {len(out['comments'])} comments",
        )

    output_dir = Path(str(OUTPUT_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"reddit-full-{date.today().isoformat()}.json"
    output_path.write_text(json.dumps(results, indent=2))

    total_comments = sum(len(r["comments"]) for r in results)
    ok(f"Reddit Stage 2 complete — {len(results)} posts, {total_comments} comments → {output_path}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python reddit_stage2.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

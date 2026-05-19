#!/usr/bin/env python3
"""
Corpus processor — sort → deduplicate → chunk for agent extraction.

Runs between Stage 2 and extraction. Entirely deterministic.

Steps:
  1. Load all raw/*.json files for the brand
  2. Flatten to per-item records (source-aware, not unified schema)
  3. Sort by signal score descending
  4. Deduplicate by n-gram overlap (threshold from config)
  5. Cap at max_items_per_source per source type
  6. Chunk into token-count-bounded blocks for agent consumption

⚠️ dedup_threshold is a first-class config value (default: 0.7).
   Test on first Notion run before locking. See config.py for tuning guidance.

Output: ~/audience-foundation/<brand-slug>/processed/corpus-chunks-YYYY-MM-DD.json
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import load_brand, get_processing_param
from scripts.utils.progress import section, ok, warn, info


RAW_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "raw"
PROCESSED_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "processed"


# ── Text extraction (source-aware) ────────────────────────────────────────────

def extract_text_and_signal(item: dict) -> tuple[str, int]:
    """Return (searchable text, signal score) for any source-distinct record."""
    source = item.get("source", "")

    if source == "reddit":
        post = item.get("post", {})
        comments_text = " ".join(
            c.get("text", "") for c in item.get("comments", [])
        )
        text = f"{post.get('title', '')} {post.get('body', '')} {comments_text}"
        signal = post.get("karma", 0)

    elif source == "youtube":
        video = item.get("video", {})
        comments_text = " ".join(
            c.get("text", "") for c in item.get("comments", [])
        )
        text = (
            f"{video.get('title', '')} "
            f"{video.get('description', '')} "
            f"{video.get('transcript', '')} "
            f"{comments_text}"
        )
        signal = video.get("view_count", 0) // 1000  # normalize to comment-scale

    elif source == "app_store":
        review = item.get("review", {})
        text = f"{review.get('title', '')} {review.get('body', '')}"
        # invert: 3-star closer to midpoint = higher signal for gold-zone
        rating = review.get("rating", 3)
        signal = 10 - abs(rating - 3.5) * 4

    elif source == "trustpilot":
        review = item.get("review", {})
        text = f"{review.get('title', '')} {review.get('body', '')}"
        verified_bonus = 2 if review.get("verified") else 0
        signal = (review.get("rating", 3) or 0) + verified_bonus

    elif source == "internal":
        text = item.get("content", "")
        signal = 100  # internal sources always highest priority

    else:
        text = json.dumps(item)
        signal = 0

    return text.strip(), int(signal)


# ── N-gram deduplication ───────────────────────────────────────────────────────

def ngrams(text: str, n: int = 4) -> set[str]:
    words = re.findall(r"\b\w+\b", text.lower())
    if len(words) < n:
        return set(words)
    return {" ".join(words[i:i+n]) for i in range(len(words) - n + 1)}


def overlap_ratio(text_a: str, text_b: str, n: int = 4) -> float:
    a = ngrams(text_a, n)
    b = ngrams(text_b, n)
    if not a or not b:
        return 0.0
    intersection = len(a & b)
    return intersection / min(len(a), len(b))


def deduplicate(items: list[dict], threshold: float) -> list[dict]:
    """
    Remove near-duplicate items. Keeps the higher-signal item when two
    items exceed the overlap threshold.

    ⚠️ O(n²) — acceptable for n ≤ 2500 per source. If corpus grows
    significantly, consider LSH or MinHash for performance.
    """
    kept = []
    kept_texts = []

    for item in items:
        text, _ = extract_text_and_signal(item)
        if len(text) < 50:  # too short to meaningfully deduplicate
            kept.append(item)
            kept_texts.append(text)
            continue

        is_duplicate = False
        for existing_text in kept_texts:
            if overlap_ratio(text, existing_text) >= threshold:
                is_duplicate = True
                break

        if not is_duplicate:
            kept.append(item)
            kept_texts.append(text)

    return kept


# ── Token counting ─────────────────────────────────────────────────────────────

def estimate_tokens(text: str) -> int:
    """Fast token estimate: ~4 chars per token (good enough for chunking)."""
    return max(1, len(text) // 4)


def item_token_count(item: dict) -> int:
    text, _ = extract_text_and_signal(item)
    return estimate_tokens(text)


# ── Readable text renderer ────────────────────────────────────────────────────

def render_item_as_text(item: dict, index: int, total: int) -> str:
    """Render a single corpus item as human-readable text for the extraction agent."""
    source = item.get("source", "unknown")
    lines = []

    if source == "reddit":
        post = item.get("post", {})
        subreddit = item.get("subreddit", "")
        lines.append(f"=== ITEM {index} of {total} — reddit ({subreddit}) ===")
        lines.append(
            f"Post: \"{post.get('title', '')}\" "
            f"[karma: {post.get('karma', 0)}, {post.get('date', '')}]"
        )
        if post.get("body"):
            lines.append(f"Body: {post['body']}")
        comments = item.get("comments", [])
        if comments:
            lines.append(f"\nComments ({len(comments)}):")
            for c in comments:
                lines.append(
                    f"- [karma: {c.get('karma', 0)}] "
                    f"{c.get('author', '[deleted]')}: \"{c.get('text', '')}\""
                )
                for r in c.get("replies", []):
                    lines.append(
                        f"  - [karma: {r.get('karma', 0)}] "
                        f"{r.get('author', '[deleted]')}: \"{r.get('text', '')}\""
                    )

    elif source == "youtube":
        video = item.get("video", {})
        channel = item.get("channel", {})
        channel_name = channel.get("name", "") if isinstance(channel, dict) else str(channel)
        views = video.get("view_count", 0)
        views_str = f"{views // 1000}k" if views >= 1000 else str(views)
        lines.append(f"=== ITEM {index} of {total} — youtube ({channel_name}) ===")
        lines.append(
            f"Video: \"{video.get('title', '')}\" "
            f"[views: {views_str}, {video.get('publish_date', video.get('date', ''))}]"
        )
        desc = video.get("description", "")
        if desc:
            lines.append(f"Description: {desc[:500]}{'...' if len(desc) > 500 else ''}")
        transcript = video.get("transcript") or ""
        if transcript:
            lines.append(f"Transcript: {transcript[:4000]}{'...' if len(transcript) > 4000 else ''}")
        comments = item.get("comments", [])
        if comments:
            lines.append(f"\nComments ({len(comments)}):")
            for c in comments:
                likes = c.get("likes", c.get("karma", 0))
                lines.append(
                    f"- [likes: {likes}] "
                    f"{c.get('author', '[deleted]')}: \"{c.get('text', '')}\""
                )

    elif source in ("app_store", "trustpilot"):
        review = item.get("review", {})
        lines.append(f"=== ITEM {index} of {total} — {source} ===")
        lines.append(f"Rating: {review.get('rating', '?')}/5")
        if review.get("title"):
            lines.append(f"Title: {review['title']}")
        lines.append(f"Review: {review.get('body', '')}")

    elif source == "internal":
        lines.append(f"=== ITEM {index} of {total} — internal ===")
        lines.append(item.get("content", ""))

    else:
        lines.append(f"=== ITEM {index} of {total} — {source} ===")
        lines.append(json.dumps(item))

    return "\n".join(lines)


def write_readable_corpus(items: list[dict], output_dir: Path, today: str) -> Path:
    """Write a flat human-readable text version of the corpus for the extraction agent."""
    total = len(items)
    blocks = [render_item_as_text(item, i + 1, total) for i, item in enumerate(items)]
    readable_path = output_dir / f"corpus-readable-{today}.txt"
    readable_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    return readable_path


# ── Main ───────────────────────────────────────────────────────────────────────

def load_raw_files(brand_slug: str) -> list[dict]:
    raw_dir = Path(str(RAW_DIR_TEMPLATE).format(brand_slug=brand_slug))
    if not raw_dir.exists():
        return []

    # Load full files only (stage2, appstore, trustpilot, internal)
    # Skip stage1 files — those were for agent selection only
    full_patterns = ["reddit-full-*.json", "youtube-full-*.json",
                     "appstore-*.json", "trustpilot-*.json", "internal-*.json"]

    all_items = []
    for pattern in full_patterns:
        for path in sorted(raw_dir.glob(pattern), reverse=True)[:1]:  # latest only
            try:
                data = json.loads(path.read_text())
                if isinstance(data, list):
                    all_items.extend(data)
            except Exception as e:
                warn(f"Could not load {path.name}: {e}")

    return all_items


def run(brand_slug: str) -> int:
    section("Corpus Processor — sort → dedupe → chunk")

    dedup_threshold = get_processing_param("dedup_threshold") or 0.7
    max_per_source = get_processing_param("max_items_per_source") or 2500
    chunk_size_tokens = get_processing_param("chunk_size_tokens") or 3000

    info(f"Settings: dedup_threshold={dedup_threshold}, max_per_source={max_per_source}, "
         f"chunk_size_tokens={chunk_size_tokens}")

    items = load_raw_files(brand_slug)
    if not items:
        warn("No raw data files found. Run Stage 2 first.")
        return 1

    info(f"Loaded {len(items)} raw items across all sources.")

    # Group by source and process each independently
    by_source = defaultdict(list)
    for item in items:
        by_source[item.get("source", "unknown")].append(item)

    processed = []
    for source, source_items in by_source.items():
        info(f"Processing {source}: {len(source_items)} items...")

        # Sort by signal score descending
        scored = sorted(
            source_items,
            key=lambda x: extract_text_and_signal(x)[1],
            reverse=True,
        )

        # Deduplicate
        before = len(scored)
        deduped = deduplicate(scored, dedup_threshold)
        info(f"  {source}: {before} → {len(deduped)} after dedup "
             f"(threshold={dedup_threshold})")

        # Cap per source
        capped = deduped[:max_per_source]
        if len(deduped) > max_per_source:
            info(f"  {source}: capped at {max_per_source} items.")

        processed.extend(capped)

    info(f"Total corpus after processing: {len(processed)} items.")

    # Chunk by token count, preserving source grouping within chunks
    chunks = []
    current_chunk: list[dict] = []
    current_tokens = 0

    for item in processed:
        tokens = item_token_count(item)
        if current_tokens + tokens > chunk_size_tokens and current_chunk:
            chunks.append({
                "chunk_id": len(chunks) + 1,
                "sources": list({i.get("source") for i in current_chunk}),
                "item_count": len(current_chunk),
                "items": current_chunk,
            })
            current_chunk = []
            current_tokens = 0
        current_chunk.append(item)
        current_tokens += tokens

    if current_chunk:
        chunks.append({
            "chunk_id": len(chunks) + 1,
            "sources": list({i.get("source") for i in current_chunk}),
            "item_count": len(current_chunk),
            "items": current_chunk,
        })

    output_dir = Path(str(PROCESSED_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    output_path = output_dir / f"corpus-chunks-{today}.json"
    output_path.write_text(json.dumps(chunks, indent=2))

    readable_path = write_readable_corpus(processed, output_dir, today)

    ok(
        f"Corpus processor complete — {len(processed)} items → "
        f"{len(chunks)} chunks → {output_path}"
    )
    ok(f"Readable corpus → {readable_path}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python corpus_processor.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

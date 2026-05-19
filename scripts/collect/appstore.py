#!/usr/bin/env python3
"""
App Store + Google Play scraper via Apify (optional path).

Pulls reviews for the brand + competitors. Post-scrape filter:
3–4 star reviews only (Curtis Howland's gold-zone framework —
specific enough to be useful, not so angry they're unrepresentative).

Gracefully skips if no app is found for a brand.

Output: ~/audience-foundation/<brand-slug>/raw/appstore-YYYY-MM-DD.json
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import load_brand, get_api_key
from scripts.utils.progress import section, ok, warn, error, progress


OUTPUT_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "raw"
ACTOR_ID = "epctex/app-store-scraper"
GOLD_ZONE_RATINGS = {3, 4}
COST_CEILING_USD = 50.0


def run(brand_slug: str) -> int:
    section("App Store + Google Play — Apify scrape (optional)")

    api_key = get_api_key("apify_key")
    if not api_key:
        warn("No Apify key configured — skipping App Store scrape.")
        warn("To enable: run scripts/setup/setup_apify.py")
        return 0

    try:
        from apify_client import ApifyClient
    except ImportError:
        warn("apify-client not installed — skipping. Run: pip install apify-client")
        return 0

    brand_config = load_brand(brand_slug)
    if not brand_config:
        error(f"No brand config found for '{brand_slug}'.")
        return 1

    brands_to_scrape = [brand_config.get("brand", brand_slug)] + brand_config.get("competitors", [])
    client = ApifyClient(api_key)

    all_reviews = []
    for brand_name in brands_to_scrape:
        progress("App Store", "searching", brand_name)
        try:
            run_input = {
                "search": brand_name,
                "country": "us",
                "maxItems": 500,
                "scrapeReviews": True,
            }
            actor_run = client.actor(ACTOR_ID).call(run_input=run_input)
            items = list(client.dataset(actor_run["defaultDatasetId"]).iterate_items())

            if not items:
                warn(f"No app found for '{brand_name}' — skipping gracefully.")
                continue

            filtered = []
            for item in items:
                rating = item.get("score") or item.get("rating")
                if rating and int(rating) in GOLD_ZONE_RATINGS:
                    filtered.append({
                        "source": "app_store",
                        "brand": brand_name,
                        "platform": item.get("platform", "unknown"),
                        "app_id": str(item.get("appId", "")),
                        "review": {
                            "title": item.get("title", ""),
                            "body": item.get("review") or item.get("text", ""),
                            "rating": int(rating),
                            "author": item.get("userName", ""),
                            "date": str(item.get("date", ""))[:10],
                            "version": item.get("version", ""),
                        },
                    })

            all_reviews.extend(filtered)
            progress("App Store", "done", f"{brand_name} → {len(filtered)} gold-zone reviews")

        except Exception as e:
            warn(f"App Store scrape failed for '{brand_name}': {e}")
            continue

    if not all_reviews:
        warn("No App Store reviews collected.")
        return 0

    output_dir = Path(str(OUTPUT_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"appstore-{date.today().isoformat()}.json"
    output_path.write_text(json.dumps(all_reviews, indent=2))

    ok(f"App Store complete — {len(all_reviews)} gold-zone reviews → {output_path}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python appstore.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

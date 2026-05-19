#!/usr/bin/env python3
"""
Trustpilot scraper via Apify (optional path).

Pulls last 12 months of reviews for brand + competitors.
Includes verified-purchase flag. No star filter — Trustpilot
complaint vocabulary is valuable across all ratings.

Output: ~/audience-foundation/<brand-slug>/raw/trustpilot-YYYY-MM-DD.json
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import load_brand, get_api_key
from scripts.utils.progress import section, ok, warn, error, progress


OUTPUT_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "raw"
ACTOR_ID = "coder_zoro/trustpilot-scraper"
LOOKBACK_DAYS = 365


def run(brand_slug: str) -> int:
    section("Trustpilot — Apify scrape (optional)")

    api_key = get_api_key("apify_key")
    if not api_key:
        warn("No Apify key configured — skipping Trustpilot scrape.")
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
    cutoff = (date.today() - timedelta(days=LOOKBACK_DAYS)).isoformat()
    client = ApifyClient(api_key)

    all_reviews = []
    for brand_name in brands_to_scrape:
        progress("Trustpilot", "searching", brand_name)
        try:
            run_input = {
                "search": brand_name,
                "maxReviews": 500,
                "startDate": cutoff,
            }
            actor_run = client.actor(ACTOR_ID).call(run_input=run_input)
            items = list(client.dataset(actor_run["defaultDatasetId"]).iterate_items())

            if not items:
                warn(f"No Trustpilot page found for '{brand_name}' — skipping gracefully.")
                continue

            reviews = []
            for item in items:
                review_date = str(item.get("datePublished", ""))[:10]
                if review_date < cutoff:
                    continue
                reviews.append({
                    "source": "trustpilot",
                    "brand": brand_name,
                    "company_url": item.get("companyUrl", ""),
                    "review": {
                        "title": item.get("title", ""),
                        "body": item.get("text") or item.get("review", ""),
                        "rating": item.get("rating") or item.get("stars"),
                        "author": item.get("author", ""),
                        "date": review_date,
                        "verified": bool(item.get("isVerified") or item.get("verified")),
                        "experience_date": str(item.get("experienceDate", ""))[:10],
                    },
                })

            all_reviews.extend(reviews)
            progress("Trustpilot", "done", f"{brand_name} → {len(reviews)} reviews")

        except Exception as e:
            warn(f"Trustpilot scrape failed for '{brand_name}': {e}")
            continue

    if not all_reviews:
        warn("No Trustpilot reviews collected.")
        return 0

    output_dir = Path(str(OUTPUT_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"trustpilot-{date.today().isoformat()}.json"
    output_path.write_text(json.dumps(all_reviews, indent=2))

    ok(f"Trustpilot complete — {len(all_reviews)} reviews → {output_path}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python trustpilot.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

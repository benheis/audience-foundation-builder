#!/usr/bin/env python3
"""
Internal source loader — reads user-provided local files.

Supports: .txt, .md, .csv, .json
No scraping — just structured load and normalize.

Output: ~/audience-foundation/<brand-slug>/raw/internal-YYYY-MM-DD.json
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import load_brand
from scripts.utils.progress import section, ok, warn, error, progress


OUTPUT_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "raw"

SUPPORTED_EXTENSIONS = {".txt", ".md", ".csv", ".json"}


def infer_file_type(path: Path) -> str:
    name = path.name.lower()
    if "transcript" in name or "granola" in name or "call" in name or "interview" in name:
        return "transcript"
    if "survey" in name:
        return "survey"
    if "nps" in name:
        return "nps"
    if "review" in name:
        return "review"
    return "other"


def load_file(path: Path) -> str | None:
    if path.suffix == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(data, list):
                return "\n".join(str(item) for item in data)
            return json.dumps(data, indent=2)
        except Exception:
            pass
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        warn(f"Could not read {path}: {e}")
        return None


def run(brand_slug: str) -> int:
    section("Internal Sources — Loading user-provided files")

    brand_config = load_brand(brand_slug)
    if not brand_config:
        error(f"No brand config found for '{brand_slug}'.")
        return 1

    urls = brand_config.get("supplemental_urls", [])
    local_paths = [u for u in urls if not u.startswith("http")]

    if not local_paths:
        warn("No local file paths in supplemental_urls — skipping internal loader.")
        return 0

    results = []
    for i, raw_path in enumerate(local_paths):
        path = Path(raw_path).expanduser()
        if not path.exists():
            warn(f"File not found: {path} — skipping.")
            continue
        if path.suffix not in SUPPORTED_EXTENSIONS:
            warn(f"Unsupported file type: {path.suffix} — skipping {path.name}.")
            continue

        content = load_file(path)
        if not content:
            continue

        file_type = infer_file_type(path)
        results.append({
            "source": "internal",
            "file_type": file_type,
            "filename": path.name,
            "content": content,
            "provided_date": date.today().isoformat(),
        })
        progress("Internal", f"{i+1}/{len(local_paths)}", f"{path.name} ({file_type})")

    if not results:
        warn("No internal files loaded.")
        return 0

    output_dir = Path(str(OUTPUT_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"internal-{date.today().isoformat()}.json"
    output_path.write_text(json.dumps(results, indent=2))

    ok(f"Internal loader complete — {len(results)} files → {output_path}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python internal_loader.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

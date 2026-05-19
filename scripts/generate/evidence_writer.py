#!/usr/bin/env python3
"""
Evidence writer — generates vocabulary-evidence.md.

For every "They say" entry in Section 4, writes 3-5 verbatim
corpus quotes that support it. This is the validation layer —
lets the user spot-check that no vocabulary was invented.

Input:  ~/audience-foundation/<brand-slug>/processed/extraction-results.json
Output: ~/audience-foundation/<brand-slug>/output/vocabulary-evidence.md
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import load_brand
from scripts.utils.progress import section, ok, warn, error

OUTPUT_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "output"
PROCESSED_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "processed"

MIN_EVIDENCE_COUNT = 3


def load_extraction(brand_slug: str) -> dict | None:
    proc_dir = Path(str(PROCESSED_DIR_TEMPLATE).format(brand_slug=brand_slug))
    candidates = sorted(proc_dir.glob("extraction-results-*.json"), reverse=True)
    if not candidates:
        return None
    return json.loads(candidates[0].read_text())


def render_evidence(vocabulary_pairs: list[dict]) -> str:
    lines = [
        "# Vocabulary Evidence File\n",
        "Verbatim corpus quotes supporting every 'They say' entry in Section 4.\n",
        "This file passes Kieran Flanagan's stranger test: hand it to anyone and\n",
        "they immediately *get* the audience without meeting them.\n\n",
        "---\n\n",
    ]

    flagged = []
    for pair in vocabulary_pairs:
        they_say = pair.get("they_say", "")
        they_dont_say = pair.get("they_dont_say", "")
        concept = pair.get("concept", "")
        evidence = pair.get("evidence", [])

        lines.append(f'## "{they_say}" (not "{they_dont_say}")\n\n')
        lines.append(f"*Concept: {concept}*\n\n")

        if not evidence:
            lines.append("⚠️ **No evidence provided — flag for manual review.**\n\n")
            flagged.append(they_say)
        else:
            lines.append("Evidence:\n")
            for i, quote in enumerate(evidence[:5], 1):
                source = quote.get("source", "unknown source")
                text = quote.get("text", "")
                signal = quote.get("signal", "")
                signal_str = f", {signal}" if signal else ""
                lines.append(f'{i}. "{text}" — {source}{signal_str}\n')

            if len(evidence) < MIN_EVIDENCE_COUNT:
                lines.append(
                    f"\n⚠️ Only {len(evidence)} quote(s) — minimum is {MIN_EVIDENCE_COUNT}. "
                    "Flag for additional sourcing.\n"
                )
                flagged.append(they_say)

        lines.append("\n")

    if flagged:
        lines.append("---\n\n")
        lines.append(f"## ⚠️ Flagged entries ({len(flagged)} need attention)\n\n")
        for entry in flagged:
            lines.append(f'- "{entry}"\n')

    return "".join(lines)


def run(brand_slug: str) -> int:
    section("Evidence Writer — Generating vocabulary-evidence.md")

    brand_config = load_brand(brand_slug)
    if not brand_config:
        error(f"No brand config found for '{brand_slug}'.")
        return 1

    extraction = load_extraction(brand_slug)
    if not extraction:
        error(f"No extraction results found for '{brand_slug}'.")
        return 1

    s4 = extraction.get("section4", {})
    vocabulary_pairs = s4.get("vocabulary_pairs", [])

    if not vocabulary_pairs:
        warn("No vocabulary pairs found in extraction results — skipping evidence file.")
        return 0

    content = render_evidence(vocabulary_pairs)

    output_dir = Path(str(OUTPUT_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "vocabulary-evidence.md"
    output_path.write_text(content)

    pairs_with_evidence = sum(
        1 for p in vocabulary_pairs if len(p.get("evidence", [])) >= MIN_EVIDENCE_COUNT
    )
    ok(
        f"Evidence file written — {len(vocabulary_pairs)} pairs, "
        f"{pairs_with_evidence} fully evidenced → {output_path}"
    )
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python evidence_writer.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

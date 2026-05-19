#!/usr/bin/env python3
"""
Validators — all 5 post-generation checks. Deterministic, no agent required.

Checks:
  1. Completeness — all required sub-sections populated
  2. Finally-said-it sourcing — every Section 2 entry traces to corpus
  3. Evidence coverage — every vocabulary pair has ≥3 supporting quotes
  4. Vendor speak grep — user's brand copy against "don't say" column
  5. File length — profile must be under 600 lines

Output: ~/audience-foundation/<brand-slug>/processed/validation-report.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import load_brand
from scripts.utils.progress import section, ok, warn, error, info

OUTPUT_DIR = Path.home() / "audience-foundation" / "{brand_slug}" / "output"
PROCESSED_DIR = Path.home() / "audience-foundation" / "{brand_slug}" / "processed"

REQUIRED_FIELDS = {
    "section1": ["self_descriptions", "peer_descriptions", "sophistication"],
    "section2": ["topics", "finally_said_it", "forwarded_content", "reach_out_triggers"],
    "section3": ["pain_points", "objections"],
    "section4": ["vocabulary_pairs", "ingroup_terms", "vendor_speak"],
    "section5": ["pulls_in", "pushes_away"],
}

MIN_COUNTS = {
    "section1.self_descriptions": 5,
    "section1.peer_descriptions": 5,
    "section2.topics": 5,
    "section2.finally_said_it": 5,
    "section2.forwarded_content": 3,
    "section2.reach_out_triggers": 2,
    "section3.pain_points": 5,
    "section3.objections": 3,
    "section4.vocabulary_pairs": 10,
    "section4.ingroup_terms": 5,
    "section4.vendor_speak": 5,
    "section5.pulls_in": 4,
    "section5.pushes_away": 4,
}

MIN_EVIDENCE = 3
MAX_PROFILE_LINES = 600


# ── Check 1: Completeness ──────────────────────────────────────────────────────

def check_completeness(extraction: dict) -> dict:
    issues = []
    for section_key, fields in REQUIRED_FIELDS.items():
        sec = extraction.get(section_key, {})
        for field in fields:
            val = sec.get(field)
            if not val:
                issues.append(f"{section_key}.{field} is empty or missing")
            else:
                min_count = MIN_COUNTS.get(f"{section_key}.{field}")
                if min_count and isinstance(val, list) and len(val) < min_count:
                    issues.append(
                        f"{section_key}.{field} has {len(val)} items "
                        f"(minimum: {min_count})"
                    )
    return {"passed": len(issues) == 0, "issues": issues}


# ── Check 2: Finally-said-it sourcing ─────────────────────────────────────────

def check_finally_said_it(extraction: dict) -> dict:
    issues = []
    moments = extraction.get("section2", {}).get("finally_said_it", [])
    for i, moment in enumerate(moments):
        if isinstance(moment, dict):
            if not moment.get("corpus_source_id") and not moment.get("source_url"):
                issues.append(
                    f"finally_said_it[{i}]: '{str(moment.get('text', moment))[:60]}' "
                    "has no corpus source reference"
                )
        # If it's a plain string, flag it — should be structured with source
        elif isinstance(moment, str):
            issues.append(
                f"finally_said_it[{i}]: plain string without source reference — "
                "must be structured as {{text, corpus_source_id}}"
            )
    return {"passed": len(issues) == 0, "issues": issues}


# ── Check 3: Evidence coverage ────────────────────────────────────────────────

def check_evidence_coverage(extraction: dict) -> dict:
    issues = []
    pairs = extraction.get("section4", {}).get("vocabulary_pairs", [])
    for pair in pairs:
        they_say = pair.get("they_say", "")
        evidence = pair.get("evidence", [])
        if len(evidence) < MIN_EVIDENCE:
            issues.append(
                f'"{they_say}": {len(evidence)} evidence quote(s) '
                f"(minimum: {MIN_EVIDENCE})"
            )
    return {"passed": len(issues) == 0, "issues": issues}


# ── Check 4: Vendor speak grep ────────────────────────────────────────────────

def fetch_brand_copy(url: str) -> str:
    try:
        resp = requests.get(url, timeout=10, headers={"User-Agent": "audience-foundation-builder/1.0"})
        return resp.text
    except Exception as e:
        warn(f"Could not fetch brand copy from {url}: {e}")
        return ""


def check_vendor_speak(extraction: dict, brand_config: dict) -> dict:
    vendor_phrases = extraction.get("section4", {}).get("vendor_speak", [])
    if not vendor_phrases:
        return {"passed": True, "issues": [], "violations": []}

    brand_copy_url = brand_config.get("brand_copy_url")
    brand_copy_path = brand_config.get("brand_copy_path")

    brand_copy = ""
    if brand_copy_url:
        brand_copy = fetch_brand_copy(brand_copy_url).lower()
    elif brand_copy_path:
        p = Path(brand_copy_path).expanduser()
        if p.exists():
            brand_copy = p.read_text(encoding="utf-8", errors="replace").lower()

    if not brand_copy:
        return {
            "passed": True,
            "issues": [],
            "violations": [],
            "note": "No brand copy URL or path provided — skipping vendor speak grep.",
        }

    violations = []
    for phrase in vendor_phrases:
        if phrase.lower() in brand_copy:
            violations.append(
                f'Your brand copy uses "{phrase}" — your audience doesn\'t say this. '
                "Consider rewriting."
            )

    return {"passed": len(violations) == 0, "issues": violations, "violations": violations}


# ── Check 5: File length ──────────────────────────────────────────────────────

def check_file_length(brand_slug: str) -> dict:
    output_dir = Path(str(OUTPUT_DIR).format(brand_slug=brand_slug))
    profile_path = output_dir / "audience-delight-profile.md"

    if not profile_path.exists():
        return {
            "passed": False,
            "issues": ["audience-delight-profile.md does not exist — run output_writer first."],
            "line_count": 0,
        }

    line_count = len(profile_path.read_text().splitlines())
    passed = line_count <= MAX_PROFILE_LINES
    issues = [] if passed else [
        f"Profile is {line_count} lines (maximum: {MAX_PROFILE_LINES}). "
        "Trim or move secondary detail to a sub-file."
    ]
    return {"passed": passed, "issues": issues, "line_count": line_count}


# ── Main ───────────────────────────────────────────────────────────────────────

def run(brand_slug: str) -> int:
    section("Validators — Running all 5 quality checks")

    brand_config = load_brand(brand_slug)
    if not brand_config:
        error(f"No brand config found for '{brand_slug}'.")
        return 1

    proc_dir = Path(str(PROCESSED_DIR).format(brand_slug=brand_slug))
    candidates = sorted(proc_dir.glob("extraction-results-*.json"), reverse=True)
    if not candidates:
        error("No extraction results found. Run extraction phase first.")
        return 1

    extraction = json.loads(candidates[0].read_text())

    results = {}

    info("Check 1/5: Completeness...")
    results["completeness"] = check_completeness(extraction)

    info("Check 2/5: Finally-said-it sourcing...")
    results["finally_said_it"] = check_finally_said_it(extraction)

    info("Check 3/5: Evidence coverage...")
    results["evidence_coverage"] = check_evidence_coverage(extraction)

    info("Check 4/5: Vendor speak grep...")
    results["vendor_speak"] = check_vendor_speak(extraction, brand_config)

    info("Check 5/5: File length...")
    results["file_length"] = check_file_length(brand_slug)

    # Summary
    all_passed = all(r["passed"] for r in results.values())
    total_issues = sum(len(r.get("issues", [])) for r in results.values())

    report = {
        "brand_slug": brand_slug,
        "all_passed": all_passed,
        "total_issues": total_issues,
        "checks": results,
    }

    proc_dir.mkdir(parents=True, exist_ok=True)
    report_path = proc_dir / "validation-report.json"
    report_path.write_text(json.dumps(report, indent=2))

    if all_passed:
        ok("All 5 checks passed. Profile is ready.")
    else:
        warn(f"{total_issues} issue(s) found across {sum(1 for r in results.values() if not r['passed'])} check(s).")
        for check_name, result in results.items():
            if not result["passed"]:
                for issue in result.get("issues", []):
                    warn(f"  [{check_name}] {issue}")

    return 0 if all_passed else 2  # 2 = issues found but not fatal


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python validators.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

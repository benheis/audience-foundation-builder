#!/usr/bin/env python3
"""
Parallel orchestrator for Stage 1 and Stage 2 data collection.

Stage 1: reddit_stage1 + youtube_stage1 + appstore + trustpilot (parallel)
Stage 2: reddit_stage2 + youtube_stage2 (parallel, after agent checkpoint)

Failure handling: on any failure, pauses and presents the user with
options — continue with remaining sources, or troubleshoot mid-stream.
"""

from __future__ import annotations
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scripts.utils.config import load_global, load_brand
from scripts.utils.progress import section, ok, warn, error, info
from scripts.collect import (
    reddit_stage1,
    reddit_stage2,
    youtube_stage1,
    youtube_stage2,
    appstore,
    trustpilot,
    internal_loader,
)


def run_task(name: str, fn, brand_slug: str) -> tuple[str, int]:
    try:
        code = fn(brand_slug)
        return name, code
    except Exception as e:
        error(f"{name} raised an exception: {e}")
        return name, 1


def handle_failure(failed_sources: list[str]) -> str:
    """
    Present failure options to user. Returns one of:
      'continue' — skip failed sources, continue
      'retry'    — attempt to re-run failed sources before continuing
      'abort'    — stop everything
    """
    print(f"\n  ⚠  The following sources failed: {', '.join(failed_sources)}\n")
    print("  What would you like to do?\n")
    print("  1. Continue with the sources that succeeded (recommended)")
    print("     You'll still get a valid profile — just without data from these sources.")
    print("  2. Try to fix and retry the failed sources now")
    print("     I'll pause here while you troubleshoot, then re-run them.")
    print("  3. Abort the run entirely\n")

    while True:
        choice = input("  Enter 1, 2, or 3: ").strip()
        if choice == "1":
            return "continue"
        if choice == "2":
            return "retry"
        if choice == "3":
            return "abort"
        print("  Please enter 1, 2, or 3.")


def run_parallel(tasks: list[tuple[str, callable]], brand_slug: str) -> list[str]:
    """Run tasks in parallel. Returns list of failed task names."""
    failed = []
    with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
        futures = {
            executor.submit(run_task, name, fn, brand_slug): name
            for name, fn in tasks
        }
        for future in as_completed(futures):
            name, code = future.result()
            if code != 0:
                failed.append(name)
    return failed


def stage1(brand_slug: str) -> int:
    section("Stage 1 — Parallel data collection")

    global_config = load_global()
    tool_path = global_config.get("tool_path", "reddit_youtube")
    if tool_path == "free":  # alias for configs created before the PRAW migration
        tool_path = "reddit_youtube"

    tasks = [
        ("Reddit Stage 1", reddit_stage1.run),
        ("YouTube Stage 1", youtube_stage1.run),
        ("Internal Sources", internal_loader.run),
    ]

    if tool_path == "apify_full":
        tasks.append(("App Store", appstore.run))
        tasks.append(("Trustpilot", trustpilot.run))

    failed = run_parallel(tasks, brand_slug)

    if not failed:
        ok("Stage 1 complete — all sources collected.")
        return 0

    decision = handle_failure(failed)

    if decision == "abort":
        error("Run aborted.")
        return 1

    if decision == "retry":
        info("Pausing for troubleshooting. Fix the issue, then press Enter to retry...")
        input()
        retry_tasks = [(name, fn) for name, fn in tasks if name in failed]
        still_failed = run_parallel(retry_tasks, brand_slug)
        if still_failed:
            warn(f"Still failing after retry: {still_failed}. Continuing without them.")

    ok("Stage 1 complete (with some sources skipped — see warnings above).")
    return 0


def stage2(brand_slug: str) -> int:
    section("Stage 2 — Full data pull for agent-selected items")

    tasks = [
        ("Reddit Stage 2", reddit_stage2.run),
        ("YouTube Stage 2", youtube_stage2.run),
    ]

    failed = run_parallel(tasks, brand_slug)

    if not failed:
        ok("Stage 2 complete.")
        return 0

    decision = handle_failure(failed)

    if decision == "abort":
        error("Run aborted.")
        return 1

    if decision == "retry":
        info("Pausing for troubleshooting. Fix the issue, then press Enter to retry...")
        input()
        retry_tasks = [(name, fn) for name, fn in tasks if name in failed]
        still_failed = run_parallel(retry_tasks, brand_slug)
        if still_failed:
            warn(f"Still failing after retry: {still_failed}. Continuing without them.")

    ok("Stage 2 complete (with some sources skipped).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python orchestrator.py <stage> <brand-slug>")
        print("  stage: 1 or 2")
        sys.exit(1)

    stage_arg = sys.argv[1]
    brand_slug_arg = sys.argv[2]

    if stage_arg == "1":
        sys.exit(stage1(brand_slug_arg))
    elif stage_arg == "2":
        sys.exit(stage2(brand_slug_arg))
    else:
        error(f"Unknown stage: {stage_arg}. Use 1 or 2.")
        sys.exit(1)

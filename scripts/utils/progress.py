"""Live progress reporting to stdout."""

import sys
from datetime import datetime


def _ts() -> str:
    return datetime.now().strftime("%H:%M:%S")


def info(msg: str) -> None:
    print(f"[{_ts()}] {msg}", flush=True)


def ok(msg: str) -> None:
    print(f"[{_ts()}] ✓ {msg}", flush=True)


def warn(msg: str) -> None:
    print(f"[{_ts()}] ⚠ {msg}", flush=True)


def error(msg: str) -> None:
    print(f"[{_ts()}] ✗ {msg}", file=sys.stderr, flush=True)


def section(title: str) -> None:
    print(f"\n{'─' * 50}", flush=True)
    print(f"  {title}", flush=True)
    print(f"{'─' * 50}", flush=True)


def progress(source: str, status: str, detail: str = "") -> None:
    detail_str = f" — {detail}" if detail else ""
    print(f"[{_ts()}] {source:<12} {status}{detail_str}", flush=True)

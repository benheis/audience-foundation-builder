#!/usr/bin/env python3
"""
Dependency check — run before anything else.

Verifies Python version, pip, and all required libraries.
Auto-installs missing libraries. Exits with clear instructions
if Python itself is missing or too old.
"""
from __future__ import annotations

import subprocess
import sys
from importlib.util import find_spec

REQUIRED = [
    ("googleapiclient", "google-api-python-client>=2.0"),
    ("google.auth", "google-auth>=2.0"),
    ("yt_dlp", "yt-dlp>=2024.1"),
    ("apify_client", "apify-client>=1.6"),
    ("jinja2", "jinja2>=3.1"),
    ("requests", "requests>=2.31"),
    ("pandas", "pandas>=2.0"),
    ("tiktoken", "tiktoken>=0.6"),
]


def check_python() -> bool:
    major, minor = sys.version_info[:2]
    if major < 3 or (major == 3 and minor < 10):
        print(
            f"\n✗ Python 3.10+ is required. You have {major}.{minor}.\n"
            "  Download the latest Python at: https://python.org/downloads\n"
            "  After installing, re-run this script.\n"
        )
        return False
    print(f"✓ Python {major}.{minor} — good")
    return True


def check_pip() -> bool:
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "--version"],
            capture_output=True,
            check=True,
        )
        print("✓ pip — good")
        return True
    except subprocess.CalledProcessError:
        print("  pip not found — attempting to install...")
        subprocess.run(
            [sys.executable, "-m", "ensurepip", "--upgrade"],
            check=True,
        )
        print("✓ pip — installed")
        return True


def install_package(pip_spec: str) -> bool:
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", pip_spec, "--quiet"],
        capture_output=True,
    )
    return result.returncode == 0


def check_libraries(packages: list[tuple[str, str]], label: str) -> list[str]:
    missing = []
    for import_name, pip_spec in packages:
        if find_spec(import_name) is None:
            missing.append((import_name, pip_spec))
        else:
            print(f"✓ {import_name}")

    if not missing:
        return []

    print(f"\n  Installing {label} — this takes about 30 seconds...")
    failed = []
    for import_name, pip_spec in missing:
        print(f"  Installing {pip_spec}...", end=" ", flush=True)
        if install_package(pip_spec):
            print("done")
        else:
            print("FAILED")
            failed.append(pip_spec)

    return failed


def main() -> int:
    print("\n── Checking dependencies ──────────────────────────\n")

    if not check_python():
        return 1

    if not check_pip():
        return 1

    print()
    failed = check_libraries(REQUIRED, "required libraries")

    if failed:
        print(
            f"\n✗ Required libraries failed to install: {failed}\n"
            "  Try running manually: pip install " + " ".join(failed) + "\n"
            "  If the problem persists, check your internet connection and try again.\n"
        )
        return 1

    print("\n✓ All dependencies ready.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

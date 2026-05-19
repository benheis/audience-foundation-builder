#!/usr/bin/env python3
"""
YouTube Data API v3 setup wizard — ELI5 flow.

Walks the user through creating a Google Cloud project,
enabling the YouTube Data API v3, and creating an API key.
"""

from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import get_api_key, set_api_key
from scripts.utils.progress import section, ok, warn


INSTRUCTIONS = """
What we're doing:
  YouTube's API lets us pull video titles, view counts, and comments for free.
  Google gives you 10,000 free "units" per day — our tool uses roughly 2,000 per run,
  so you have plenty of room. No credit card required for the free tier.

  The setup involves creating a free Google Cloud project (takes ~3 minutes).
  Think of it like signing up for any Google service — you're just enabling a feature.

Steps:
  1. Go to: https://console.cloud.google.com
     (Sign in with your Google account.)

  2. Click "Select a project" at the top → "New Project"
       Name it anything, e.g. "audience-research"
       Click "Create"

  3. With your new project selected, go to:
       https://console.cloud.google.com/apis/library/youtube.googleapis.com
     Click "Enable"

  4. Now create your API key:
       Go to: https://console.cloud.google.com/apis/credentials
       Click "+ Create Credentials" → "API key"
       Your key will appear — copy it (looks like: AIzaSyAbCdEfGhIjKlMnOpQrStUvWxYz)

  5. Optional but recommended: click "Restrict key" → under "API restrictions"
     select "YouTube Data API v3". This limits the key to only YouTube access.

Paste your API key below when ready.
"""


def already_configured() -> bool:
    return bool(get_api_key("youtube_api_key"))


def run() -> int:
    section("YouTube Data API v3 Setup")

    if already_configured():
        ok("YouTube API already configured — skipping.")
        reconfigure = input("  Reconfigure? [y/N] ").strip().lower()
        if reconfigure != "y":
            return 0

    print(INSTRUCTIONS)
    input("  Press Enter when you have your API key ready...")

    api_key = input("\n  Paste your YouTube API key: ").strip()
    if not api_key:
        warn("No API key entered — YouTube setup skipped.")
        return 1

    print("\n  Testing connection...", end=" ", flush=True)
    try:
        from googleapiclient.discovery import build
        youtube = build("youtube", "v3", developerKey=api_key)
        response = youtube.videos().list(part="snippet", id="dQw4w9WgXcQ").execute()
        if not response.get("items"):
            raise ValueError("Empty response — key may be invalid.")
        print("connected.")
    except Exception as e:
        print(f"failed.\n\n  ✗ Could not connect to YouTube API: {e}")
        print(
            "\n  Double-check your API key and make sure:\n"
            "  • The YouTube Data API v3 is enabled in your project\n"
            "  • The key isn't restricted to block this use\n"
        )
        return 1

    set_api_key("youtube_api_key", api_key)
    ok("YouTube API key saved.")
    return 0


if __name__ == "__main__":
    sys.exit(run())

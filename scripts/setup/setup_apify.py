#!/usr/bin/env python3
"""
Apify setup wizard.

Walks the user through creating an Apify account, finding their
API key, and pre-warns on cost before saving.

Apify is required for all tool paths — it powers Reddit data collection
as well as the optional App Store and Trustpilot sources.
"""

from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import get_api_key, set_api_key
from scripts.utils.progress import section, ok, warn


COST_WARNING = """
  ⚠  Cost heads-up before you continue:

  Apify is a paid service used to collect Reddit data and (if you choose)
  App Store and Trustpilot reviews. Exact costs depend on your subscription
  plan — check your Apify account for current pricing and available credits.

  The tool will STOP and ask for confirmation if a run is projected to
  exceed $50. You won't be surprised by a large bill.
"""

INSTRUCTIONS = """
Steps to get your Apify API key:

  1. Go to: https://apify.com
     Click "Start for free" and create an account.

  2. Once logged in, go to:
       https://console.apify.com/account/integrations
     Your API token is listed there — click to copy it.
     It looks like: apify_api_AbCdEfGhIjKlMnOpQrStUvWxYz

Paste it below when ready.
"""


def already_configured() -> bool:
    return bool(get_api_key("apify_key"))


def run() -> int:
    section("Apify Setup")

    if already_configured():
        ok("Apify already configured — skipping.")
        reconfigure = input("  Reconfigure? [y/N] ").strip().lower()
        if reconfigure != "y":
            return 0

    print(COST_WARNING)
    print(INSTRUCTIONS)
    input("  Press Enter when you have your API token ready...")

    api_key = input("\n  Paste your Apify API token: ").strip()
    if not api_key:
        warn("No token entered — Apify setup incomplete.")
        return 1

    print("\n  Testing connection...", end=" ", flush=True)
    try:
        from apify_client import ApifyClient
        client = ApifyClient(api_key)
        me = client.user("me").get()
        if not me:
            raise ValueError("Could not retrieve account info.")
        print(f"connected. (Account: {me.get('username', 'unknown')})")
    except Exception as e:
        print(f"failed.\n\n  ✗ Could not connect to Apify: {e}")
        print("\n  Double-check your API token and try again.\n")
        return 1

    set_api_key("apify_key", api_key)
    ok("Apify API token saved.")
    return 0


if __name__ == "__main__":
    sys.exit(run())

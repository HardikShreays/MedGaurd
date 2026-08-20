"""
Pull the latest run output for a Bright Data Scraper Studio collector and save it as raw JSON.

Usage:
    python fetch_collector_output.py <collector_id> <pharmacy_name>

Example:
    python fetch_collector_output.py c_abc123 1mg

Requires BRIGHTDATA_API_KEY in your environment (or a .env file loaded before running this).
Saves output to docs/sample_output/{pharmacy_name}.json

Note: Bright Data's exact REST endpoints/response shape for Scraper Studio collector runs can
differ by account/plan tier — check the API docs surfaced by the CLI (`bd docs` or the dashboard's
API reference) and adjust BASE_URL / the request below if your account uses a different path.
This script is a starting point, not guaranteed to match your exact API version.
"""

import json
import os
import sys
from pathlib import Path

import requests

BASE_URL = "https://api.brightdata.com"


def main():
    if len(sys.argv) != 3:
        print("Usage: python fetch_collector_output.py <collector_id> <pharmacy_name>")
        sys.exit(1)

    collector_id, pharmacy_name = sys.argv[1], sys.argv[2]

    api_key = os.environ.get("BRIGHTDATA_API_KEY")
    if not api_key:
        print("BRIGHTDATA_API_KEY not set. Add it to your .env and export it, then retry.")
        sys.exit(1)

    headers = {"Authorization": f"Bearer {api_key}"}

    # Fetch the most recent run's output for this collector.
    # Adjust this path if your Bright Data API version differs (check `bd docs` or dashboard).
    url = f"{BASE_URL}/datasets/v3/snapshot/{collector_id}"
    params = {"format": "json"}

    resp = requests.get(url, headers=headers, params=params, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    out_dir = Path(__file__).resolve().parent.parent / "docs" / "sample_output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{pharmacy_name}.json"

    with open(out_path, "w") as f:
        json.dump(data, f, indent=2)

    record_count = len(data) if isinstance(data, list) else "unknown"
    print(f"Saved {record_count} records to {out_path}")


if __name__ == "__main__":
    main()

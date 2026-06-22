#!/usr/bin/env python3
"""
Collect public Reddit comments from thread URLs for TakeMeter.

Usage:
    python scripts/collect_reddit_comments.py
    python scripts/collect_reddit_comments.py --from-json-dir data/raw

If live fetch returns HTTP 403, open each thread URL + ".json" in your browser
while logged into Reddit, save the file to data/raw/, then use --from-json-dir.

Output:
    data/arirang_comments.csv  (columns: text, label, notes, source_thread, comment_id)
"""

from __future__ import annotations

import argparse
import csv
import json
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

THREAD_URLS = [
    "https://www.reddit.com/r/bangtan/comments/1sbz544/arirang_postrelease_album_discussion_two_weeks/",
    "https://www.reddit.com/r/bangtan/comments/1t2dejj/arirang_after_1_month/",
    "https://www.reddit.com/r/bangtan/comments/1ryjlo6/bts_arirang_song_information_streaming/",
]

USER_AGENT = "python:ai201-takemeter:v1.0.0 (by /u/ai201student)"
MIN_CHARS = 3
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "arirang_comments.csv"
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

DELETED_MARKERS = {"[deleted]", "[removed]", ""}

try:
    import certifi

    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    SSL_CONTEXT = ssl.create_default_context()


def fetch_thread_json(url: str) -> list:
    json_url = url.rstrip("/") + ".json?limit=500&raw_json=1"
    req = urllib.request.Request(
        json_url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30, context=SSL_CONTEXT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def walk_comments(children, thread_url: str, rows: list) -> None:
    for child in children:
        if child.get("kind") != "t1":
            continue
        data = child["data"]
        body = (data.get("body") or "").strip()
        comment_id = data.get("id", "")

        if body.lower() not in DELETED_MARKERS and len(body) >= MIN_CHARS:
            rows.append(
                {
                    "text": body,
                    "label": "",
                    "notes": "",
                    "source_thread": thread_url,
                    "comment_id": comment_id,
                }
            )

        replies = data.get("replies")
        if isinstance(replies, dict):
            walk_comments(replies["data"]["children"], thread_url, rows)


def ingest_json_file(path: Path, rows: list) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list) or len(payload) < 2:
        raise ValueError(f"{path.name}: expected Reddit listing array with 2 elements")

    post_data = payload[0]["data"]["children"][0]["data"]
    thread_url = "https://www.reddit.com" + post_data.get("permalink", "")
    comments_listing = payload[1]["data"]["children"]
    before = len(rows)
    walk_comments(comments_listing, thread_url, rows)
    print(f"    {path.name}: +{len(rows) - before} comments")


def dedupe_rows(rows: list) -> list:
    seen: set[str] = set()
    unique: list = []
    for row in rows:
        key = row["comment_id"] or row["text"]
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return unique


def write_csv(rows: list) -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["text", "label", "notes", "source_thread", "comment_id"],
        )
        writer.writeheader()
        writer.writerows(rows)


def collect_from_urls() -> list:
    all_rows: list = []
    for i, url in enumerate(THREAD_URLS, start=1):
        print(f"[{i}/{len(THREAD_URLS)}] Fetching {url}")
        payload = fetch_thread_json(url)
        comments_listing = payload[1]["data"]["children"]
        before = len(all_rows)
        walk_comments(comments_listing, url, all_rows)
        print(f"    Collected {len(all_rows) - before} comments")
        time.sleep(1.5)
    return all_rows


def collect_from_json_dir(json_dir: Path) -> list:
    files = sorted(json_dir.glob("*.json"))
    if not files:
        raise FileNotFoundError(f"No .json files found in {json_dir}")
    all_rows: list = []
    for path in files:
        ingest_json_file(path, all_rows)
    return all_rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect r/bangtan Arirang comments")
    parser.add_argument(
        "--from-json-dir",
        type=Path,
        default=None,
        help="Load saved Reddit .json files instead of live fetch",
    )
    args = parser.parse_args()

    try:
        if args.from_json_dir:
            all_rows = collect_from_json_dir(args.from_json_dir)
        else:
            all_rows = collect_from_urls()
    except urllib.error.HTTPError as exc:
        print(f"HTTP error {exc.code}: {exc.reason}", file=sys.stderr)
        if exc.code == 403:
            print(
                "\nReddit blocked automated access. Workaround:\n"
                "  1. Open each thread URL + '.json' in your browser\n"
                "  2. Save files to data/raw/ (e.g. thread1.json)\n"
                "  3. Run: python scripts/collect_reddit_comments.py --from-json-dir data/raw\n",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(f"Failed: {exc}", file=sys.stderr)
        return 1

    all_rows = dedupe_rows(all_rows)
    write_csv(all_rows)

    print(f"\nSaved {len(all_rows)} comments to {OUTPUT_PATH}")
    if len(all_rows) < 200:
        print(
            f"Warning: only {len(all_rows)} comments collected. "
            "Reddit truncates deep threads in one request; save full .json exports if needed.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

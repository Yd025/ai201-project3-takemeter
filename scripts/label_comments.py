#!/usr/bin/env python3
"""Optional Groq batch suggestions — NOT used for final dataset labels. Use label_composer.py."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "arirang_comments.csv"
VALID_LABELS = ("news", "question", "album_thoughts", "member_thoughts")
LEGACY_THOUGHT_LABELS = {"thoughts", "reaction", "album-thoughts", "member-thoughts"}
BATCH_SIZE = 8
MAX_TEXT_CHARS = 1200

SYSTEM_PROMPT = """You classify Reddit comments from r/bangtan Arirang album megathreads.
Assign each comment exactly ONE label.

news — Shares factual or verifiable information (charts, sales, official links, streaming stats) with little personal argument.
question — Seeks information or help from others (meanings, links, genuine asks).
album_thoughts — Opinion, interpretation, review, or emotional response centered on the ALBUM, songs, production, lyrics, tracklist, or era/themes — not a specific member as the main focus.
member_thoughts — Opinion, interpretation, praise, or emotional response centered on one or more MEMBERS (vocals, rap, performance, growth, personality) — including short hype ("Jin killed it", "same!!", "I'm crying") when the comment is member- or fandom-identity focused.

Decision rules:
- Chart stat + celebration → news if the stat is the anchor.
- Genuine ask for info → question (not rhetorical opinion).
- Rhetorical opinion questions → album_thoughts or member_thoughts by topic, not question.
- Song/production/lyrics/album cohesion analysis → album_thoughts.
- Member vocal line, bias praise, individual performance → member_thoughts.
- Short "THIS ALBUM" hype with no member named → album_thoughts.
- Short "I feel the same" / ARMY identity / vague emotional agreement → member_thoughts.
- Both album and member mentioned: label by what the comment spends more words on or what the punchline is about.

Respond with ONLY valid JSON (no markdown):
{"labels": [{"id": 1, "label": "album_thoughts"}, ...]}
Use id numbers exactly as given. label must be one of: news, question, album_thoughts, member_thoughts"""


def load_rows() -> list[dict]:
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_rows(rows: list[dict]) -> None:
    fieldnames = ["text", "label", "notes", "source_thread", "comment_id"]
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def normalize_label(label: str) -> str:
    label = label.strip().lower().replace("-", "_")
    aliases = {
        "album_thoughts": "album_thoughts",
        "member_thoughts": "member_thoughts",
        "albumthoughts": "album_thoughts",
        "memberthoughts": "member_thoughts",
    }
    return aliases.get(label, label)


def parse_json_labels(raw: str) -> dict[int, str]:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.MULTILINE).strip()
    data = json.loads(raw)
    out: dict[int, str] = {}
    for item in data.get("labels", []):
        idx = int(item["id"])
        label = normalize_label(str(item["label"]))
        if label not in VALID_LABELS:
            raise ValueError(f"Invalid label {label!r} for id {idx}")
        out[idx] = label
    return out


def classify_batch(client: Groq, batch: list[tuple[int, str]]) -> dict[int, str]:
    lines = []
    for num, text in batch:
        snippet = text[:MAX_TEXT_CHARS].replace("\n", " ")
        lines.append(f'{num}. """{snippet}"""')
    user_msg = "Classify each numbered comment:\n\n" + "\n\n".join(lines)

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        temperature=0,
        max_tokens=400,
    )
    raw = response.choices[0].message.content or ""
    labels = parse_json_labels(raw)
    expected = {num for num, _ in batch}
    missing = expected - labels.keys()
    if missing:
        raise ValueError(f"Missing ids in model response: {sorted(missing)}")
    return labels


def main() -> int:
    parser = argparse.ArgumentParser(description="Label comments with Groq")
    parser.add_argument(
        "--remigrate-thoughts",
        action="store_true",
        help="Clear labels for legacy thoughts/reaction rows and re-label with album_thoughts/member_thoughts",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Re-label every row (clears all labels first)",
    )
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("Set GROQ_API_KEY in .env", file=sys.stderr)
        return 1

    rows = load_rows()

    if args.all:
        for row in rows:
            row["label"] = ""
    elif args.remigrate_thoughts:
        for row in rows:
            if row.get("label", "").strip() in LEGACY_THOUGHT_LABELS:
                row["label"] = ""
                row["notes"] = "remigrated to album_thoughts/member_thoughts taxonomy"

    unlabeled = [(i, r) for i, r in enumerate(rows) if not r.get("label", "").strip()]
    print(f"Total rows: {len(rows)}; to label: {len(unlabeled)}")

    if not unlabeled:
        print("Nothing to label.")
        counts = Counter(r["label"] for r in rows if r.get("label"))
        print("Distribution:", dict(counts))
        return 0

    client = Groq(api_key=api_key)
    done = 0

    for start in range(0, len(unlabeled), BATCH_SIZE):
        batch = unlabeled[start : start + BATCH_SIZE]
        batch_ids = [(idx + 1, r["text"]) for idx, r in batch]
        try:
            labels = classify_batch(client, batch_ids)
        except Exception as exc:
            print(f"Batch {start // BATCH_SIZE + 1} failed: {exc}", file=sys.stderr)
            time.sleep(2)
            continue

        for (row_idx, row), (num, _) in zip(batch, batch_ids):
            row["label"] = labels[num]
            if "remigrated" not in row.get("notes", ""):
                row["notes"] = "prelabeled: groq v2 — review before submit"
            done += 1

        save_rows(rows)
        print(f"Labeled {done}/{len(unlabeled)}")
        time.sleep(0.6)

    counts = Counter(r["label"] for r in rows if r.get("label"))
    print("Distribution:", dict(counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

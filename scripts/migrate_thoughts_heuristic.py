#!/usr/bin/env python3
"""Rule-based fallback: split unlabeled legacy rows into album_thoughts vs member_thoughts."""

from __future__ import annotations

import csv
import re
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "arirang_comments.csv"

MEMBER_PATTERN = re.compile(
    r"\b(jin|suga|yoongi|j-?hope|hobi|hoseok|rm|namjoon|namjoonie|joon|"
    r"jimin|jiminie|v|taehyung|taehy|tae\b|jungkook|jk\b|kook|"
    r"rap\s*line|vocal\s*line|maknae|hyung|bias|member)\b",
    re.I,
)
ALBUM_PATTERN = re.compile(
    r"\b(arirang|album|track\s*\d|tracklist|song|songs|lyrics?|production|"
    r"chorus|bridge|verse|cohesive|disc\b|title\s*track|era|comeback|"
    r"body to body|like animals|normal|swim|2\.0|into the sun|fya|no\.?\s*29)\b",
    re.I,
)
REACTION_PATTERN = re.compile(
    r"^(omg|same|yes|literally|this album|no words|i'?m crying|sobbing|"
    r"💜|😭|🔥|❤️|\W+)+$",
    re.I,
)


def classify(text: str) -> str:
    t = text.strip()
    lower = t.lower()

    if len(t) < 50 and REACTION_PATTERN.match(t.replace("\n", " ")):
        return "member_thoughts"

    member_hits = len(MEMBER_PATTERN.findall(t))
    album_hits = len(ALBUM_PATTERN.findall(t))

    if member_hits > album_hits:
        return "member_thoughts"
    if album_hits > member_hits:
        return "album_thoughts"
    if member_hits > 0 and album_hits > 0:
        # tie: longer mention wins by last significant noun — default member in fan threads
        return "member_thoughts" if member_hits >= album_hits else "album_thoughts"
    if len(t) < 60:
        return "member_thoughts"
    return "album_thoughts"


def main() -> None:
    rows = list(csv.DictReader(CSV_PATH.open(encoding="utf-8")))
    updated = 0
    for row in rows:
        if row.get("label", "").strip():
            continue
        row["label"] = classify(row["text"])
        row["notes"] = "heuristic v2 split — review album vs member"
        updated += 1

    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "notes", "source_thread", "comment_id"])
        w.writeheader()
        w.writerows(rows)

    from collections import Counter

    print(f"Filled {updated} rows")
    print(Counter(r["label"] for r in rows))


if __name__ == "__main__":
    main()

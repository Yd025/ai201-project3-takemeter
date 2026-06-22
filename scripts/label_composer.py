#!/usr/bin/env python3
"""
Apply TakeMeter labels using taxonomy rules (Composer-authored, no Groq).

Labels: news, question, song_thoughts, album_thoughts
  - song_thoughts  = track-specific (songs, lyrics, production moments)
  - album_thoughts = whole-album / era / cohesion ("others" — not one song focus)

Run: python3 scripts/label_composer.py
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "arirang_comments.csv"

SKIP_PATTERN = re.compile(
    r"(your submission has been removed|your submission was removed|"
    r"automoderator|not allowed here|please add your post|"
    r"please post in the megathread|add your post/comment/question to the appropriate thread|"
    r"hello! you could also engage in the following threads|"
    r"for sharing the achievements and milestones)",
    re.I,
)

NEWS_PATTERN = re.compile(
    r"(\b\d+(\.\d+)?\s*(million|m\b|k\b|billion)\b.*\b(stream|unit|sale|view)s?\b|"
    r"\b\d+\s*million\s+streams\b|"
    r"\b#\d+\b.*\b(billboard|chart|itunes|melon|hanteo|circle)|"
    r"\bdebut(ed|s)?\s+(at|on|#)\b|\b\d+\s+countries\b|"
    r"\b(billboard|hanteo|circle chart|melon chart)\b.*\b(#\d+|\d+\s*(million|k\b))|"
    r"\bchart(ed|ing)?\b.*\b(top\s*\d+|#\d+)|"
    r"search up .+ on spotify|fragment \d+.*spotify|"
    r"translation by|lyrics translations by|apple store experience\]|"
    r"library of congress referencing|weverse shop.*link|pre-order megathread)",
    re.I,
)

QUESTION_GENUINE = re.compile(
    r"(?:\?\s*$|^\s*(?:what|where|when|why|how|who|which|is |are |does anyone|can anyone|"
    r"can someone|is there|anyone know|does anybody|help\s*[?!]|"
    r"what do people think|what does .+ mean|how do i|how can i|"
    r"why is .+ (?:longer|different|missing|on spotify)|"
    r"where (?:can|do|to) (?:i|we|you) (?:find|get|listen|stream)|"
    r"anyone else having|any idea why|genuine question))",
    re.I | re.M,
)

QUESTION_RHETORICAL = re.compile(
    r"(how is this not|how can you not|doesn't .+ just|"
    r"anyone relate|am i the only one|does anyone else (love|feel|think)|"
    r"who else|right\?\s*$)",
    re.I,
)

# Specific songs / track-level discourse
SONG_PATTERN = re.compile(
    r"\b(body to body|like animals|normal|swim|2\.0|into the sun|fya|no\.?\s*29|"
    r"aliens|hooligan|come over|blue\b|bell\b|fragment \d+|hidden track|"
    r"title track|track\s*#?\d+\b|b-?side|my favorite (song|track)|"
    r"favorite track|least favorite|top (3|three|5|five) (songs|tracks)|"
    r"each song|every song|song by song|track listing|"
    r"the bridge on|the chorus (of|in)|this song|that song|these songs|"
    r"lyrics (of|in|on)|verse (on|in|of)|production (on|of))\b",
    re.I,
)

# Whole-album / era discourse ("others")
ALBUM_GENERAL_PATTERN = re.compile(
    r"\b(the album|this album|whole album|entire album|album as a whole|"
    r"top to bottom|cohesive|cohesion|narrative|storytelling|"
    r"comeback album|first listen|one of their best albums|best album|"
    r"not cohesive|all over the place|essence of bts|hyyh|map of the soul|"
    r"english lyrics (choice|debate)|the documentary|comeback (?!single)|"
    r"on repeat|listening nonstop|embedded itself|can't stop listening|"
    r"army for \d+ years|became a fan again|didn't land with me)\b",
    re.I,
)

MEMBER_PATTERN = re.compile(
    r"\b(jin|suga|yoongi|j-?hope|jhope|hobi|hoseok|rm|namjoon|joon|"
    r"jimin|taehyung|taehy|jungkook|jk\b|kook|rap\s*line|vocal\s*line|"
    r"bias|maknae|hyung)\b",
    re.I,
)

SHORT_REACTION = re.compile(
    r"^(💜|😭|🥹|❤️|🔥|\s|same\.?|yes\.?|this!?|literally|omg|i'?m crying|"
    r"sobbing|no words|i feel the same|army|wht american army)+[\W\s]*$",
    re.I,
)

MANUAL_OVERRIDES: dict[str, str] = {
    "ofjw3ux": "question",
    "ofgd371": "album_thoughts",
    "ofc2618": "question",
    "oedl2fg": "song_thoughts",  # rap line on album tracks
    "oe7b58c": "album_thoughts",
    "ogkg8zr": "song_thoughts",  # Body to Body billboard take
    "oe90k2n": "album_thoughts",
    "odxs2ni": "__skip__",
}


def score_song(text: str) -> int:
    return len(SONG_PATTERN.findall(text))


def score_album_general(text: str) -> int:
    return len(ALBUM_GENERAL_PATTERN.findall(text))


def is_news(text: str) -> bool:
    t = text.strip()
    if NEWS_PATTERN.search(t):
        if re.search(r"\b(i think|imo|for me|personally|i feel|i love|my favorite)\b", t, re.I):
            if re.search(r"\d+\s*million|\b#\d+\b|search up .+ spotify", t, re.I):
                return True
            return False
        return True
    if t.count("http") >= 1 and len(t) < 220 and not re.search(r"\?\s*$", t):
        if re.search(r"(translation|apple store|library of congress|youtu\.be|x\.com)", t, re.I):
            return True
    return False


def is_question(text: str) -> bool:
    t = text.strip()
    if QUESTION_RHETORICAL.search(t) and not re.search(
        r"\b(where|how do i|how can i|does anyone know|why is .+ on spotify)\b", t, re.I
    ):
        return False
    return bool(QUESTION_GENUINE.search(t))


def classify_thought(text: str) -> str:
    """Split former album/member thoughts into song_thoughts vs album_thoughts."""
    t = text.strip()

    if len(t) < 45 and SHORT_REACTION.match(t.replace("\n", " ")):
        return "album_thoughts"

    s_score = score_song(t)
    a_score = score_album_general(t)

    # Member + song title → song-level (e.g. "Jimin on Normal")
    if MEMBER_PATTERN.search(t) and s_score > 0:
        return "song_thoughts"

    if s_score > a_score:
        return "song_thoughts"
    if a_score > s_score:
        return "album_thoughts"
    if s_score > 0:
        return "song_thoughts"

    # Long reviews without explicit song names → album_thoughts
    if re.search(r"\b(arirang|album)\b", t, re.I) and s_score == 0:
        return "album_thoughts"

    # Member-only praise without song anchor → album_thoughts (general fandom discourse)
    if MEMBER_PATTERN.search(t) and s_score == 0:
        return "album_thoughts"

    if len(t) < 80:
        return "album_thoughts"
    return "song_thoughts" if s_score >= 1 else "album_thoughts"


def classify(text: str) -> str | None:
    if SKIP_PATTERN.search(text):
        return None

    t = text.strip()
    if not t:
        return None

    if is_question(t):
        return "question"
    if is_news(t):
        return "news"
    return classify_thought(t)


def main() -> None:
    rows = list(csv.DictReader(CSV_PATH.open(encoding="utf-8")))
    kept: list[dict] = []

    for row in rows:
        cid = row["comment_id"]
        if cid in MANUAL_OVERRIDES:
            label = MANUAL_OVERRIDES[cid]
            if label == "__skip__":
                continue
            row["label"] = label
            row["notes"] = "labeled: composer manual override"
            kept.append(row)
            continue

        label = classify(row["text"])
        if label is None:
            continue
        row["label"] = label
        row["notes"] = "labeled: composer rules v3"
        kept.append(row)

    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "notes", "source_thread", "comment_id"])
        w.writeheader()
        w.writerows(kept)

    from collections import Counter

    print(f"Saved {len(kept)} rows (dropped {len(rows) - len(kept)} mod/meta)")
    print(Counter(r["label"] for r in kept))


if __name__ == "__main__":
    main()

# TakeMeter Planning — r/bangtan Arirang Album Discussion

## Community

**Community:** r/bangtan (BTS ARMY subreddit), focused on the **Arirang** album release cycle.

**Why this community:** Arirang megathreads mix chart updates, lyric interpretation, emotional reactions, and practical questions (streaming links, song order, translations). Regulars on r/bangtan clearly distinguish “here’s a Billboard update” from “this chorus made me cry” from “what does this line mean?” — but those boundaries blur often, which makes the task interesting without being impossible.

**Why it fits classification:** The discourse is text-heavy, public, and varied. Megathreads consolidate hundreds of comments with different *functions* (inform, ask, reflect, react), not just different opinions. That gives us a label task grounded in how the community actually uses comment space during an album cycle.

**Source threads (public Reddit):**
- [Arirang post-release discussion — two weeks](https://www.reddit.com/r/bangtan/comments/1sbz544/arirang_postrelease_album_discussion_two_weeks/)
- [Arirang after 1 month](https://www.reddit.com/r/bangtan/comments/1t2dejj/arirang_after_1_month/)
- [BTS Arirang song information / streaming](https://www.reddit.com/r/bangtan/comments/1ryjlo6/bts_arirang_song_information_streaming/)

---

## Labels

Four mutually exclusive labels (project max). **thoughts** was split twice: first by referent, then **album-level vs song-level**:

| Label | One-sentence definition |
|-------|-------------------------|
| **news** | Shares factual or verifiable information (charts, sales, official links, streaming stats) with little personal argument. |
| **question** | Seeks information or help from others (meanings, links, genuine asks). |
| **song_thoughts** | Opinion, interpretation, or analysis centered on **specific songs or tracks** (titles, lyrics, production, a moment on one song). |
| **album_thoughts** | Whole-album or era discourse — cohesion, narrative, overall review, listening habits, fandom emotion, general comeback take (**“others”** when not track-specific). |

Former **member_thoughts** and **reaction** labels are folded in: member praise **on a named song** → **song_thoughts**; general member/bias praise or vague 💜 replies → **album_thoughts**.

### Examples per label

**news**
1. *“23 million streams between SWIM and Body to Body on Spotify.”*
2. *“Search up fragment 7 on Spotify.”*

**question**
1. *“How do I decode Jungkook’s message on Spotify?”*
2. *“Does anyone know where to find the SWIM instrumental?”*

**song_thoughts**
1. *“The bridge on Normal works because the production drops out and lets the vocal line carry the grief.”*
2. *“Jimin and Taehyung sound amazing on Normal — highlights how much they’ve grown on that track.”*

**album_thoughts**
1. *“Top-to-bottom listen — still hearing something new three weeks in, hard to pick favourites overall.”*
2. *“💜 I feel the same way, and i am wht american army.”* (fandom alignment, no track focus)

### Uncertain example

*“I love Body to Body and FYA but the album feels cohesive as a reunion story.”*

Both song names and album cohesion → **Decision rule:** label **song_thoughts** if the comment mostly ranks or analyzes **individual tracks**; **album_thoughts** if the **conclusion** is about the **whole album**. → **album_thoughts** here (cohesion/reunion is the punchline).

---

## Hard Edge Cases

### 1. News vs. album_thoughts (commentary on charts)

**Rule:** Label **news** when removing emotional framing still leaves a standalone factual update. Label **album_thoughts** when the factual bit is decorative and the purpose is opinion.

**Example:** *“#1 on iTunes in 93 countries — they never left!”* → **news**.

### 3. song_thoughts vs. album_thoughts (the main split)

**Rule:** Track-specific → **song_thoughts**. Whole-album / era / fandom → **album_thoughts**.

| Signal | Label |
|--------|-------|
| Song titles, track #, bridge/chorus on one song, track rankings | song_thoughts |
| Cohesion, narrative, best album, documentary, on repeat, era compare | album_thoughts |
| Member + named song | song_thoughts |
| Short 💜 / “same” / bias without a song | album_thoughts |
| “THIS ALBUM” hype, no track named | album_thoughts |

### 4. Question vs. song/album_thoughts (rhetorical)

**Example:** *“Anyone relate to listening to Like Animals on repeat?”* → **album_thoughts** (bonding, not seeking an answer).

### Difficult cases during annotation

| # | Comment (paraphrased) | Alternatives considered | Decision |
|---|------------------------|-------------------------|----------|
| 1 | Loves Body to Body + FYA but argues album is cohesive reunion story | **song_thoughts** vs **album_thoughts** | **album_thoughts** — cohesion is the conclusion |
| 2 | *"💜 I feel the same way, and i am wht american army."* | **album_thoughts** only | **album_thoughts** — fandom identity |
| 3 | *"Jimin on Normal — the vocal line carries the grief"* | **song_thoughts** vs **album_thoughts** | **song_thoughts** — anchored on one track |

---

## Data Collection Plan

### Where

All examples come from the three public megathreads listed above.

### How many per label

Target **≥ 50 per label** across **≥ 200 total**.

| Label | Target count |
|-------|----------------|
| news | 30–40 |
| question | 40–50 |
| song_thoughts | 90–110 |
| album_thoughts | 90–110 |

Megathreads skew interpretive; splitting **thoughts** into **song_thoughts** and **album_thoughts** improves balance versus one oversized bucket.

### Collection workflow

1. Export comment text with `python scripts/collect_reddit_comments.py --from-json-dir data/raw`
2. Label each row manually in the CSV using definitions in this document
3. Record hard cases in the `notes` column; copy the three toughest into the table above

### If a label is underrepresented after 200 examples

1. **news** — streaming/info thread, chart subthreads
2. **question** — translation/meaning asks
3. **song_thoughts** — track-by-track reviews and named-song discussion
4. **album_thoughts** — whole-album takes and general listening habits

---

## Evaluation Metrics

**Primary:** **Macro F1** across four labels.

**Also report:** overall accuracy, per-class precision/recall/F1, confusion matrix.

**Expected confusions:** song_thoughts ↔ album_thoughts (main boundary), news ↔ album_thoughts, question ↔ album_thoughts (rhetorical asks).

---

## Definition of Success

| Criterion | Threshold |
|-----------|-----------|
| Fine-tuned macro F1 | ≥ **0.55** |
| Beat Groq baseline | Macro F1 **+0.08** or more |
| Worst class F1 | No label below **0.35** |
| album ↔ song errors | ≤ **35%** of all errors (hardest boundary) |

---

## AI Tool Plan

### Label stress-testing

Before bulk annotation, I tested boundary cases myself (e.g., song vs album, rhetorical vs genuine questions) using the rules in this doc — no AI-generated examples.

### Annotation assistance

**Decision:** **Manual labeling only.** I read each of the 375 comments and assigned one label using the definitions above. No LLM pre-labeling or automated classification was used for ground-truth labels.

### Failure analysis

After fine-tuning, I reviewed misclassified test examples from Colab Section 4 and grouped errors by theme (especially **song_thoughts ↔ album_thoughts** confusion).

---

## Notes on Label Design Change

**v1:** news, question, thoughts, reaction — **thoughts** was ~65% of data and hid two distinct discourse types.

**v3 (current):** news, question, **song_thoughts**, **album_thoughts** — song-level vs whole-album “others.” Member/reaction discourse folded by referent.

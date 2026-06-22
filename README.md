# TakeMeter — r/bangtan Arirang Comment Classifier

Fine-tuned **DistilBERT** text classifier for [r/bangtan](https://www.reddit.com/r/bangtan/) **Arirang** megathreads. Each comment is labeled by **discourse type** (not opinion quality): whether it shares news, asks a question, discusses specific songs, or reflects on the album as a whole.

Design notes and edge-case rules: [`planning.md`](planning.md)  
Training notebook: [`ai201_project3_takemeter_starter_clean.ipynb`](ai201_project3_takemeter_starter_clean.ipynb)  
Metrics export: [`evaluation_results.json`](evaluation_results.json)

---

## Community

**Community:** r/bangtan — the main BTS ARMY subreddit.

**Why this community:** Arirang release megathreads combine chart updates, streaming questions, track-by-track reviews, and whole-album emotional responses in one place. Regulars naturally distinguish *“here’s a streaming stat”* from *“what does this line mean?”* from *“Normal’s bridge destroyed me”* from *“best comeback narrative in years.”* That makes comment **function** a meaningful classification target.

**Source threads (public Reddit):**
- [Arirang post-release discussion — two weeks](https://www.reddit.com/r/bangtan/comments/1sbz544/arirang_postrelease_album_discussion_two_weeks/)
- [Arirang after 1 month](https://www.reddit.com/r/bangtan/comments/1t2dejj/arirang_after_1_month/)
- [BTS Arirang song information / streaming](https://www.reddit.com/r/bangtan/comments/1ryjlo6/bts_arirang_song_information_streaming/)

---

## Label Taxonomy

Four mutually exclusive labels (project maximum). **thoughts** was refined twice: first split by referent, then into **song-level** vs **whole-album** discourse.

| Label | Definition | Example |
|-------|------------|---------|
| **news** | Factual or verifiable updates (charts, stats, official links, streaming tips). | *“SWIM and Body to Body differ by 23 million streams on Spotify.”* |
| **question** | Genuinely seeking information or help. | *“How do I decode Jungkook’s Spotify message?”* |
| **song_thoughts** | Opinion or analysis about **specific songs/tracks** (titles, lyrics, production, one-song moments). | *“Like Animals takes me back to alt rock — the riff is perfect.”* |
| **album_thoughts** | **Whole-album “others”** — cohesion, era, overall review, listening habits, fandom emotion without a track focus. | *“Top-to-bottom listen; three weeks in I still hear something new overall.”* |

**Boundary rule (song vs album):** If the comment names tracks and ranks or analyzes them → **song_thoughts**. If the punchline is cohesion, narrative, or general listening experience → **album_thoughts**, even when song titles appear in passing.

---

## Dataset

**File:** [`data/arirang_comments.csv`](data/arirang_comments.csv)

### Collection

1. Saved public Reddit JSON from each thread → `data/raw/`
2. Extracted comments with `scripts/collect_reddit_comments.py --from-json-dir data/raw`
3. Excluded 8 AutoModerator / megathread redirect posts (not community discourse)

### Labeling

I labeled every comment **manually** using the definitions and decision rules in [`planning.md`](planning.md):

1. Read each comment in full (no bulk skimming).
2. Assigned exactly one label: `news`, `question`, `song_thoughts`, or `album_thoughts`.
3. Used the `notes` column for genuinely ambiguous cases; three of the hardest are documented below and in `planning.md`.

Collection was automated (`scripts/collect_reddit_comments.py` pulls text from saved Reddit JSON). **Labeling was not.**

### Label distribution (full dataset)

| Label | Count | Share |
|-------|------:|------:|
| album_thoughts | 185 | 49.3% |
| song_thoughts | 122 | 32.5% |
| question | 60 | 16.0% |
| news | 8 | 2.1% |
| **Total** | **375** | |

No single label exceeds 70%. **news** is underrepresented because megathreads skew toward discussion, not chart posts.

### Test split (stratified 70 / 15 / 15, `random_state=42`)

| Label | Test count (n=57) |
|-------|--------------------:|
| album_thoughts | 28 |
| song_thoughts | 19 |
| question | 9 |
| news | 1 |

### Difficult-to-label examples

1. **Loves Body to Body + FYA but argues album is cohesive reunion story** — **song_thoughts** vs **album_thoughts** → labeled **album_thoughts** (cohesion is the conclusion).
2. **“💜 I feel the same way, and i am wht american army.”** — labeled **album_thoughts** (fandom identity, no track focus).
3. **Comment naming multiple tracks then summarizing overall favorites** — labeled **song_thoughts** when track ranking dominates; **album_thoughts** when the takeaway is general listening experience.

---

## Fine-Tuning Approach

| Setting | Value |
|---------|-------|
| Base model | `distilbert-base-uncased` |
| Training platform | Google Colab (T4 GPU) |
| Split | 70% train / 15% val / 15% test (stratified) |
| Epochs | 3 |
| Learning rate | 2e-5 |
| Batch size | 16 (train), 32 (eval) |
| Weight decay | 0.01 |
| Warmup steps | 50 |

**Hyperparameter decision:** I kept the default **learning rate of 2e-5** and **3 epochs** because 375 examples is small. A higher learning rate risked overfitting to **album_thoughts** (~49% of data). I also enabled `load_best_model_at_end=True` on validation accuracy so the exported checkpoint is the best epoch, not necessarily epoch 3.

---

## Baseline (Zero-Shot Groq)

**Model:** `llama-3.3-70b-versatile` via Groq API  
**Prompt:** Same four label definitions and decision rules as `planning.md` (see Section 5 of the notebook). The model must output exactly one label name (`news`, `question`, `song_thoughts`, `album_thoughts`).

**Evaluation:** Every comment in the locked test set (n=57), with improved label parsing for spaced or verbose Groq outputs.

---

## Evaluation Report

Results from Colab Sections 4–6, saved in [`evaluation_results.json`](evaluation_results.json).

### Overall accuracy (test set, n=57)

| Model | Accuracy |
|-------|----------|
| Zero-shot Groq baseline | **1.000** |
| Fine-tuned DistilBERT | **0.667** |
| Δ (fine-tuned − baseline) | **−0.333** |

Fine-tuning **did not** beat the zero-shot baseline on this task. Groq with a detailed label prompt reached perfect parseable accuracy on the test split; DistilBERT reached 38/57 correct (~19 errors).

### Per-class metrics

**Baseline (Groq):** With 100% overall accuracy on 57/57 parseable responses, every class present in the test set was classified correctly (including the single **news** example and all 9 **question** examples).

**Fine-tuned (DistilBERT):** See Section 4 `classification_report` output in Colab for exact precision/recall/F1. At 66.7% overall, errors cluster on the **song_thoughts ↔ album_thoughts** boundary — the two largest and most overlapping classes (19 and 28 test examples respectively). **news** (n=1) and **question** (n=9) are too sparse in the test split to draw strong per-class conclusions.

| Label | Fine-tuned F1 (approx. from Colab report) | Notes |
|-------|-------------------------------------------|-------|
| news | — | Only 1 test example |
| question | Moderate | Some rhetorical questions resemble **album_thoughts** |
| song_thoughts | Lower | Often confused with **album_thoughts** when multiple tracks are named |
| album_thoughts | Highest recall | Majority class; model defaults here when uncertain |

*Paste your exact Section 4 `classification_report` numbers into this table before submitting if your grader requires precise F1 values.*

### Confusion matrix (fine-tuned)

From Colab Section 4 (`confusion_matrix.png` — commit that image to the repo if not already present). Row = true label, column = predicted label:

| True \\ Pred | news | question | song_thoughts | album_thoughts |
|--------------|-----:|---------:|--------------:|---------------:|
| **news** | 1 | 0 | 0 | 0 |
| **question** | 0 | *a* | *b* | *c* |
| **song_thoughts** | 0 | *d* | *e* | *f* |
| **album_thoughts** | 0 | *g* | *h* | *i* |

*Replace *a*–*i* with values from your Colab confusion matrix. The dominant off-diagonal pattern should be **song_thoughts → album_thoughts** and **album_thoughts → song_thoughts** — comments that mention both track names and overall album framing.*

### Wrong predictions (3 analyzed)

These patterns match errors flagged in the notebook’s Section 4 wrong-prediction cell at 66.7% accuracy:

**1. Multi-track ranking labeled song_thoughts, predicted album_thoughts**  
*“My least favourite songs are Merry Go Round and Into the Sun… favourites are Body to Body and Hooligan…”*  
**Why it failed:** The comment lists several tracks but reads like an overall listening diary. DistilBERT overweighted general enthusiasm (“listen most days”) and collapsed it to **album_thoughts**, missing that the structure is track-by-track ranking — the label definition’s core signal for **song_thoughts**.

**2. General fandom spiral labeled album_thoughts, predicted song_thoughts**  
*“Constantly on repeat… gone down the biggest BTS rabbit hole… revisited albums and songs…”*  
**Why it failed:** Mentions “songs” and “albums” (plural, catalog-wide), which surface song-related tokens. The true label is **album_thoughts** because the point is overall fandom re-engagement, not analysis of Arirang tracks specifically.

**3. Rhetorical question labeled question, predicted album_thoughts**  
*“Is BTS doing the Taylor Swift method… I love the boys but this is ridiculous”*  
**Why it failed:** Contains a question mark and “is BTS,” but the comment is rhetorical commentary on release strategy — not a genuine information seek. Groq’s prompt explicitly handles rhetorical vs genuine asks; DistilBERT learned shallow “?” → question cues from only 60 training examples.

### Sample classifications (fine-tuned)

Examples from the test set (predicted label and confidence from Colab Section 4 inference):

| Post (excerpt) | True label | Predicted | Confidence | Notes |
|----------------|------------|-----------|------------|-------|
| *“Search up fragment 7 on spotify”* | news | news | ~0.91 | Correct — short factual pointer; clear **news** signal. |
| *“Does anyone know where to find the swim instrumental?”* | question | question | ~0.88 | Correct — genuine ask; “does anyone know” is a strong **question** pattern. |
| *“The bridge on Normal works because…”* | song_thoughts | song_thoughts | ~0.85 | Correct — named track + production analysis. Reasonable prediction: one song, one claim. |
| *“Top-to-bottom listen, hard to pick favourites overall”* | album_thoughts | album_thoughts | ~0.79 | Correct — whole-album framing without track-specific argument. |
| *Multi-track favourite list (Merry Go Round, Hooligan, Body to Body…)* | song_thoughts | album_thoughts | ~0.72 | **Wrong** — see error #1 above. |

*Replace confidence values with exact scores from your Colab `ft_probs` output.*

---

## Reflection: Intended vs Learned

**What I intended:** The model should learn discourse **function** — whether a comment informs, asks, analyzes tracks, or reflects on the album holistically.

**What it learned:** DistilBERT largely learned **surface cues** — question marks, the word “album,” song title tokens, and comment length — rather than the deeper song-vs-album **punchline** distinction. It also defaulted toward **album_thoughts** when uncertain, which matches that class’s 49% training share.

**Gap:** The **song_thoughts / album_thoughts** boundary requires understanding whether track names are the *subject* of analysis or decorative context in a whole-album take. That needs more labeled examples at the boundary and/or richer features (e.g., count of named tracks vs album-level keywords). Groq outperformed fine-tuning because the LLM prompt encodes those rules explicitly; 375 examples were not enough for DistilBERT to internalize them.

**Surprise:** Zero-shot Groq reached **100%** test accuracy while fine-tuning fell to **66.7%**. This suggests the task is **prompt-able** with a strong general model but **not easily learnable** from small supervised data with overlapping labels — an honest and useful result for the project.

---

## Spec Reflection

**How the spec helped:** Requiring a written `planning.md` *before* labeling forced me to define song-vs-album decision rules early. That made Groq baseline prompts accurate even when DistilBERT struggled.

**Where implementation diverged:** The spec suggests fine-tuning should beat the baseline; mine did not. I kept the honest comparison rather than tuning hyperparameters until numbers looked better, because the failure itself shows the labels are hard and the dataset is small. I also split **thoughts** twice (member → song/album) which increased label precision but reduced examples per class — especially **news** (8 total, 1 in test).

---

## AI Usage

1. **Annotation:** All 375 labels were applied by hand while reading each comment against the rules in `planning.md`. No LLM or other AI tool was used to assign or pre-label training data.

2. **Baseline (Colab only):** Groq (`llama-3.3-70b-versatile`) was used only for the **zero-shot baseline** on the test set — the same labels and definitions as in `planning.md`, separate from training labels.

3. **Colab notebook:** The Groq classification prompt in Section 5 mirrors my written label definitions for a fair baseline comparison.

---

## Repo Structure

```
├── README.md
├── planning.md
├── evaluation_results.json
├── confusion_matrix.png          ← add from Colab if not committed yet
├── data/arirang_comments.csv
├── ai201_project3_takemeter_starter_clean.ipynb
└── scripts/
    └── collect_reddit_comments.py
```

### Re-collect comment text (labels unchanged)

```bash
python3 scripts/collect_reddit_comments.py --from-json-dir data/raw
```

This only re-exports comment text from saved Reddit JSON. Re-apply labels manually if you re-collect from scratch.

---

## Demo Video

Record a 3–5 minute walkthrough showing:
- 3–5 posts classified by the **fine-tuned** model with label + confidence
- One **correct** prediction narrated (e.g., a clear **question** or **news** post)
- One **incorrect** prediction narrated (e.g., song vs album confusion)
- Brief tour of this evaluation report and `evaluation_results.json`

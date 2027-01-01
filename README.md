# Cognisyntax Content Agent

## January 2027 · 150 days of DSA

The Instagram account is **[@cogni_syntax](https://www.instagram.com/cogni_syntax/)**. The GitHub repository retains its original name so existing workflow links and image URLs stay valid.

Start with [Telegram setup](TELEGRAM.md) and [the daily plan](DSA150.md). The earlier three-post example below is an optional classic format.

## Archived three-post example

Read [LAUNCH.md](LAUNCH.md) first. Review the exact JPEGs and posts.json in
[episode 001](review/001-two-snacks). Only a reviewed snapshot may be scheduled.
Live delivery defaults to disabled. Use the GitHub review workflow for scheduling.

Local DSA creation, import and rendering execute the supplied Python solution.
Use only reviewed code on an isolated machine without credentials.
For the template, run `python run.py dsa render examples/001-two-snacks.json`.
Place the resulting numbered folder under review/ for a new episode.

## General mode (all platforms)

Give it one technical topic. You get back a reviewed, ready-to-post content package:

| Platform | You get |
|---|---|
| **Instagram** | 6–10 carousel slides as 1080×1350 PNGs, 3–5 Story frames (1080×1920), caption, hashtags, alt text, Reel script |
| **LinkedIn** | Technical post, poll, discussion prompt, link comment, follow-up explanation |
| **Website** | Interactive lesson page: prediction question, 2 clues, reveal, code, misconceptions, challenge, quiz, reflection, saved progress, FAQ, SEO/AEO structured data |
| **Review** | Rubric score out of 100, blocking issues, "verify before publishing" list, approval checklist |

Every episode follows *Can You Think Like an AI Engineer?*: failure → prediction → clues → reveal → challenge → next concept.

## How it works

```
topic (+ optional notes file)
   │
   ▼
1. Canonical lesson ── Claude writes the single source of truth
   │
   ▼
2. Independent review ── a second model scores it on the 100-point rubric
   │   below 80 or any blocking issue → revise (max 2 rounds)
   ▼
3. Platform adapters ── Instagram, LinkedIn, Website (in parallel, same lesson version)
   │
   ▼
4. Render ── PNG slides, HTML lesson, Markdown copy, REVIEW.md
   │
   ▼
5. Human approval ── nothing is "approved" until a person runs `approve`
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then paste your ANTHROPIC_API_KEY into .env
```

## Use

```bash
# See a finished example first (no API key needed)
python run.py render examples/rag_stale_policy.json

# Create a new episode
python run.py create "Why your RAG chatbot answers with outdated policies" --track ai_engineering
python run.py create "Sliding window vs two pointers" --track dsa
python run.py create "Why your cache makes the database slower" --track system_design

# Build it from your own notes, article or code
python run.py create "Consistent hashing" --track system_design --source my_notes.md

# After you've read REVIEW.md and checked the content
python run.py approve output/<slug> --by "Rini"

# Edited package.json by hand? Re-render without calling the API
python run.py render output/<slug>
```

Output goes to `output/<slug>/`:

```
REVIEW.md                  ← read this first
package.json               ← everything, editable, re-renderable
instagram/slide_01_hook.png … story_01_quiz.png, instagram.md
linkedin/linkedin.md
website/<slug>.html        ← open in a browser
```

## Customise

| What | Where |
|---|---|
| Brand voice, guardrails, platform rules | `agent/prompts.py` |
| Colours, handle, website URL | `agent/config.py` or `.env` |
| Models, pass mark, revision rounds | `.env` (`BS_MODEL`, `BS_REVIEW_MODEL`, `BS_PASS_THRESHOLD`, `BS_MAX_REVISIONS`) |
| Slide design | `agent/render_carousel.py` |
| Website page | `agent/templates/lesson.html.j2` |
| Output structure | `agent/schemas.py` |

## Notes

- **Publishing is manual for now.** The agent produces approved packages; you post them. Instagram and LinkedIn API publishing can be added as a step after `approve`.
- **Story frames** leave a dashed area where you add Instagram's native poll/quiz/slider sticker in the app, so the interaction stays real.
- **Website progress** is saved in the learner's browser (localStorage). Accounts and server-side progress are a later step.
- A typical episode makes 5–7 API calls (lesson, 1–3 reviews, 3 adapters).
- Fonts: Inter (SIL OFL) and DejaVu Sans Mono are bundled in `agent/fonts` with their licenses.

---

# DSA mode 🤖

Every DSA episode is **two posts from one problem**, hosted by **Bit**, the Cognisyntax robot mascot:

| Post | Slides | What's on them |
|---|---|---|
| **1. Challenge** | 5 | Cover with difficulty meter → problem + example + trap alert → hint 1 → hint 2 → 3 levels to comment + rewards |
| **2. Walkthrough** | 12–15 | The trap → real-life story → code-to-life mapping → concepts → step-by-step traces → code → complexity → where it's used in real systems + related problems → interview follow-ups → Hall of Engineers (winners) |

Bit changes expression to match each slide: curious, thinking, hint, shocked (traps), aha, celebrate.

```bash
python run.py dsa next                     # what the roadmap says to post next
python run.py dsa create                   # next pattern on the roadmap
python run.py dsa create --pattern "Sliding Window" --difficulty Medium
python run.py dsa create --problem "merge overlapping intervals"

# after the challenge post has collected answers
python run.py dsa winners output/dsa/003-<slug> --first @asha --clearest @dev --boss @neel
python run.py dsa approve output/dsa/003-<slug> --by "Rini"

# see the finished example (no API key needed)
python run.py dsa render examples/dsa_002_find_duplicate.json
```

Output in `output/dsa/<number>-<slug>/`:

```
1_challenge/slide_01..05.png
2_walkthrough/slide_01..15.png
CAPTIONS.md        ← both captions, hashtags, answer key, pre-post checklist
package.json       ← edit by hand, then `dsa render` again
```

## Safety nets

1. **Tested code.** The solution runs against the example and 5+ edge-case tests in a separate Python
   process (10-second timeout). If it fails, Claude fixes it (up to 2 rounds). If it still fails, the package
   is marked `needs_human_fix`. `dsa render` re-runs the tests, so hand edits are checked too.
2. **Independent review.** A second model checks the algorithm, every trace number, and that the hints don't
   give the answer away. Below 80/100 → one revision.
3. **Your eyes.** CAPTIONS.md ends with a checklist. Nothing is `approved` until you run `dsa approve`.

Note: the verifier runs AI-written code on your machine. It is isolated from this project and time-limited,
but not a full sandbox. Read the solution before running on a machine with sensitive files.

## The roadmap

16 patterns × 3 problems ≈ 48 challenges, from Arrays & Hashing to Tries & Bit Manipulation
(see `agent/dsa/roadmap.py`). Progress is saved in `data/dsa_roadmap.json`, so `dsa create` always
picks the next slot and never repeats a problem.

## Tune it

| What | Where |
|---|---|
| Teaching voice, real-life examples, accuracy rules | `agent/dsa/prompts.py` |
| Bit's look and expressions | `agent/dsa/avatar.py` |
| Slide blocks (meter, mapping table, cards, callouts) | `agent/dsa/blocks.py` |
| Slide order for each post | `agent/dsa/slides.py` |
| Pattern order and difficulty mix | `agent/dsa/roadmap.py` |

# BeyondSyntax Content Agent

## Start here: DSA posts on Instagram, posted automatically

No API key needed. You generate content with the free claude.ai chat, the agent tests the code
and draws the slides, and GitHub posts them on schedule.

```bash
pip install -r requirements.txt
cp .env.example .env                       # set BS_INSTAGRAM_HANDLE=@yourhandle

python run.py dsa prompt                   # 1. writes prompts/next_prompt.md → paste into claude.ai
python run.py dsa import reply.json        # 2. save Claude's reply as reply.json → tested + rendered
python run.py ig schedule output/dsa/001-<slug>   # 3. queue: challenge tomorrow, walkthrough 2 days later
git add publish data && git commit -m "Schedule #001" && git push          # 4. GitHub posts it
```

One-time setup for auto-posting (Instagram professional account, Meta token, GitHub):
**[INSTAGRAM_SETUP.md](INSTAGRAM_SETUP.md)**.

Each episode becomes **3 Instagram posts**: the challenge (5 slides), walkthrough Part 1, which explains
it (up to 10), and walkthrough Part 2, which codes it (up to 10). Instagram's API allows at most
10 slides per carousel.

| Command | What it does |
|---|---|
| `dsa next` | What the roadmap says to post next |
| `dsa prompt [--pattern X] [--difficulty Medium] [--problem "..."]` | Prompt for claude.ai (no API key) |
| `dsa import reply.json` | Validate, test the solution, render all posts. If tests fail, writes `prompts/fix_prompt.md` to paste back |
| `dsa create` | Same as prompt+import in one step, **if** you add an ANTHROPIC_API_KEY later |
| `dsa winners <folder> --first @a --clearest @b --boss @c` | Put winners on the walkthrough |
| `ig check` | Test your Instagram token, show quota |
| `ig schedule <folder> [--at T1 T2 T3]` | Queue an episode's posts (times: `"2026-12-05 19:00"`, `tomorrow`, `+3d`, `now`) |
| `ig queue` | Show what's scheduled / published / failed |
| `ig publish-due [--dry-run]` | Post what's due (GitHub runs this every 30 minutes) |
| `ig refresh-token` | New 60-day token (GitHub can do this monthly for you) |

> The website and LinkedIn parts below are on hold but still work.

---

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

Every DSA episode is **two posts from one problem**, hosted by **Bit**, the BeyondSyntax robot mascot:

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

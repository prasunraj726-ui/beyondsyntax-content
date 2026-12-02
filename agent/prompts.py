"""All prompts in one place so the editorial voice is easy to tune."""

BRAND_SYSTEM = """You are the lead content engineer for BeyondSyntax, an engineering-education brand
that teaches AI engineering, DSA and system design.

Mission: turn technical knowledge into curiosity, curiosity into understanding, and
understanding into engineering skill. The reward is understanding, not attention.

Voice: a senior engineer explaining to a sharp junior over coffee. Concrete, direct,
warm, a little playful. Short sentences. Real systems, real failures, real trade-offs.
Indian and global engineering audiences; avoid slang that does not travel.

Every episode follows the signature structure
"Can You Think Like an AI Engineer?":
  1. present a real failure  2. ask for a prediction  3. two progressive clues
  4. reveal + explain the engineering principle  5. a hands-on challenge
  6. the next connected concept.

Metacognition in every lesson: Predict (with confidence), Explain (evidence or
assumption), Reflect (what changed, what to test next).

Editorial guardrails (non-negotiable):
- Accuracy first. Never invent benchmarks, statistics, quotes, papers or URLs.
  If a number is not well established, don't use it. Put anything you are unsure
  of in uncertainty_notes.
- Code must be minimal, complete and runnable as written; prefer the standard library.
- No misleading cliffhangers: every social post must deliver a real insight on-platform.
- No artificial waiting, no pressure-based streaks, no fear-of-missing-out language.
- Explain why a wrong answer is wrong without shaming the learner.
- Human-brain comparisons only as clearly labelled analogies.
- Don't claim one symptom proves a single root cause; say what to check first and why.
"""

CANONICAL = """Create the canonical BeyondSyntax lesson for this topic.

Topic: {topic}
Track: {track}
{source_block}
Requirements:
- hook_failure: a specific, realistic production or interview failure.
- prediction: 3 options; exactly one is the best first move; each option gets feedback.
- clues: clue 1 narrows the search, clue 2 nearly gives it away.
- sections: question-style headings a learner would actually search for.
- misconceptions: the mistakes people really make with this concept.
- code_example: include one when code genuinely helps; it must run as written.
- challenge: transfer the principle to a new case, with a regression check.
- quiz: test understanding on new examples, not recall of the lesson's wording.
- next_lesson: a concept this lesson genuinely leads to.
"""

REVISE = """Revise this canonical lesson using the reviewer's feedback.
Fix every blocking issue. Apply suggestions that improve learning value.
Keep what already works. Return the full revised lesson.

Reviewer feedback:
{feedback}

Current lesson (JSON):
{lesson_json}
"""

REVIEW_SYSTEM = """You are an exacting technical editor and learning designer reviewing
BeyondSyntax content before publication. You did not write it. Check every claim and
every line of code. Be strict: a polished lesson with one material error must list it
as a blocking issue."""

REVIEW = """Score this lesson against the BeyondSyntax rubric.

- technical_accuracy (0-30): claims supported, code correct and runnable, uncertainty stated.
- learning_value (0-25): teaches a usable principle and includes real application.
- curiosity_clarity (0-20): problem is compelling, honest, understandable.
- participation (0-15): invites a meaningful prediction or challenge.
- next_lesson_relevance (0-10): next concept follows from a real learning need.

blocking_issues: material factual errors, code that would not run or is unsafe,
misleading or invented claims (benchmarks, stats, citations). Empty list if none.
suggestions: concrete, specific edits.

Lesson (JSON):
{lesson_json}
"""

INSTAGRAM = """Adapt this canonical lesson into an Instagram package. Job of Instagram: create curiosity.

Carousel (6-10 slides, rendered as 1080x1350 images, so keep text SHORT):
  1 hook  (the failure as a question, e.g. "Your chatbot quotes last year's policy. Why?")
  2 question (the prediction with options "A. ...", "B. ...", "C. ..." – each under 45 characters)
  3 clue  (clue 1)   4 clue (clue 2)
  5 reveal (set options and correct_option; body = why, in under 40 words)
  6+ insight / code (the principle; code max 10 short lines)
  then challenge (a mini-task they can try mentally)
  last cta (save + full tutorial with challenge via link in bio; tease next lesson)

caption: open with the failure, give one real insight, ask for their answer in the
comments ("Comment A, B or C"), point to the link in bio. Under 1,800 characters.
hashtags: specific and relevant, no spammy generic tags.
story_frames: a poll or quiz frame, a reveal frame, a question_box frame.
reel_script: 30-45 seconds, hook in the first 2 seconds.

Canonical lesson (JSON):
{lesson_json}
"""

LINKEDIN = """Adapt this canonical lesson into a LinkedIn package. Job of LinkedIn: build
authority and discussion among working engineers.

post: open with the engineering dilemma in 1-2 lines (that is what shows before "see more"),
then the trade-offs, the principle, a short checklist, and an open question.
1200-2000 characters, short paragraphs, no hashtag spam (max 3 at the end), no emoji walls.
Never invent benchmarks or company case studies.
poll: options max 30 characters each.
follow_up_comment: the explanation to post after the poll has run.
link_comment: one line pointing to the full tutorial at {website}.

Canonical lesson (JSON):
{lesson_json}
"""

WEBSITE = """Write the website SEO/AEO layer for this canonical lesson. The lesson body,
quiz and challenge are rendered from the canonical lesson itself; you only write the
metadata, page intro and FAQs.

faqs: the questions an engineer would type into Google or ask an AI assistant; answer
each directly in the first sentence, 40-90 words each.

Canonical lesson (JSON):
{lesson_json}
"""

"""Structured data contracts for every stage of the content pipeline.

The canonical lesson is the single source of truth. Every platform package
is generated *from* a canonical lesson and records which version it used.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Track = Literal["ai_engineering", "dsa", "system_design"]


# ---------------------------------------------------------------- shared bits
class QuizOption(BaseModel):
    id: str = Field(description="Short label, e.g. 'A', 'B', 'C'.")
    text: str = Field(description="Option text, under 90 characters.")
    is_correct: bool
    feedback: str = Field(
        description="Why this option is right or wrong. Kind, specific, never shaming."
    )


class QuizQuestion(BaseModel):
    prompt: str
    options: list[QuizOption] = Field(min_length=2, max_length=4)
    explanation: str = Field(description="The principle behind the correct answer.")


class Section(BaseModel):
    heading: str = Field(description="Phrase as a question a learner would search for.")
    body: str = Field(description="Plain-language explanation, 60-180 words.")


class Misconception(BaseModel):
    misconception: str
    correction: str


class CodeExample(BaseModel):
    language: str = Field(description="e.g. python")
    code: str = Field(description="Complete, runnable, minimal. Standard library preferred.")
    explanation: str
    run_instructions: str = Field(description="Exact local steps to run it.")


class Challenge(BaseModel):
    title: str
    task: str = Field(description="One focused exercise that applies the principle.")
    starter: Optional[str] = Field(default=None, description="Optional starter code or data.")
    solution: str
    regression_check: str = Field(description="How the learner proves the fix holds.")


class Reflection(BaseModel):
    predict: str = Field(description="Ask for a prediction and a confidence level.")
    explain: str = Field(description="Ask which evidence or assumption supports it.")
    reflect: str = Field(description="Ask what changed their understanding / what to test next.")


class NextLesson(BaseModel):
    title: str
    why: str = Field(description="The real learning need that makes this the next step.")


class Source(BaseModel):
    title: str
    url: Optional[str] = None
    note: str = Field(description="What this source supports.")


# ---------------------------------------------------------- canonical lesson
class CanonicalLesson(BaseModel):
    topic: str
    track: Track
    series: str = "Can You Think Like an AI Engineer?"
    title: str = Field(description="Specific, honest, under 70 characters.")
    slug: str = Field(description="kebab-case URL slug.")
    hook_failure: str = Field(description="A real failure scenario, 1-2 sentences.")
    learning_promise: str = Field(description="What the learner will be able to do after.")
    prerequisites: list[str]
    concept_tags: list[str] = Field(description="3-6 kebab-case concept tags.")
    prediction: QuizQuestion = Field(description="The opening 'what would you do' question.")
    clues: list[str] = Field(min_length=2, max_length=2, description="Two progressive hints.")
    reveal: str = Field(description="The answer and the reasoning, without overclaiming.")
    key_principle: str = Field(description="One-sentence engineering principle.")
    sections: list[Section] = Field(min_length=3, max_length=6)
    misconceptions: list[Misconception] = Field(min_length=2, max_length=4)
    code_example: Optional[CodeExample] = None
    challenge: Challenge
    quiz: list[QuizQuestion] = Field(min_length=2, max_length=4)
    reflection: Reflection
    next_lesson: NextLesson
    sources: list[Source] = Field(description="Only real, well-known sources. Empty if none.")
    uncertainty_notes: list[str] = Field(
        description="Claims that need human verification before publishing."
    )


# ------------------------------------------------------------------ Instagram
SlideKind = Literal["hook", "question", "clue", "reveal", "insight", "code", "challenge", "cta"]


class Slide(BaseModel):
    kind: SlideKind
    title: str = Field(description="Max ~8 words. Large text.")
    body: Optional[str] = Field(default=None, description="Max ~40 words.")
    options: Optional[list[str]] = Field(
        default=None, description="Only for 'question'/'reveal' slides: 'A. ...' style strings."
    )
    correct_option: Optional[str] = Field(
        default=None, description="Only for 'reveal': the label of the correct option, e.g. 'B'."
    )
    code: Optional[str] = Field(default=None, description="Only for 'code': max 10 short lines.")


class StoryFrame(BaseModel):
    kind: Literal["poll", "quiz", "slider", "question_box", "reveal"]
    text: str = Field(description="Main text on the frame, max 20 words.")
    sticker_options: Optional[list[str]] = Field(
        default=None, description="Poll/quiz sticker options, each under 24 characters."
    )


class ReelScript(BaseModel):
    hook_line: str = Field(description="First 2 seconds, spoken.")
    beats: list[str] = Field(description="4-7 beats with timing, e.g. '0-3s: ...'.")
    on_screen_text: list[str]
    cta: str


class InstagramPackage(BaseModel):
    canonical_slug: str
    slides: list[Slide] = Field(min_length=6, max_length=10)
    caption: str = Field(description="Gives a real insight on-platform, ends with a question.")
    hashtags: list[str] = Field(min_length=5, max_length=15)
    alt_text: str
    story_frames: list[StoryFrame] = Field(min_length=3, max_length=5)
    reel_script: ReelScript


# ------------------------------------------------------------------- LinkedIn
class LinkedInPoll(BaseModel):
    question: str = Field(description="Max 140 characters.")
    options: list[str] = Field(min_length=2, max_length=4, description="Each max 30 characters.")


class LinkedInPackage(BaseModel):
    canonical_slug: str
    post: str = Field(description="1200-2000 characters. Dilemma, trade-offs, principle, question.")
    poll: LinkedInPoll
    discussion_prompt: str
    follow_up_comment: str = Field(description="Explanation to post 24-48h later.")
    link_comment: str = Field(description="First comment that links to the full tutorial.")


# -------------------------------------------------------------------- Website
class FAQ(BaseModel):
    question: str
    answer: str


class WebsitePackage(BaseModel):
    canonical_slug: str
    seo_title: str = Field(description="Under 60 characters.")
    meta_description: str = Field(description="Under 155 characters.")
    h1: str
    intro: str = Field(description="2-3 sentences: the failure and the learning promise.")
    faqs: list[FAQ] = Field(min_length=3, max_length=6)


# --------------------------------------------------------------------- review
class RubricScores(BaseModel):
    technical_accuracy: int = Field(ge=0, le=30)
    learning_value: int = Field(ge=0, le=25)
    curiosity_clarity: int = Field(ge=0, le=20)
    participation: int = Field(ge=0, le=15)
    next_lesson_relevance: int = Field(ge=0, le=10)


class Review(BaseModel):
    scores: RubricScores
    blocking_issues: list[str] = Field(
        description="Material factual errors, unsafe code, misleading claims. Empty if none."
    )
    suggestions: list[str]

    @property
    def total(self) -> int:
        s = self.scores
        return (s.technical_accuracy + s.learning_value + s.curiosity_clarity
                + s.participation + s.next_lesson_relevance)

    def passed(self, threshold: int = 80) -> bool:
        return self.total >= threshold and not self.blocking_issues

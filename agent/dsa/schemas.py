"""One DSAProblem feeds both posts: the challenge carousel and the walkthrough carousel."""
from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

Mood = Literal["curious", "thinking", "hint", "shocked", "aha", "celebrate"]


class Example(BaseModel):
    args: list[Any] = Field(description="Positional arguments for the solution function, as JSON values.")
    expected: Any = Field(description="Exact expected return value.")


class Trap(BaseModel):
    wrong_idea: str = Field(description="The tempting wrong approach, one line. e.g. 'sum(nums) - n(n+1)/2'")
    why_tempting: str
    why_fails: str = Field(description="Plain-language reason, tied to the example's numbers.")
    trap_output: Optional[str] = Field(default=None, description="What the wrong idea returns on the example.")


class MapRow(BaseModel):
    code: str = Field(description="Code-side term, max 28 chars, e.g. 'nums[i]'")
    life: str = Field(description="Everyday equivalent, max 60 chars")


class RealLife(BaseModel):
    title: str = Field(description="Max 8 words, e.g. 'It's a city of one-way signposts'")
    scenario: str = Field(description="An everyday situation an Indian college student knows, 30-60 words.")
    mapping: list[MapRow] = Field(min_length=3, max_length=5)
    where_it_is_used: list[str] = Field(
        min_length=2, max_length=4,
        description="Real software/systems where this idea is genuinely used, each max 70 chars.")


class Concept(BaseModel):
    title: str = Field(description="Max 8 words")
    explanation: str = Field(description="As if to a friend, 35-70 words, no jargon without explaining it.")
    visual: Optional[str] = Field(default=None, description="Optional small monospace diagram/trace, max 8 lines, 34 chars wide.")


class Step(BaseModel):
    title: str = Field(description="Max 6 words")
    explanation: str = Field(description="25-55 words")
    trace: Optional[str] = Field(default=None, description="Monospace trace on the example, max 7 lines, 34 chars wide.")


class FollowUp(BaseModel):
    question: str = Field(description="An interviewer follow-up question")
    answer: str = Field(description="Short answer, max 25 words")


class DSAProblem(BaseModel):
    number: int = 0
    pattern: str = Field(description="e.g. 'Two Pointers', 'Sliding Window'")
    difficulty: Literal["Easy", "Medium", "Hard"]
    title: str = Field(description="Catchy, max 7 words, e.g. 'Find the duplicate. No extra space.'")
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,79}$")
    hook: str = Field(description="Cover-slide question, max 12 words, creates curiosity honestly.")
    story: str = Field(description="The problem in your own words, 25-45 words. Never copy LeetCode text.")
    rules: list[str] = Field(min_length=1, max_length=4, description="Constraints, each max 32 chars.")
    function_name: str
    example: Example
    trap: Trap
    hints: list[str] = Field(min_length=2, max_length=2, description="Hint 1 reframes; hint 2 nearly gives it away. Each 20-45 words. Never name the algorithm.")
    hint_visuals: list[Optional[str]] = Field(default=[None, None], description="Optional monospace visual for each hint (with '?' blanks).")
    levels: list[str] = Field(min_length=3, max_length=3, description="Lv1 warm-up (about the trap), Lv2 solve with target complexity, Lv3 boss (prove/why). Each max 45 chars.")
    real_life: RealLife
    concepts: list[Concept] = Field(min_length=2, max_length=3)
    steps: list[Step] = Field(min_length=2, max_length=3)
    key_insight: str = Field(description="The one sentence to remember, max 20 words.")
    solution_code: str = Field(description="Complete Python 3, standard library only, defines function_name. Max 16 lines, short comments.")
    time_complexity: str
    space_complexity: str
    complexity_why: str = Field(description="Why, in max 30 words.")
    tests: list[Example] = Field(min_length=5, description="Include edge cases. The example is checked too.")
    related: list[str] = Field(min_length=2, max_length=4, description="Other problems using the same pattern, described in your own words, max 45 chars each.")
    followups: list[FollowUp] = Field(min_length=2, max_length=3)
    level_answers: list[str] = Field(min_length=3, max_length=3, description="Answer key for the three levels, for the creator only.")
    bit_says: dict[str, str] = Field(
        description="Mascot speech lines, max 7 words each, playful, for keys: cover, problem, hint1, hint2, "
                    "levels, w_cover, trap, real_life, concept, step, code, complexity, connections, solved")


class Winners(BaseModel):
    first_solve: Optional[str] = None
    clearest: Optional[str] = None
    boss: Optional[str] = None


class DSAPackage(BaseModel):
    problem: DSAProblem
    status: Literal["draft", "needs_human_fix", "awaiting_approval", "approved"] = "draft"
    verification: dict = {}
    reviews: list = []
    winners: Winners = Winners()
    approval_digest: Optional[str] = None
    approved_by: Optional[str] = None

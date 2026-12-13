from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Dict, List, Optional

from backend.services.leetcode_daily import build_daily_plan
from backend.services.socratic import get_questions, score_fit

router = APIRouter()


class DailyPlanRequest(BaseModel):
    solved_titles: List[str] = Field(default_factory=list)
    per_difficulty: int = 5


@router.get("/questions")
async def socratic_questions():
    """The Socratic interview-with-yourself questionnaire (generic prompts)."""
    return {"ok": True, "questions": get_questions()}


class FitScoreRequest(BaseModel):
    answers: Dict[str, str] = Field(default_factory=dict)
    current_analysis: Dict = Field(default_factory=dict)


@router.post("/fit-score")
async def socratic_fit_score(request: FitScoreRequest):
    """Score the CURRENT page's live analysis against the user's own answers."""
    return score_fit(request.answers, request.current_analysis)


@router.post("/daily-plan")
async def daily_plan(request: DailyPlanRequest):
    """Live Easy/Medium/Hard picks + remainder pool from leetcode.com problemset."""
    return await build_daily_plan(request.solved_titles, request.per_difficulty)

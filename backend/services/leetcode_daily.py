"""Daily LeetCode practice plan — fetched LIVE from leetcode.com GraphQL.

Nothing here is hardcoded: every problem title, difficulty and acceptance rate
comes from the live problemset API at request time. The only local data is the
user's solved-title list (from their synced profile / session history), which
is used to EXCLUDE problems they already finished.
"""
import re
from datetime import datetime, timezone
from typing import Any

import httpx

LC_GRAPHQL = "https://leetcode.com/graphql"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Drive2Hire/0.4",
    "Accept": "application/json",
    "Content-Type": "application/json",
}

QUESTION_QUERY = """
query questionCandidates(
  $categoryTitle: String!, $skip: Int!, $first: Int!, $orderBy: SelectionBoxSort!, $filters: SelectionBoxFilters!
) {
  question__questionList(
    categoryTitle: $categoryTitle
    skip: $skip
    first: $first
    orderBy: $orderBy
    filters: $filters
  ) {
    questions {
      title
      titleSlug
      difficulty
      acRate
      topicTags { name }
    }
  }
}
"""


def _normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (title or "").lower())


async def fetch_problems(difficulty: str, count: int = 30) -> list[dict[str, Any]]:
    """Fetch real problems for one difficulty from LeetCode, sorted by acceptance."""
    difficulty = (difficulty or "").capitalize()
    if difficulty not in {"Easy", "Medium", "Hard"}:
        return []
    try:
        async with httpx.AsyncClient(timeout=20.0, headers=HEADERS) as client:
            res = await client.post(
                LC_GRAPHQL,
                json={
                    "query": QUESTION_QUERY,
                    "variables": {
                        "categoryTitle": "all-code-essentials",
                        "skip": 0,
                        "first": max(5, min(int(count), 100)),
                        "orderBy": "AC_RATE",
                        "filters": {"difficulty": difficulty},
                    },
                },
            )
        if res.status_code != 200:
            return []
        payload = (((res.json() or {}).get("data") or {}).get("question__questionList") or {})
        questions = payload.get("questions") or []
        out = []
        for q in questions:
            if not q.get("titleSlug"):
                continue
            out.append({
                "title": q.get("title", ""),
                "title_slug": q["titleSlug"],
                "difficulty": q.get("difficulty", difficulty),
                "acceptance_rate": round(float(q.get("acRate") or 0), 1),
                "topics": [t.get("name", "") for t in (q.get("topicTags") or []) if t.get("name")],
                "url": f"https://leetcode.com/problems/{q['titleSlug']}/",
            })
        return out
    except Exception:
        return []


async def build_daily_plan(solved_titles: list[str] | None = None, per_difficulty: int = 5) -> dict:
    """Pick unsolved Easy + Medium + Hard problems plus a remainder pool, live."""
    solved_norm = {_normalize_title(t) for t in (solved_titles or []) if t}
    easy_all = await fetch_problems("Easy", 40)
    medium_all = await fetch_problems("Medium", 40)
    hard_all = await fetch_problems("Hard", 40)

    def pick(pool: list[dict], n: int) -> list[dict]:
        return [p for p in pool if _normalize_title(p["title"]) not in solved_norm][:n]

    easy_pick = pick(easy_all, per_difficulty)
    medium_pick = pick(medium_all, per_difficulty)
    hard_pick = pick(hard_all, per_difficulty)
    picked_slugs = {p["title_slug"] for p in easy_pick + medium_pick + hard_pick}
    remainder = [p for p in easy_all + medium_all + hard_all if p["title_slug"] not in picked_slugs][:20]

    any_live = bool(easy_all or medium_all or hard_all)
    return {
        "ok": any_live,
        "source": "leetcode.com GraphQL problemset API (live)",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "easy_available": len(easy_all),
            "medium_available": len(medium_all),
            "hard_available": len(hard_all),
            "already_solved_excluded": len(solved_norm),
        },
        "daily": {
            "easy": easy_pick,
            "medium": medium_pick,
            "hard": hard_pick,
        },
        "remainder_to_code": remainder,
        "warning": None if any_live else "Could not reach leetcode.com just now — no problems are shown rather than invented ones.",
    }

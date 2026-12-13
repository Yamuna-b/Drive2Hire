"""Fetch public coding-platform stats. No API keys. Returns errors instead of invented numbers."""
import re
from typing import Any

import httpx

HEADERS = {
    "User-Agent": "Drive2Hire/0.3 (placement prep; local student tool)",
    "Accept": "application/json,text/html",
}


def clean_handle(val: str) -> str:
    if not val:
        return ""
    val = val.strip()
    # Strip query params and hash
    val = val.split('?')[0].split('#')[0].rstrip('/')
    # If full URL or domain present, extract the username part
    if any(domain in val.lower() for domain in ("leetcode", "geeksforgeeks", "codeforces", "hackerrank", "http://", "https://")):
        parts = [
            p for p in val.split('/')
            if p and not p.startswith('http') and not p.endswith(':') and p.lower() not in (
                'leetcode.com', 'www.leetcode.com',
                'geeksforgeeks.org', 'www.geeksforgeeks.org', 'auth.geeksforgeeks.org',
                'codeforces.com', 'www.codeforces.com',
                'hackerrank.com', 'www.hackerrank.com',
                'u', 'user', 'profile'
            )
        ]
        if parts:
            val = parts[-1]
    if val.startswith('@'):
        val = val[1:]
    return val.strip() if re.fullmatch(r"[A-Za-z0-9_.-]{1,50}", val.strip()) else ""


async def fetch_leetcode(username: str) -> dict[str, Any]:
    clean_name = clean_handle(username)
    if not clean_name:
        return {"ok": False, "platform": "leetcode", "error": "Invalid username."}
    query = """
    query getUserProfile($username: String!) {
      matchedUser(username: $username) {
        username
        submitStats: submitStatsGlobal {
          acSubmissionNum { difficulty count }
        }
        profile { ranking reputation }
      }
    }
    """
    try:
        async with httpx.AsyncClient(timeout=20.0, headers=HEADERS) as client:
            res = await client.post(
                "https://leetcode.com/graphql",
                json={"query": query, "variables": {"username": clean_name}},
            )
            extra = {}
            metadata = {}
            try:
                activity_query = """query($username:String!){matchedUser(username:$username){tagProblemCounts{advanced{tagName problemsSolved}intermediate{tagName problemsSolved}fundamental{tagName problemsSolved}}}recentAcSubmissionList(username:$username,limit:30){id title titleSlug timestamp}}"""
                activity_response = await client.post("https://leetcode.com/graphql", json={"query": activity_query, "variables": {"username": clean_name}})
                if activity_response.status_code == 200 and not activity_response.json().get("errors"):
                    extra = activity_response.json().get("data") or {}
                    import asyncio
                    async def question_meta(item):
                        slug=item.get('titleSlug')
                        if not slug:return
                        try:
                            response=await client.post('https://leetcode.com/graphql',json={'query':'query($slug:String!){question(titleSlug:$slug){difficulty topicTags{name}}}','variables':{'slug':slug}})
                            if response.status_code==200:
                                q=(response.json().get('data') or {}).get('question') or {}
                                metadata[slug]={'difficulty':q.get('difficulty'),'tags':[t['name'] for t in q.get('topicTags',[])]}
                        except Exception:pass
                    # Bound metadata calls and parallelism; missing fields stay explicitly unknown.
                    sem=asyncio.Semaphore(4)
                    async def bounded(item):
                        async with sem:await question_meta(item)
                    await asyncio.gather(*(bounded(item) for item in (extra.get('recentAcSubmissionList') or [])[:15]))
            except Exception:
                pass
        if res.status_code == 200:
            data = res.json()
            user = (data.get("data") or {}).get("matchedUser")
            if user:
                counts = {row["difficulty"].lower(): row["count"] for row in user.get("submitStats", {}).get("acSubmissionNum", [])}
                return {
                    "ok": True,
                    "platform": "leetcode",
                    "handle": clean_name,
                    "total_solved": counts.get("all", counts.get("easy", 0) + counts.get("medium", 0) + counts.get("hard", 0)),
                    "easy": counts.get("easy", 0),
                    "medium": counts.get("medium", 0),
                    "hard": counts.get("hard", 0),
                    "ranking": (user.get("profile") or {}).get("ranking"),
                    "topics": {item["tagName"]: item["problemsSolved"] for group in ((extra.get("matchedUser") or {}).get("tagProblemCounts") or {}).values() for item in group if item.get("problemsSolved", 0) > 0},
                    "recent_activity": [{**item,**metadata.get(item.get("titleSlug"),{})} for item in extra.get("recentAcSubmissionList") or []],
                    "activity_available": bool(extra),
                    "count_scope": "Public accepted-problem counts; recent activity limited to 30 accepted submissions; metadata enriched for up to 15",
                    "source": "leetcode.com/graphql (public)",
                }
    except Exception:
        pass
    
    return {"ok": False, "platform": "leetcode", "handle": clean_name, "error": "Profile could not be verified from LeetCode."}


async def fetch_codeforces(handle: str) -> dict[str, Any]:
    clean_name = clean_handle(handle)
    if not clean_name:
        return {"ok": False, "platform": "codeforces", "error": "Invalid handle."}
    try:
        async with httpx.AsyncClient(timeout=20.0, headers=HEADERS) as client:
            info = await client.get(f"https://codeforces.com/api/user.info?handles={clean_name}")
            status = await client.get(
                f"https://codeforces.com/api/user.status?handle={clean_name}&from=1&count=10000"
            )
        if info.status_code == 200:
            body = info.json()
            if body.get("status") == "OK" and body.get("result"):
                user = body["result"][0]
                solved = set()
                topics = {}
                recent_activity = []
                submissions_available = False
                if status.status_code == 200:
                    st = status.json()
                    if st.get("status") == "OK":
                        submissions_available = True
                        for sub in st.get("result") or []:
                            if sub.get("verdict") == "OK":
                                prob = sub.get("problem") or {}
                                problem_id = f"{prob.get('contestId')}-{prob.get('index')}"
                                if problem_id not in solved:
                                    for tag in prob.get('tags') or []: topics[tag] = topics.get(tag, 0) + 1
                                    if len(recent_activity) < 100:
                                        recent_activity.append({
                                            "problem_id": problem_id,
                                            "submission_id": sub.get('id'),
                                            "problem": prob.get('name'),
                                            "tags": prob.get('tags') or [],
                                            "rating": prob.get('rating'),
                                            "url": f"https://codeforces.com/problemset/problem/{prob.get('contestId')}/{prob.get('index')}",
                                            "accepted_at_unix": sub.get('creationTimeSeconds'),
                                        })
                                solved.add(problem_id)
                return {
                    "ok": True,
                    "platform": "codeforces",
                    "handle": clean_name,
                    "rating": user.get("rating"),
                    "max_rating": user.get("maxRating"),
                    "rank": user.get("rank"),
                    "total_solved": len(solved) if submissions_available else None,
                    "topics": topics,
                    "recent_activity": recent_activity,
                    "activity_available": submissions_available,
                    "count_scope": "Distinct accepted problems in latest 10,000 submissions; not guaranteed lifetime total",
                    "activity_error": None if submissions_available else "Submission history unavailable",
                    "source": "codeforces.com/api (public)",
                }
    except Exception:
        pass

    return {"ok": False, "platform": "codeforces", "handle": clean_name, "error": "Profile could not be verified from Codeforces."}


async def fetch_gfg(username: str) -> dict[str, Any]:
    clean_name = clean_handle(username)
    if not clean_name:
        return {"ok": False, "platform": "gfg", "error": "Invalid username."}
    urls = [
        f"https://www.geeksforgeeks.org/user/{clean_name}/",
        f"https://auth.geeksforgeeks.org/user/{clean_name}/",
    ]
    html = ""
    try:
        async with httpx.AsyncClient(timeout=20.0, headers=HEADERS, follow_redirects=True) as client:
            for url in urls:
                res = await client.get(url)
                if res.status_code == 200 and len(res.text) > 200:
                    html = res.text
                    break
    except Exception:
        pass

    if html:
        def first_int(patterns):
            for pattern in patterns:
                match = re.search(pattern, html, re.I)
                if match:
                    digits = re.sub(r"[^\d]", "", match.group(1))
                    if digits:
                        return int(digits)
            return None

        coding_score = first_int([r"coding[\s_-]*score[^0-9]{0,40}(\d[\d,]*)", r'"score"\s*:\s*(\d+)'])
        problems = first_int(
            [
                r"problem[s]?\s*solved[^0-9]{0,40}(\d[\d,]*)",
                r'"total_problems_solved"\s*:\s*(\d+)',
            ]
        )
        if coding_score is not None or problems is not None:
            return {
                "ok": True,
                "platform": "gfg",
                "handle": clean_name,
                "coding_score": coding_score,
                "total_solved": problems,
                "source": "public GFG profile page",
            }

    return {"ok": False, "platform": "gfg", "handle": clean_name, "error": "Profile could not be verified from GeeksforGeeks."}


async def fetch_hackerrank(username: str) -> dict[str, Any]:
    clean_name = clean_handle(username)
    if not clean_name:
        return {"ok": False, "platform": "hackerrank", "error": "Invalid username."}
    url = f"https://www.hackerrank.com/rest/hackers/{clean_name}/profile"
    try:
        async with httpx.AsyncClient(timeout=20.0, headers=HEADERS) as client:
            res = await client.get(url)
        if res.status_code == 200:
            model = (res.json() or {}).get("model") or {}
            if model:
                return {
                    "ok": True,
                    "platform": "hackerrank",
                    "handle": clean_name,
                    "name": model.get("name") or clean_name,
                    "country": model.get("country"),
                    "followers": model.get("followers_count"),
                    "source": "hackerrank.com public REST profile",
                }
    except Exception:
        pass

    return {"ok": False, "platform": "hackerrank", "handle": clean_name, "error": "Profile could not be verified from HackerRank."}


async def sync_handles(handles: dict) -> dict:
    import asyncio
    from datetime import datetime, timezone
    fetchers = {"leetcode": fetch_leetcode, "gfg": fetch_gfg, "codeforces": fetch_codeforces, "hackerrank": fetch_hackerrank}
    names = [name for name in fetchers if handles.get(name)]
    if not names:
        return {"ok": False, "error": "Save at least one public username in Settings."}
    values = await asyncio.gather(*(asyncio.wait_for(fetchers[name](handles[name]), timeout=12) for name in names), return_exceptions=True)
    stamp = datetime.now(timezone.utc).isoformat()
    results = {name: ({"ok": False, "error": "Platform unavailable", "retrieved_at": stamp} if isinstance(value, Exception) else {**value, "retrieved_at": stamp}) for name, value in zip(names, values)}
    return {"ok": any(value.get("ok") for value in results.values()), "stats": results}

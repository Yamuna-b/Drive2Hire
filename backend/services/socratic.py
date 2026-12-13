"""Socratic job-fit questionnaire.

The extension asks these questions one at a time; answers are scored against
the CURRENT page's extracted skills (passed in with each answer) — never
against a canned job database. The backend stores no job data here: every
question is generic and static, but every RECOMMENDATION is computed from the
caller-supplied live analysis + the user's own answers.
"""
from typing import Any

# Each question: id, prompt, why we ask, and how the answer maps to a weight.
SOCRATIC_QUESTIONS = [
    {
        "id": "work_mode",
        "prompt": "How do you want to work day to day — remote, hybrid, or fully on-site? Why does that suit you right now?",
        "dimension": "location_flexibility",
        "options": ["Remote", "Hybrid", "On-site", "No preference"],
    },
    {
        "id": "role_focus",
        "prompt": "When you lose track of time working on something technical, what are you usually doing: building interfaces, building services/APIs, working with data, or keeping systems running?",
        "dimension": "role_interest",
        "options": ["Frontend", "Backend", "Data/AI", "DevOps/Infra", "Full stack", "Not sure"],
    },
    {
        "id": "tech_enjoyment",
        "prompt": "Name two technologies you have genuinely enjoyed using, and one you would rather never touch again. What made the difference?",
        "dimension": "tech_affinity",
        "options": None,
    },
    {
        "id": "learning_horizon",
        "prompt": "If this job required a tool you don't know, how many weeks of focused learning could you realistically commit before starting?",
        "dimension": "learning_capacity",
        "options": ["0-1 weeks", "2-4 weeks", "1-3 months", "More than 3 months"],
    },
    {
        "id": "team_size",
        "prompt": "Do you do your best work in a small team where you wear many hats, or a larger team with clear ownership boundaries? Give a concrete example.",
        "dimension": "environment_fit",
        "options": ["Small / broad", "Large / specialized", "Either"],
    },
    {
        "id": "problem_domain",
        "prompt": "What kind of product problem makes you feel the work matters — money/fintech, health, education, developer tools, consumer apps, infrastructure, or something else?",
        "dimension": "domain_interest",
        "options": ["Fintech", "Healthcare", "EdTech", "DevTools", "Consumer", "Infrastructure", "Other"],
    },
    {
        "id": "pace_pressure",
        "prompt": "Describe a deadline that went badly. What actually happened, and what pace of work did you learn you can sustain without burning out?",
        "dimension": "resilience",
        "options": ["Fast-paced startup", "Steady enterprise", "Variable", "Prefer predictable"],
    },
    {
        "id": "growth_vs_stability",
        "prompt": "In your first year, would you rather ship visible features quickly, or go deep on fundamentals even if progress looks slower from outside?",
        "dimension": "career_stage",
        "options": ["Ship fast", "Go deep", "Balance"],
    },
    {
        "id": "compensation_floor",
        "prompt": "Without naming an exact number yet: what monthly income would make you stop worrying about money, and what would make you reject an offer even if the work was interesting?",
        "dimension": "compensation",
        "options": None,
    },
    {
        "id": "dealbreakers",
        "prompt": "What would make you walk away from a job that otherwise matches your skills — night shifts, travel, legacy code, on-call, contract role, anything else?",
        "dimension": "dealbreakers",
        "options": None,
    },
]


def get_questions() -> list[dict]:
    return SOCRATIC_QUESTIONS


def _overlap(answer_terms: set[str], skill_names: list[str]) -> list[str]:
    hits = []
    for s in skill_names:
        low = s.lower()
        for term in answer_terms:
            if term and (term in low or low in term):
                hits.append(s)
                break
    return hits


def score_fit(answers: dict[str, Any], current_analysis: dict[str, Any]) -> dict:
    """Score the CURRENT page's job against the user's own answers.

    current_analysis: the live /job/analyse response for the open page
    (title, company, location, work_mode, mandatory_skills, nice_to_have_skills).
    Returns null-safe results; nothing is invented when fields are missing.
    """
    if not answers or not current_analysis:
        return {"available": False, "reason": "Need both questionnaire answers and a live analysis of the current page."}

    skills = [s.get("name") if isinstance(s, dict) else str(s)
              for s in ((current_analysis.get("mandatory_skills") or []) + (current_analysis.get("nice_to_have_skills") or []))]
    skills = [s for s in skills if s]
    title = (current_analysis.get("title") or "").lower()
    work_mode = (current_analysis.get("work_mode") or "").lower()

    signals = []
    fit_score = 0
    max_score = 0

    # 1. Work mode match
    wm_answer = (answers.get("work_mode") or "").lower()
    if wm_answer and wm_answer != "no preference" and work_mode:
        max_score += 20
        if wm_answer in work_mode or work_mode in wm_answer:
            fit_score += 20
            signals.append({"dimension": "work_mode", "verdict": "match", "detail": f"You prefer {wm_answer}; the page states {work_mode}."})
        else:
            signals.append({"dimension": "work_mode", "verdict": "mismatch", "detail": f"You prefer {wm_answer}; the page states {work_mode}."})

    # 2. Role interest vs detected skills/title
    role_map = {
        "frontend": ["react", "angular", "vue", "javascript", "typescript", "html", "css", "next.js"],
        "backend": ["java", "python", "node.js", "go", "spring", "django", "fastapi", "sql", "mysql", "postgresql", "mongodb"],
        "data/ai": ["python", "sql", "machine learning", "pandas", "spark", "tensorflow", "pytorch", "airflow", "etl"],
        "devops/infra": ["aws", "azure", "gcp", "docker", "kubernetes", "terraform", "jenkins", "linux", "ci/cd"],
        "full stack": ["react", "node.js", "sql", "javascript"],
    }
    rf = (answers.get("role_focus") or "").lower()
    wanted = role_map.get(rf, [])
    if wanted and skills:
        max_score += 30
        overlap = [s for s in skills if any(w in s.lower() for w in wanted)]
        frac = min(1.0, len(overlap) / max(3, len(wanted)))
        fit_score += round(30 * frac)
        signals.append({
            "dimension": "role_focus",
            "verdict": "match" if frac >= 0.5 else ("partial" if overlap else "mismatch"),
            "detail": f"You said {rf}. This page's extracted skills overlap on: {', '.join(overlap[:6]) if overlap else 'none of the technologies you named'}.",
        })

    # 3. Tech affinity (free text) vs page skills
    aff_terms = {t.strip().lower() for t in (answers.get("tech_enjoyment") or "").replace(",", " ").split() if len(t.strip()) > 2}
    if aff_terms and skills:
        max_score += 20
        hits = _overlap(aff_terms, skills)
        if hits:
            fit_score += min(20, 7 * len(hits))
            signals.append({"dimension": "tech_enjoyment", "verdict": "match", "detail": f"Technologies you enjoy that appear on this page: {', '.join(sorted(set(hits))[:6])}."})
        else:
            signals.append({"dimension": "tech_enjoyment", "verdict": "neutral", "detail": "None of the technologies you enjoy appear in this page's extracted skills."})

    # 4. Learning capacity vs missing skills count
    lc = answers.get("learning_horizon") or ""
    readiness_findings = (current_analysis.get("readiness") or {}).get("findings") or []
    missing = [f["skill"] for f in readiness_findings if f.get("status") == "missing"]
    if lc and skills:
        max_score += 15
        cap = {"0-1 weeks": 1, "2-4 weeks": 3, "1-3 months": 6, "more than 3 months": 99}.get(lc.lower(), 0)
        if len(missing) <= cap:
            fit_score += 15
            signals.append({"dimension": "learning_horizon", "verdict": "match", "detail": f"You can invest {lc}; this page has {len(missing)} skill(s) missing from your profile."})
        else:
            signals.append({"dimension": "learning_horizon", "verdict": "stretch", "detail": f"This page needs {len(missing)} new skills ({', '.join(missing[:4])}) which exceeds your stated {lc} runway."})

    # 5. Domain interest vs industry/company info (only if present)
    dom = (answers.get("problem_domain") or "").lower()
    industry = (current_analysis.get("industry") or "").lower()
    if dom and industry and dom != "other":
        max_score += 15
        if dom in industry or industry in dom:
            fit_score += 15
            signals.append({"dimension": "domain", "verdict": "match", "detail": f"You care about {dom}; page/insight data indicates {industry}."})
        else:
            signals.append({"dimension": "domain", "verdict": "mismatch", "detail": f"You care about {dom}; this page indicates {industry}."})

    percent = round((fit_score / max_score) * 100) if max_score else None
    verdict = None
    if percent is not None:
        verdict = "strong fit" if percent >= 70 else ("possible fit" if percent >= 45 else "poor fit for your stated preferences")

    return {
        "available": True,
        "score_percent": percent,
        "verdict": verdict,
        "signals": signals,
        "based_on": {
            "page_url": current_analysis.get("page_url") or "",
            "title": current_analysis.get("title") or "",
            "company": current_analysis.get("company") or "",
            "skills_evaluated": len(skills),
        },
        "note": "This score compares YOUR questionnaire answers with skills extracted from the CURRENT page only. It updates whenever you analyze a different page.",
    }

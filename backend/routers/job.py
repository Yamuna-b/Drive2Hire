from backend.services.experience_alignment import compare as compare_experience
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from backend.security import bearer, token_hash
from backend.services.interview_language import Language
from pydantic import BaseModel, Field

from backend.services.jd_parser import parse_jd, normalize_skill, clean_jd_boilerplate
from backend.services.skill_matcher import match_skills

router = APIRouter()
ANALYZER_VERSION = "2026-10-16-live-v11"


class UserSkillInput(BaseModel):
    name: str
    level: str = "moderate"
    duration_bucket: str | None = None


class PreviousSkillInput(BaseModel):
    name: str
    category: str = "required"  # "required" | "preferred"
    evidence_text: str = ""


class SkillExperience(BaseModel):
    years: float = Field(default=0,ge=0,le=60)
    confidence: str = Field(default='Not stated',pattern='^(Not stated|Not used|Learning|Comfortable|Strong)$')
    repository: str = Field(default='',max_length=2000)
    repositories: list[str] = Field(default_factory=list,max_length=100)

class JobAnalyseRequest(BaseModel):
    title: str = ""
    company: str = ""
    jd: str = ""
    location: str = ""
    work_mode: str = ""
    salary: str = ""
    experience: str = ""
    employment_type: str = ""
    about_company: str = ""
    company_followers: str = ""
    page_url: str = ""
    is_job_like: bool | None = None
    user_skills: list[UserSkillInput] = Field(default_factory=list)
    resume_text: str = ""
    coding_stats: dict = Field(default_factory=dict)
    github_evidence: str = ""
    project_evidence: str = ""
    proficiency_answers: dict = Field(default_factory=dict)
    # Skills from the PREVIOUS extraction of THIS job page, so the correction
    # engine can preserve/add/remove and report exactly what changed.
    previous_skills: list[PreviousSkillInput] = Field(default_factory=list)
    # Skill chips / JSON-LD names read from the live job page DOM.
    page_skills: list[str] = Field(default_factory=list)
    requirement_overrides: list[dict] | None = None
    use_llm: bool = False
    require_llm: bool = False
    interview_answers: dict[str, str] = Field(default_factory=dict)
    skill_experience: dict[str, SkillExperience] = Field(default_factory=dict)
    interview_language: Language = 'English'
    resume_formatting: dict = Field(default_factory=dict)


def _skill_name(item):
    return item.get("name", "") if isinstance(item, dict) else str(item)


CATEGORY_KEYWORDS = {
    "programming language": ["python", "java ", "javascript", "typescript", "golang", "c++", "c#", "php", "ruby", "rust", "kotlin", "swift", ".net", "scala", "perl", "matlab", "dart"],
    "framework": ["react", "angular", "vue", "django", "flask", "spring", "express", "next.js", "nuxt", "laravel", "rails", "fastapi", ".net core", "node.js", "nestjs", "svelte"],
    "library": ["redux", "pandas", "numpy", "jquery", "bootstrap", "tailwind", "axios", "d3", "scikit", "tensorflow", "pytorch", "jest", "pytest", "junit", "selenium", "cypress"],
    "database": ["mysql", "postgres", "mongodb", "redis", "oracle", "sqlite", "cassandra", "dynamodb", "elasticsearch", "snowflake", "mssql", "sql server", "clickhouse", "maria"],
    "cloud platform": ["aws", "azure", "gcp", "google cloud", "heroku", "digitalocean", "alicloud", "oci", "cloud platform"],
    "tool": ["git", "docker", "kubernetes", "jenkins", "terraform", "ansible", "jira", "postman", "figma", "vscode", "gradle", "maven", "webpack", "npm", "linux", "bash", "grafana", "prometheus", "kafka", "rabbitmq"],
    "methodology": ["agile", "scrum", "kanban", "tdd", "devops", "ci/cd", "microservices", "test-driven", "waterfall", "sdlc", "pair programming"],
    "certification": ["certification", "certified", "certificate", "aws certified", "cka", "pmp", "itil", "six sigma"],
    "domain skill": ["rest api", "api", "graphql", "system design", "machine learning", "data science", "security", "authentication", "oauth", "webhook", "payment", "e-commerce", "crm", "erp", "seo"],
    "soft skill": ["communication", "leadership", "teamwork", "collaboration", "problem solving", "analytical", "ownership", "stakeholder", "mentoring", "time management", "attention to detail", "presentation"],
}


def _classify_category(name: str, evidence_text: str = "") -> str:
    """Best-effort taxonomy for a skill, using its name plus the exact page
    phrase that justified it (so 'AWS certification' → certification)."""
    text = name.lower()
    if any(w in text for w in ("certification", "certified", "certificate")):
        return "certification"
    for category in ("programming language", "framework", "library", "database", "cloud platform", "tool", "methodology", "domain skill", "soft skill"):
        if any(term in text for term in CATEGORY_KEYWORDS[category]):
            return category
    return "domain skill"


def _merge_previous_extraction(previous: list[PreviousSkillInput], current_mandatory: list, current_nice: list) -> dict:
    """Reconcile the previous extraction with the fresh one for THIS page.

    The fresh parser is the sole source of the returned skill objects. Previous
    results are consulted only to describe removals; they can never contribute
    a name, evidence phrase, priority, or cached value to this response."""
    def key_of(name: str) -> str:
        return " ".join(normalize_skill(name or "").lower().replace(".", " ").split())

    current_map = {}
    for item in current_mandatory:
        current_map[key_of(item["name"])] = (item, "required")
    for item in current_nice:
        current_map.setdefault(key_of(item["name"]), (item, "preferred"))

    skills, added, removed = [], [], []
    seen_prev = set()
    for prev in previous or []:
        k = key_of(prev.name)
        if not k or k in seen_prev:
            continue
        seen_prev.add(k)
        if k in current_map:
            item, category = current_map[k]
        else:
            removed.append({"name": prev.name, "reason": "No longer present anywhere in the current page text."})

    for k, (item, category) in current_map.items():
        is_seen = k in seen_prev
        if not is_seen:
            added.append({"name": item["name"], "category": category})
        # Copy only the freshly parsed page-backed item. ``category`` remains
        # for the existing UI, while ``priority`` retains unspecified when the
        # page did not explicitly label the skill required/preferred.
        skills.append({**item, "category": category, "change": "kept" if is_seen else "added"})

    return {"skills": skills, "added": added, "removed": removed,
            "preserved_count": sum(1 for s in skills if s["change"] == "kept")}


def _coding_evidence(skill_name: str, coding_stats: dict) -> list[str]:
    evidence = []
    needle = skill_name.lower()
    for platform, stats in (coding_stats or {}).items():
        if not isinstance(stats, dict) or not stats.get("ok"):
            continue
        topics = stats.get("topics") or stats.get("topic_stats") or {}
        if isinstance(topics, dict) and any(needle == str(topic).lower() and isinstance(count, (int, float)) and count > 0 for topic, count in topics.items()):
            evidence.append(f"{platform} topic activity")
    return evidence


def _proficiency_level(skill_name: str, proficiency_answers: dict) -> str | None:
    """Look up the candidate's self-reported proficiency answer for a skill."""
    needle = skill_name.lower()
    for question, answer in (proficiency_answers or {}).items():
        q = str(question).lower()
        if needle in q or (len(needle) >= 3 and any(part in q for part in needle.split() if len(part) >= 4)):
            text = str(answer).lower()
            if any(w in text for w in ("no ", "none", "never", "not familiar", "unfamiliar")):
                return "none"
            if any(w in text for w in ("expert", "advanced", "strong", "confident", "proficient")):
                return "strong"
            if any(w in text for w in ("basic", "beginner", "learning", "limited", "little")):
                return "weak"
            return "moderate"
    return None


def _build_readiness(required, preferred, user_skills, resume_text, coding_stats, experience_text="",
                     github_evidence="", project_evidence="", proficiency_answers=None, interview_answers=None,
                     jd_text="", job_title="", assessment=None):
    profile = {normalize_skill(_skill_name(skill)).lower(): skill for skill in user_skills if _skill_name(skill)}
    resume_lower = (resume_text or "").lower()
    github_lower = (github_evidence or "").lower()
    projects_lower = (project_evidence or "").lower()
    findings = []

    all_jd_items = []
    seen_requirements=set()
    for item,category in [(skill,"required") for skill in required]+[(skill,"preferred") for skill in preferred]:
        canonical=normalize_skill(_skill_name(item)).strip().casefold()
        if not canonical or canonical in seen_requirements:continue
        seen_requirements.add(canonical);all_jd_items.append((item,category))

    for item, category in all_jd_items:
        name = normalize_skill(_skill_name(item))
        key = name.lower()
        raw_evidence = item.get("evidence_text", "") if isinstance(item, dict) else ""
        clean_evidence = clean_jd_boilerplate(raw_evidence).strip()
        if any(w in clean_evidence.lower() for w in (
            "promoted by hirer", "show match details", "applicants", "company review time",
            "your profile and resume match", "set alert", "hiring insights", "employee growth",
            "chart with", "chartchart", "askeva", "similar jobs"
        )):
            clean_evidence = ""

        evidence = []
        if key in profile:
            evidence.append("manually added profile skill")
        if key and (re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", resume_lower)):
            evidence.append("resume")
        if key and (re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", projects_lower)):
            evidence.append("project evidence")
        if key and (re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", github_lower)):
            evidence.append("GitHub repositories")
        evidence.extend(_coding_evidence(name, coding_stats))
        reflected = any(re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", str(question).lower()) and len(str(answer).strip()) >= 10 and not re.search(r"\b(?:never|not used|no experience|not familiar)\b", str(answer).lower()) for question, answer in (interview_answers or {}).items())
        if reflected:
            evidence.append("self-reported interview example")
        prof_level = _proficiency_level(name, proficiency_answers or {})
        level = (profile.get(key, {}).get("level") or "moderate").lower()
        if prof_level == "none":
            evidence = []
        elif prof_level == "weak":
            level = "weak"
        elif prof_level == "strong":
            level = "strong"

        # Public evidence supports a skill claim; it does not verify proficiency.
        # Four-way candidate status: Supported / Partially Supported /
        # Unverified / Missing — derived ONLY from candidate-side evidence.
        if not evidence:
            status = "missing"
            candidate_status = "Unverified" if prof_level == "none" else "Missing"
            priority = "High" if category == "required" else "Medium"
            action = f"Learn {name} basics — required in current JD."
        elif level in {"weak", "beginner", "learning"} or not any(e == "GitHub repositories" or e.endswith("topic activity") for e in evidence) or len(evidence) == 1:
            status = "weak"
            candidate_status = "Unverified" if evidence == ["self-reported interview example"] else "Partially Supported"
            priority = "Medium"
            action = f"Add concrete project or coding proof for {name}."
        else:
            status = "matched"
            candidate_status = "Supported"
            priority = "Low"
            action = f"Highlight your {name} experience for this role."

        explanation_parts = []
        if evidence:
            explanation_parts.append("Evidence found on candidate side: " + ", ".join(sorted(set(evidence))) + ".")
        else:
            explanation_parts.append("No profile, resume, project, or GitHub evidence found for this skill.")
        findings.append({
            "skill": name,
            "category": category,
            "skill_type": _classify_category(name, clean_evidence),
            "evidence_phrase": clean_evidence or "",
            "status": status,
            "candidate_status": candidate_status,
            "evidence": sorted(set(evidence)),
            "priority": priority,
            "explanation": " ".join(explanation_parts),
            "action": action,
        })

    from backend.services.gap_priority import prioritize
    priority_method=prioritize(findings,jd_text,job_title,assessment)
    # Coverage describes available supporting evidence, not assessment accuracy.
    matched_count = sum(item["candidate_status"]=="Supported" for item in findings)
    weak_count = sum(item["candidate_status"]=="Partially Supported" for item in findings)
    total_count = len(findings)
    raw_score = 100*(matched_count+0.5*weak_count)/total_count if total_count else 0
    readiness_score=max(0,min(100,round(raw_score)))

    # Generate priority actions derived ONLY from the actual findings on THIS
    # job page. No static per-skill templates: every action is built from the
    # extracted skill name, its JD category, and the evidence detected just now.
    missing_findings = [f for f in findings if f["status"] == "missing"]
    weak_findings = [f for f in findings if f["status"] == "weak"]
    priority_actions = []

    for finding in missing_findings[:5]:
        name = finding["skill"]
        if finding["category"] == "required":
            priority_actions.append({
                "priority": "High",
                "text": (
                    f"'{name}' ({finding.get('skill_type', 'skill')}) is required for this role but not supported in your profile or resume (status: Missing). "
                    f"Build a hands-on project or add practical experience with {name} to your resume."
                ),
                "time": "3-5 days",
                "skill": name,
                "kind": "missing",
            })
        else:
            priority_actions.append({
                "priority": "Medium",
                "text": (
                    f"'{name}' ({finding.get('skill_type', 'skill')}) is a preferred skill for this role (status: Missing). "
                    f"Review its core concepts to prepare for technical interview questions."
                ),
                "time": "2-3 days",
                "skill": name,
                "kind": "missing",
            })

    for finding in weak_findings[:3]:
        name = finding["skill"]
        evidence = ", ".join(finding.get("evidence") or []) or "a profile claim only"
        priority_actions.append({
            "priority": "Medium",
            "text": (
                f"Evidence for '{name}' is limited to {evidence} (status: Partially Supported). "
                f"Add a project or public repository demonstrating {name} in practice."
            ),
            "time": "2-4 days",
            "skill": name,
            "kind": "weak",
        })

    if not priority_actions:
        priority_actions.append({
            "priority": "Low",
            "text": "Your profile covers the extracted skills; review the responsibilities as well." if findings else "No requirements could be assessed. Check the selected job description before interpreting coverage.",
            "time": "1 day",
            "skill": None,
            "kind": "none",
        })

    for action in priority_actions:
        finding=next((f for f in findings if f['skill']==action.get('skill')),None)
        if finding:
            action.update(priority=finding['priority'],priority_score=finding['priority_score'])
    priority_actions.sort(key=lambda a:a.get('priority_score',0),reverse=True)
    return {
        "priority_method": priority_method,
        "assessment": assessment,
        "score": readiness_score,
        "score_defined": bool(total_count),
        "score_kind": "heuristic_evidence_coverage",
        "score_components": {"supported":matched_count,"partially_supported":weak_count,"requirements":total_count,"unverified_credit":0},
        "formula": f"100 × (Supported + 0.5 × Partially Supported) / unique requirements; {matched_count}, {weak_count}, {total_count}. Undefined when no requirements are extracted; numeric zero is retained only for compatibility.",
        "findings": findings,
        "matched": [item for item in findings if item["status"] == "matched"],
        "missing_required": [item for item in findings if item["status"] == "missing" and item["category"] == "required"],
        "missing_skills": [
            {"skill": item["skill"], "category": item["category"], "candidate_status": item["candidate_status"]}
            for item in findings if item["status"] == "missing"
        ],
        "weak_evidence": [item for item in findings if item["status"] == "weak"],
        "priority_actions": priority_actions,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }



import re

@router.post("/analyse")
def analyse_job(request: JobAnalyseRequest, credentials=Depends(bearer)):
    jd_text = request.jd or ""
    from backend.services.job_facts import metadata
    recovered=metadata(jd_text)
    for field,value in recovered.items():
        if not getattr(request,field) and value:setattr(request,field,value)
    page_url = request.page_url or ""
    
    company_name = (request.company or "").strip()
    if company_name.lower() in ("unknown company", "could not read company"):
        company_name = ""

    job_title = (request.title or "").strip()
    if not job_title:
        first_line = jd_text.splitlines()[0] if jd_text else ""
        if len(first_line) > 3 and len(first_line) < 60 and not re.search(r"http|www", first_line):
            job_title = first_line.strip()

    loc = (request.location or "").strip()
    if loc.lower() in ("unknown", "location not stated"):
        loc = ""

    work_mode = (request.work_mode or "").strip()
    if not work_mode:
        mode_match = re.search(r"\b(On-site|Hybrid|Remote|Work from home)\b", jd_text, re.I)
        if mode_match:
            work_mode = mode_match.group(1)

    parsed = parse_jd(jd_text, page_skills=request.page_skills)
    provider_metadata = {"provider": "local_catalog", "fallback": False}
    if request.require_llm and not request.use_llm:
        raise HTTPException(422,'Required AI extraction needs use_llm enabled')
    if request.use_llm:
        from backend.services.llm_extraction import extract_skills
        extracted, provider_metadata = extract_skills(jd_text)
        if extracted is None and request.require_llm:
            raise HTTPException(503,provider_metadata.get('reason','AI extraction unavailable. Your initial local result remains available.'))
        if extracted is not None:
            parsed["mandatory_skills"] = [s for s in extracted if s["priority"] == "required"]
            parsed["nice_to_have_skills"] = [s for s in extracted if s["priority"] == "preferred"]
    if request.requirement_overrides is not None:
        overrides = [{"name": normalize_skill(str(s.get("name", "")))[:100],
                      "priority": "preferred" if s.get("category") == "preferred" else "required",
                      "evidence_text": "User-reviewed requirement", "confidence": "user_reviewed"}
                     for s in request.requirement_overrides[:100] if str(s.get("name", "")).strip()]
        parsed["mandatory_skills"] = [s for s in overrides if s["priority"] == "required"]
        parsed["nice_to_have_skills"] = [s for s in overrides if s["priority"] == "preferred"]
        provider_metadata = {"provider": "user_reviewed", "fallback": False}
    user_skills = [s.model_dump() for s in request.user_skills]
    match = match_skills(
        parsed["mandatory_skills"],
        parsed["nice_to_have_skills"],
        user_skills,
    )

    # Page quality assessment — based only on what was actually read from this page.
    quality_notes = []
    if not job_title:
        quality_notes.append("Job title was not detected on the current page.")
    if not company_name:
        quality_notes.append("Company name was not detected on the current page.")
    if not loc:
        quality_notes.append("Location was not stated on the current page.")
    if not request.jd or len(request.jd) < 200:
        quality_notes.append("The job description looks short or truncated — expand 'Show more' on the page and re-analyze.")
    if not parsed["mandatory_skills"] and not parsed["nice_to_have_skills"]:
        quality_notes.append("No skills could be extracted from the visible page text.")
    if request.is_job_like is False:
        quality_notes.append("This page does not strongly resemble a single job posting (navigation or listing content may be mixed in).")
    if not jd_text.strip():
        page_quality = {"status": "empty", "notes": ["No visible job-description text was supplied from the current page."]}
    elif len(quality_notes) == 0:
        page_quality = {"status": "complete", "notes": ["All core fields were read from the current page."]}
    elif any("truncated" in n or "does not strongly resemble" in n or "No skills" in n for n in quality_notes):
        page_quality = {"status": "incomplete" if any("truncated" in n for n in quality_notes) else "noisy", "notes": quality_notes}
    else:
        page_quality = {"status": "noisy", "notes": quality_notes}

    mandatory_names = [s["name"] for s in parsed["mandatory_skills"]]
    nice_names = [s["name"] for s in parsed["nice_to_have_skills"]]
    total = len(set(mandatory_names + nice_names))
    covered = len(match.get("covered", []))
    match_pct = int((covered / total) * 100) if total else 0
    # ---- Current-job correction engine -------------------------------------
    # Reconcile the previous extraction of THIS page with the fresh parse:
    # preserve valid prior skills, add newly found ones, remove anything no
    # longer supported by the current page text, merge obvious duplicates.
    correction = _merge_previous_extraction(
        request.previous_skills, parsed["mandatory_skills"], parsed["nice_to_have_skills"]
    )
    corrected_required = [s for s in correction["skills"] if s["category"] == "required"]
    corrected_preferred = [s for s in correction["skills"] if s["category"] == "preferred"]

    assessment=None
    reference=request.interview_answers.get('Assessment reference')
    if reference and credentials:
        from backend.db.database import SessionLocal
        from backend.models.auth_session import AuthSession
        from backend.models.user_state import UserState
        if SessionLocal:
            with SessionLocal() as db:
                session=db.get(AuthSession,token_hash(credentials.credentials))
                expiry=session.expires_at if session else None
                if expiry and (expiry.replace(tzinfo=timezone.utc) if expiry.tzinfo is None else expiry)>datetime.now(timezone.utc):
                    row=db.get(UserState,session.user_id)
                    assessment=(row.data.get('technicalInterviews',{}).get(reference,{}) if row else {}).get('result')
    readiness = _build_readiness(
        corrected_required,
        corrected_preferred,
        user_skills,
        request.resume_text,
        request.coding_stats,
        experience_text=request.experience or "",
        github_evidence=request.github_evidence,
        project_evidence=request.project_evidence,
        proficiency_answers=request.proficiency_answers,
        interview_answers=request.interview_answers,
        jd_text=jd_text, job_title=job_title, assessment=assessment,
    )

    # All client summaries use the same multi-source findings as readiness.
    match = {"covered": [], "weak": [], "missing": []}
    buckets = {"matched": "covered", "weak": "weak", "missing": "missing"}
    for finding in readiness["findings"]:
        match[buckets[finding["status"]]].append({"name": finding["skill"], "category": finding["category"], "evidence": finding["evidence"], "candidate_status": finding["candidate_status"]})
    match_pct = readiness["score"]

    # Machine-readable strict extraction result for clients that only need the
    # current browser page. It intentionally contains no profile, title, or
    # historical skill data.
    current_page_result = {
        "source": "current_page_only",
        "skills": [
            {
                "name": item["name"],
                "original_phrase": item.get("original_phrase", item["name"]),
                "priority": item.get("priority", "unspecified"),
                "evidence_text": item.get("evidence_text", ""),
                "confidence": item.get("confidence", "high"),
            }
            for item in correction["skills"]
        ],
        "removed_skills": correction["removed"],
        "page_quality": page_quality["status"],
        "message": "No skills detected on this page" if not correction["skills"] else "",
    }

    about_company = (request.about_company or "").strip()
    if not about_company and jd_text:
        about_match = re.search(r"(?i)(?:about\s+(?:the\s+)?(?:company|us)|company\s+overview|who\s+we\s+are)\s*[:\-]?\s*\n+([^\n]+(?:\n+[^\n]+){1,6})", jd_text)
        if about_match:
            about_company = about_match.group(1).strip()

    company_followers = (request.company_followers or "").strip()
    if not company_followers and jd_text:
        f_match = re.search(r"(?i)\b([\d,.]+\s*(?:[kKmMbB]|thousand|million)?\+?\s+followers?)\b", jd_text)
        if f_match:
            company_followers = f_match.group(1).strip()

    for finding in readiness['findings']:
        from backend.services.skill_taxonomy import cached
        finding['taxonomy']=cached(finding['skill'])
        experience=next((v for k,v in request.skill_experience.items() if normalize_skill(k).casefold()==finding['skill'].casefold()),None)
        if experience:
            finding['declared_years']=experience.years
            finding['self_reported_confidence']=experience.confidence
            finding['linked_repository']=experience.repository
            finding['linked_repositories']=experience.repositories or ([experience.repository] if experience.repository else [])
    from backend.services.job_facts import details
    from backend.services.ats_checker import check_ats
    facts=details(job_title,jd_text)
    ats=check_ats(request.resume_text,jd_text,corrected_required,corrected_preferred)
    for key,label in [('images','Embedded images detected; confirm they do not contain essential resume text.'),('tables','Document tables detected; check reading order in your target ATS.'),('columns','Multiple document columns detected; check reading order.')]:
        value=request.resume_formatting.get(key)
        if isinstance(value,(int,float)) and value>(1 if key=='columns' else 0):ats['formatting_flags'].append({'severity':'warning','message':label,'source':'uploaded document structure'})
    ats['layout_scope']=request.resume_formatting.get('layout_scope','Original document layout was not verified by text checks.')
    coaching = None
    if request.interview_answers:
        from backend.routers.coach import CoachRequest, coach
        coaching = coach(CoachRequest(skills=[s["name"] for s in corrected_required[:5]], answers={k:v for k,v in request.interview_answers.items() if k!='Assessment reference'}, language=request.interview_language, use_llm=request.use_llm))
    return {
        **facts,
        "resume_feedback": ats,
        "skill_experience": {k:v.model_dump() for k,v in request.skill_experience.items()},
        "personalized_coaching": coaching,
        "interview_answer_count": len(request.interview_answers),
        "page_quality": page_quality,
        "title": job_title,
        "company": company_name,
        "location": loc,
        "work_mode": work_mode,
        "salary": request.salary or "",
        "experience_text": request.experience or "",
        "experience_alignment": compare_experience(jd_text+'\n'+(request.experience or ''),request.interview_answers),
        "employment_type": request.employment_type or "",
        "about_company": about_company,
        "company_followers": company_followers,
        "page_url": page_url,
        "jd_excerpt": jd_text[:400],
        "mandatory_skills": corrected_required,
        "nice_to_have_skills": corrected_preferred,
        "correction": {
            "preserved": correction["preserved_count"],
            "added": correction["added"],
            "removed": correction["removed"],
            "note": "Corrected against the current page text only; navigation, ads, recommended jobs, and unrelated company info were excluded.",
        },
        "skill_extraction": current_page_result,
        "experience": parsed.get("experience") or {},
        "match": match,
        "match_percent": match_pct,
        "readiness": readiness,
        "retrieved_at": readiness["generated_at"],
        "extraction": {
            **provider_metadata,
            "confidence": "review recommended" if not request.title or not request.company or not request.jd else "medium",
            "needs_review": True,
            "source": request.page_url or "current page",
        },
        "source": "live_page",
        "analyzer_version": ANALYZER_VERSION,
    }


class RequirementsRequest(BaseModel):
    jd: str = Field(max_length=100000)
    page_skills: list[str] = Field(default_factory=list, max_length=100)

@router.post("/requirements")
def requirements(request: RequirementsRequest):
    parsed = parse_jd(request.jd, page_skills=request.page_skills)
    from backend.services.experience_alignment import requirement
    return {"experience_requirement":requirement(request.jd),"skills": list(dict.fromkeys(s["name"] for s in parsed["mandatory_skills"] + parsed["nice_to_have_skills"])), "requirements": parsed["mandatory_skills"]+parsed["nice_to_have_skills"], "provider": "local_catalog"}

class DetailLookupRequest(BaseModel):
    page_url:str=Field(max_length=2000)
    company:str=Field(max_length=200)
    title:str=Field(max_length=300)
@router.post('/details')
async def lookup_job_details(request:DetailLookupRequest):
    from backend.services.job_detail_lookup import resolve
    return await resolve(request.page_url,request.company,request.title)

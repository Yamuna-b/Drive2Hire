from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional

from backend.services.jd_parser import parse_jd
from backend.services.company_analyzer import fetch_live_web_company_data

router = APIRouter()


class PageCompanyRequest(BaseModel):
    company_name: str = ""
    job_title: Optional[str] = None
    jd: str = ""
    location: str = ""
    page_url: str = ""
    page_salary: str = ""
    about_company: str = ""
    company_followers: str = ""


@router.post("/from-page")
async def company_from_page(request: PageCompanyRequest):
    """Company insights fetched live from web search + JD page text."""
    comp_name = request.company_name.strip()
    job_title = (request.job_title or "").strip()
    if not comp_name:
        return {
            "name": "",
            "job_title": job_title,
            "about_company": request.about_company or "",
            "company_followers": request.company_followers or "",
            "locations": [],
            "tech_stack": [],
            "interview_process": [],
            "salary_bands": "",
            "salary_range": "",
            "sources": [],
            "source": "",
            "page_url": request.page_url,
        }
    
    parsed = parse_jd(request.jd or "")
    from backend.services.company_profile import enrich,technical_skills,clean_about
    skills=technical_skills([item['name'] for item in parsed['mandatory_skills']+parsed['nice_to_have_skills']])
    profile=await enrich(comp_name,job_title,request.about_company or '',skills,request.page_url,request.page_salary)
    # Include active vacancies already retrieved from configured public boards.
    # Exact employer name only; do not match by a vague company substring.
    from backend.db.database import SessionLocal
    from backend.models.opportunity_index import IndexedOpportunity
    from backend.services.company_profile import company_key
    if SessionLocal:
        try:
            with SessionLocal() as db:
                for indexed in db.query(IndexedOpportunity).filter_by(active=True).limit(2000):
                    fact=indexed.facts
                    if company_key(fact.get('company',''))!=company_key(comp_name):continue
                    if fact.get('url') in {j['url'] for j in profile.get('related_jobs',[])}:continue
                    profile.setdefault('related_jobs',[]).append({'title':fact['title'],'url':fact['url'],'locations':[fact.get('location','')],'salary':fact.get('salary') or 'Not disclosed','source':'Indexed public employer board','last_checked_at':indexed.last_checked.isoformat()})
        except Exception:
            profile.setdefault('warnings',[]).append('Indexed employer vacancies unavailable')
    description=profile.get('about_company') or profile.get('public_description') or clean_about(request.about_company)
    return {
        'name':comp_name,'job_title':job_title,'page_url':request.page_url,
        'tech_stack':skills,'about_company':description,
        'company_followers':request.company_followers,
        'followers_scope':'Shown in current page company card; not independently verified',
        'page_salary':request.page_salary or '',
        'source':'Live public company sources and current job page',
        **profile,
    }


@router.post("/analyze-realtime")
async def analyze_company_realtime(request: PageCompanyRequest):
    return await company_from_page(request)


@router.get("/test")
async def test():
    return {"msg": "company router works"}



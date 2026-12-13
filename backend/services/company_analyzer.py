"""Service for analyzing and extracting company information from job postings."""

from typing import Dict, List, Set, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.models.company import Company
import re
import xml.etree.ElementTree as ET
from backend.data.skills import load_skills_database

# Load skills database
SKILLS_DB = load_skills_database()
KNOWN_SKILLS = set(skill['name'].lower() for skill in SKILLS_DB)


def extract_company_info(job_data: Dict) -> Dict:
    """Extract company insights from a single job posting.
    
    Args:
        job_data: Dict with 'company', 'title', 'jd' keys
    
    Returns:
        Dict with extracted: roles, tech_stack, locations, salary, industry
    """
    
    company_name = job_data.get('company', '').strip()
    jd = job_data.get('jd', '').lower()
    title = job_data.get('title', '').lower()
    
    return {
        "roles": extract_roles_from_jd(title, jd),
        "tech_stack": extract_tech_from_jd(jd),
        "locations": extract_locations_from_jd(jd),
        "salary": extract_salary_from_jd(jd),
        "industry": infer_industry(company_name, jd),
    }


def extract_roles_from_jd(title: str, jd: str) -> List[str]:
    """Extract job roles mentioned in JD."""
    
    roles = []
    
    # Common roles in tech
    role_patterns = {
        "Software Engineer": r"software engineer|sde|developer",
        "Frontend Developer": r"frontend|ui\/ux|react|angular|vue",
        "Backend Developer": r"backend|server|api|microservice",
        "DevOps Engineer": r"devops|ci\/cd|infrastructure|kubernetes|docker",
        "Data Engineer": r"data engineer|etl|pipeline|spark",
        "Mobile Developer": r"mobile|ios|android|react native",
        "QA Engineer": r"qa|quality assurance|test engineer",
        "Product Manager": r"product manager|pm",
        "Solutions Architect": r"solutions architect|architect",
        "Database Administrator": r"database|dba|sql",
    }
    
    combined_text = f"{title} {jd}"
    
    for role, pattern in role_patterns.items():
        if re.search(pattern, combined_text):
            roles.append(role)
    
    return list(set(roles)) if roles else []


def extract_tech_from_jd(jd: str) -> List[str]:
    """Extract technology stack from JD using skill database."""
    
    tech_stack: Set[str] = set()
    jd_lower = jd.lower()
    
    # Search for known skills
    for skill in SKILLS_DB:
        skill_name_lower = skill['name'].lower()
        if skill_name_lower in jd_lower:
            tech_stack.add(skill['name'])
    
    # Add regex patterns for common tech
    tech_patterns = {
        "Java": r"\bjava\b",
        "Python": r"\bpython\b",
        "JavaScript": r"\bjavascript\b|\bjs\b",
        "TypeScript": r"\btypescript\b",
        "React": r"\breact\b",
        "Vue": r"\bvue\b",
        "Angular": r"\bangular\b",
        "Node.js": r"\bnode\.?js\b",
        "Express": r"\bexpress\b",
        "Django": r"\bdjango\b",
        "Flask": r"\bflask\b",
        "FastAPI": r"\bfastapi\b",
        "Docker": r"\bdocker\b",
        "Kubernetes": r"\bkubernetes\b|k8s",
        "AWS": r"\baws\b|amazon web services",
        "Azure": r"\bazure\b",
        "GCP": r"\bgcp\b|google cloud",
        "SQL": r"\bsql\b",
        "PostgreSQL": r"\bpostgres\b",
        "MySQL": r"\bmysql\b",
        "MongoDB": r"\bmongodb\b",
        "Redis": r"\bredis\b",
        "Elasticsearch": r"\belasticsearch\b",
        "Kafka": r"\bkafka\b",
        "RabbitMQ": r"\brabbitmq\b",
        "Git": r"\bgit\b",
        "CI/CD": r"\bci\/cd\b|ci cd|continuous integration",
        "Jenkins": r"\bjenkins\b",
        "Terraform": r"\bterraform\b",
        "Microservices": r"\bmicroservice\b",
        "REST API": r"\brest api\b|restful",
        "GraphQL": r"\bgraphql\b",
    }
    
    for tech, pattern in tech_patterns.items():
        if re.search(pattern, jd_lower):
            tech_stack.add(tech)
    
    return sorted(list(tech_stack))


def extract_locations_from_jd(jd: str) -> List[str]:
    """Extract location information from JD."""
    locations = []
    city_patterns = {
        "Kozhikode, Kerala": r"kozhikode|calicut",
        "Kochi, Kerala": r"kochi|cochin",
        "Trivandrum, Kerala": r"trivandrum|thiruvananthapuram",
        "Bangalore": r"bangalore|bengaluru|blr",
        "Hyderabad": r"hyderabad|hyd",
        "Pune": r"pune",
        "Mumbai": r"mumbai|bombay",
        "Delhi / NCR": r"delhi|new delhi|gurgaon|gurugram|noida",
        "Chennai": r"chennai|madras",
        "Kolkata": r"kolkata|calcutta",
        "Remote": r"remote|work from home|wfh",
        "On-site": r"on-site|on site|office",
    }
    jd_lower = jd.lower()
    for location, pattern in city_patterns.items():
        if re.search(pattern, jd_lower):
            locations.append(location)
    return locations


def extract_salary_from_jd(jd: str) -> Optional[str]:
    """Extract salary information from JD."""
    
    # Pattern for INR salary
    inr_pattern = r"[₹]?\s*(\d+\.?\d*)\s*(?:L|Lakh|lakhs|crore|Cr)"
    
    matches = re.findall(inr_pattern, jd, re.IGNORECASE)
    
    if matches:
        return f"₹{matches[0]}L"
    
    # Pattern for dollar amounts
    usd_pattern = r"\$\s*(\d+(?:,\d+)?(?:\.\d+)?)"
    matches = re.findall(usd_pattern, jd)
    
    if matches:
        return f"${matches[0]}"
    
    return None


def infer_industry(company_name: str, jd: str) -> Optional[str]:
    """Infer industry/domain from company name and JD."""
    
    jd_lower = jd.lower()
    
    industry_keywords = {
        "Finance": ["bank", "fintech", "payment", "trading", "insurance"],
        "Healthcare": ["hospital", "health", "medical", "pharma", "clinical"],
        "Retail": ["ecommerce", "retail", "shopping", "marketplace"],
        "Energy": ["energy", "power", "utility", "oil", "gas", "siemens emeter"],
        "Manufacturing": ["manufacturing", "production", "industrial", "automation"],
        "Telecom": ["telecom", "communication", "network", "5g"],
        "Education": ["education", "edtech", "learning"],
        "Automotive": ["automotive", "vehicle", "tesla", "tata"],
        "Media": ["media", "entertainment", "streaming"],
    }
    
    for industry, keywords in industry_keywords.items():
        for keyword in keywords:
            if keyword in jd_lower or (company_name and keyword in company_name.lower()):
                return industry
    
    return None


def get_or_create_company(db: Session, company_name: str) -> Company:
    """Get existing company or create new one."""
    
    company = db.query(Company).filter(
        Company.name.ilike(company_name)
    ).first()
    
    if not company:
        company = Company(
            name=company_name,
            industry="Technology",  # Default
            jobs_analyzed=0
        )
        db.add(company)
        db.flush()
    
    return company


def analyze_company_profile(companies_list: List[Dict]) -> Dict:
    """Analyze multiple job postings to build company profile."""
    all_roles: Set[str] = set()
    all_tech: Set[str] = set()
    all_locations: Set[str] = set()
    salary_data: List[str] = []
    industries: Set[str] = set()
    
    for job in companies_list:
        info = extract_company_info(job)
        all_roles.update(info.get("roles", []))
        all_tech.update(info.get("tech_stack", []))
        all_locations.update(info.get("locations", []))
        
        if info.get("salary"):
            salary_data.append(info["salary"])
        
        if info.get("industry"):
            industries.add(info["industry"])
    
    return {
        "roles": sorted(list(all_roles)),
        "tech_stack": sorted(list(all_tech)),
        "locations": sorted(list(all_locations)),
        "industries": sorted(list(industries)),
        "salary_range": f"{salary_data[0]} - {salary_data[-1]}" if salary_data else None,
        "jobs_analyzed": len(companies_list),
    }


_COMPANY_WEB_CACHE: Dict[str, Dict] = {}


async def fetch_live_web_company_data(company_name: str, job_title: str) -> Dict:
    """Fetch company facts from public web search results and job-page context."""
    import asyncio
    import httpx
    from urllib.parse import urlparse
    import xml.etree.ElementTree as ET
    comp = company_name.strip()
    if not comp or comp.lower() in ("unknown company", "could not read company"):
        return {}
    cache_key = f"{comp.lower()}::{job_title.lower()}".strip()
    if cache_key in _COMPANY_WEB_CACHE:
        return _COMPANY_WEB_CACHE[cache_key]
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    def clean_text(value: str) -> str:
        return re.sub(r"\s+", " ", value or "").strip()
    def extract_salary(text: str) -> str:
        """Return ONLY an explicit numeric salary found near salary wording."""
        if not text:
            return ""
        windows = re.split(r"(?<=[.!?])\s+", text) + re.split(r"[|•·]+", text)
        salary_context = re.compile(r"(?i)(salary|ctc|stipend|compensation|package|lpa|annual)")
        inr_range = re.compile(
            r"(?:₹|INR)?\s*(\d{1,2}(?:\.\d{1,2})?)\s*(?:-|–|to|~)\s*(?:₹\s*)?(\d{1,2}(?:\.\d{1,2})?)\s*(?:LPA|Lakhs?|L(?![a-z]))",
            re.I,
        )
        inr_single = re.compile(r"(?:₹|INR)\s*(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?)\s*(?:LPA|Lakhs?|Cr(?:ore)?|L(?![a-z]))", re.I)
        usd_range = re.compile(
            r"\$\s*(\d{2,3}(?:,\d{3})*(?:\.\d+)?)\s*(?:k)?\s*(?:-|–|to|~)\s*\$?\s*(\d{2,3}(?:,\d{3})*(?:\.\d+)?)\s*(k|/yr|per\s*year|annually)?",
            re.I,
        )
        for window in windows:
            if not window or not salary_context.search(window):
                continue
            m = inr_range.search(window)
            if m and float(m.group(1)) < float(m.group(2)) <= 500:
                return f"₹{m.group(1)}L – ₹{m.group(2)}L"
            m = inr_single.search(window)
            if m:
                val = float(m.group(1).replace(",", ""))
                unit = m.group(0).lower()
                if ("lpa" in unit or "lakh" in unit or re.search(r"\bl\b", unit.replace("inr", "").replace("₹", ""))) and 0.5 <= val <= 500:
                    return f"₹{m.group(1)}L"
                if "cr" in unit and 0.05 <= val <= 100:
                    return f"₹{m.group(1)} Cr"
            m = usd_range.search(window)
            if m:
                lo_s, hi_s = m.group(1).replace(",", ""), m.group(2).replace(",", "")
                lo, hi = float(lo_s), float(hi_s)
                mult = 1000 if (m.group(3) or "").lower().startswith("k") else 1
                if 1000 <= lo * mult <= 1_000_000 and lo < hi:
                    suffix = "k" if mult == 1000 else ""
                    return f"${lo_s}{suffix} – ${hi_s}{suffix}"
        return ""

    def extract_interview_snippets(results: List[Dict]) -> List[str]:
        snippets: List[str] = []
        seen_norm = set()
        interview_keywords = [
            "technical round", "technical interview", "coding round", "coding test",
            "hr round", "hr interview", "manager round", "hiring manager", "final round",
            "screening round", "interview process", "interview experience", "phone screen",
            "round 1", "round 2", "round 3", "round 4", "system design round", "dsa round",
        ]
        noise = re.compile(r"(?i)sign in|create (a )?free account|glassdoor app|download|cookie|privacy|advert")
        for item in results:
            combined = clean_text(f"{item.get('title', '')} — {item.get('snippet', '')}")
            if not combined or noise.search(combined):
                continue
            lower = combined.lower()
            if any(k in lower for k in interview_keywords):
                norm = re.sub(r"[^a-z0-9]", "", lower)[:120]
                if norm in seen_norm:
                    continue
                seen_norm.add(norm)
                snippets.append(combined[:280])
        return snippets[:5]

    async def search_rss(query: str, client: httpx.AsyncClient) -> List[Dict]:
        try:
            res = await client.get(
                "https://www.bing.com/search",
                params={"q": query, "format": "rss"},
                headers=headers,
            )
            if res.status_code != 200:
                return []
            root = ET.fromstring(res.text)
            results: List[Dict] = []
            for item in root.findall("./channel/item"):
                title = clean_text(item.findtext("title", default=""))
                link = clean_text(item.findtext("link", default=""))
                snippet = clean_text(item.findtext("description", default=""))
                if link:
                    results.append({"title": title, "url": link, "snippet": snippet})
            return results[:6]
        except Exception:
            return []

    base_query = f'"{comp}" {job_title}'.strip()
    queries = [
        f"site:glassdoor.com {base_query} interview process",
        f"site:ambitionbox.com {base_query} interview",
        f"site:glassdoor.com {base_query} salary",
    ]

    all_results: List[Dict] = []
    try:
        async with httpx.AsyncClient(timeout=3.0, follow_redirects=True) as client:
            tasks = [search_rss(q, client) for q in queries]
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            for resp in responses:
                if isinstance(resp, list):
                    all_results.extend(resp)
    except Exception:
        pass

    deduped: List[Dict] = []
    seen_urls = set()
    for item in all_results:
        url = item.get("url", "")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        deduped.append(item)

    source_links: List[Dict] = []
    for item in deduped:
        url = item.get("url", "")
        host = urlparse(url).netloc.lower()
        if "glassdoor.com" in host:
            source_name = "Glassdoor"
        elif "ambitionbox.com" in host:
            source_name = "AmbitionBox"
        elif "accenture.com" in host or "careers" in host or "linkedin.com" in host:
            source_name = "Official careers page"
        else:
            source_name = "Public web search"
        source_links.append({"name": source_name, "url": url})

    if not source_links and deduped:
        source_links.append({"name": "Public web search", "url": deduped[0].get("url", "")})

    snippet_text = " ".join(f"{item.get('title', '')} {item.get('snippet', '')}" for item in deduped)
    salary_range = extract_salary(snippet_text)
    interview_process = extract_interview_snippets(deduped)

    result = {
        "name": comp,
        "website": "",
        "company_type": "",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "industry": infer_industry(comp, snippet_text),
        "locations": [
            city for city in ["Bangalore", "Bengaluru", "Hyderabad", "Chennai", "Pune", "Mumbai", "Gurgaon", "Noida", "Kozhikode", "Kochi", "Trivandrum", "Seattle", "New York", "London", "San Francisco"]
            if city.lower() in snippet_text.lower()
        ],
        "salary_range": salary_range,
        "recruiter_contacts": [],
        "interview_process": interview_process,
        "sources": source_links,
        "source": "Public web search" if source_links else "",
    }
    _COMPANY_WEB_CACHE[cache_key] = result
    return result

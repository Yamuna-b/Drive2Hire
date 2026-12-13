"""Conservative feed matching. Evidence signals are explained, never called mastery."""
import re
from functools import lru_cache
from backend.services.jd_parser import NORMALIZATION_MAP

SKILL_PATTERNS=[(alias.casefold(),re.compile(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',re.I),canonical) for alias,canonical in NORMALIZATION_MAP.items() if len(alias)>1]
@lru_cache(maxsize=2048)
def requirements(description):
    folded=description.casefold()
    return sorted({canonical for alias,pattern,canonical in SKILL_PATTERNS if alias in folded and pattern.search(description)})

def mentions(skill,text):
    return bool(re.search(r'(?<!\w)'+re.escape(skill)+r'(?!\w)',text,re.I))

def match(facts,state):
    master=dict(state.get('masterProfile') or {})
    # Discovery uses existing resume/profile skills without requiring an application profile.
    saved_skills=state.get('userSkills') or []
    profile_skills=[item if isinstance(item,str) else (item.get('name') or item.get('skill_name') or item.get('skill') or '') for item in saved_skills if isinstance(item,(str,dict))]
    master['skills']=list(dict.fromkeys([*master.get('skills',[]),*filter(None,profile_skills)]))
    title=facts['title'];description=facts.get('description','')
    filters=state.get('jobFilters',{})
    roles=filters.get('roles') if 'roles' in filters else (master.get('roles','') or (state.get('candidatePreferences') or {}).get('roles',''))
    role_patterns={
        'software engineer':r'\bsoftware\s+(engineer|developer)\b',
        'frontend developer':r'\bfront[ -]?end\b', 'backend developer':r'\bback[ -]?end\b',
        'full stack developer':r'\bfull[ -]?stack\b', 'python developer':r'\bpython\b',
        'java developer':r'\bjava\b', 'web developer':r'\bweb\b',
        'mobile app developer':r'\b(mobile|android|ios|flutter)\b',
        'data analyst':r'\bdata\s+analyst\b', 'data scientist':r'\bdata\s+scien',
        'machine learning engineer':r'\b(machine learning|ml)\b', 'ai engineer':r'\b(ai|artificial intelligence)\b',
        'cloud engineer':r'\bcloud\b', 'devops engineer':r'\b(devops|site reliability|sre)\b',
        'qa / test engineer':r'\b(qa|quality assurance|test|testing|sdet)\b',
        'cybersecurity analyst':r'\b(cyber|security)\w*', 'ui / ux designer':r'\b(ui|ux|user experience|user interface)\b',
        'database engineer':r'\b(database|dba)\b'
    }
    selected_roles=[part.strip().casefold() for part in roles.split(',') if part.strip()]
    def role_matches(role):
        if role in role_patterns:return bool(re.search(role_patterns[role],title,re.I))
        return any(mentions(word,title) for word in re.findall(r'[\w+#]+',role) if len(word)>2)
    if selected_roles and not any(role_matches(role) for role in selected_roles):return None
    # Explicit senior titles are excluded from the student feed, not unknown experience.
    if filters.get('experience')!='senior' and re.search(r'\b(senior|staff|principal|director|head|manager)\b',title,re.I):return None
    location=(filters.get('location') if 'location' in filters else master.get('location','')).strip()
    places=[part.strip().casefold() for part in location.split(',') if part.strip()]
    aliases={'bengaluru':['bengaluru','bangalore'],'gurugram':['gurugram','gurgaon'],'delhi ncr':['delhi','new delhi','noida','gurugram','gurgaon','ghaziabad','faridabad'],'kochi':['kochi','cochin'],'thiruvananthapuram':['thiruvananthapuram','trivandrum'],'mysuru':['mysuru','mysore'],'mangaluru':['mangaluru','mangalore']}
    location_text=(facts.get('location','')+' '+facts.get('work_mode','')).casefold()
    if places and not any(mentions(alias,location_text) for place in places for alias in aliases.get(place,[place])) and not ('location' not in filters and 'remote' in location_text):return None
    job_type=filters.get('job_type','')
    kind=(facts.get('employment_type','')+' '+title).lower().replace(' ','-')
    if job_type and job_type not in kind and not (job_type=='internship' and 'intern' in kind):return None
    mode=filters.get('work_mode','')
    mode_text=(facts.get('work_mode','')+' '+facts.get('location','')+' '+description).lower()
    if mode and not any(term in mode_text for term in {'remote':['remote'],'hybrid':['hybrid'],'on-site':['on-site','onsite','on site','in person']}[mode]):return None
    experience=filters.get('experience','')
    if experience and not re.search({'entry':r'\b(intern|entry|graduate|junior|new grad)\b','junior':r'\b(junior|associate|entry)\b','mid':r'\b(mid|intermediate|level 2|engineer ii)\b','senior':r'\b(senior|staff|principal|lead)\b'}[experience],title,re.I):return None
    skills=requirements(description)
    repos=state.get('githubRepos',[]);projects=[*(state.get('projects') or []),*(master.get('projects') or [])]
    reasons=[];unknown=[]
    for skill in skills:
        signals=[]
        for repo in repos if isinstance(repos,list) else []:
            if not isinstance(repo,dict):continue
            if repo.get('unavailable') or repo.get('private') or repo.get('fork') or repo.get('evidence_eligible') is False:continue
            stack=repo.get('languages',repo.get('language',[]))
            if mentions(skill,str(stack)):signals.append('public repository language signal');break
        for project in projects if isinstance(projects,list) else []:
            # A project description is self-report, not verified implementation.
            if mentions(skill,str(project)):signals.append('saved project description');break
        interviews=state.get('jobInterviews',{})
        results=[r for item in interviews.values() if isinstance(item,dict) for r in item.get('assessment',{}).get('results',[]) if isinstance(r,dict) and r.get('skill','').casefold()==skill.casefold() and r.get('correct') is not None] if isinstance(interviews,dict) else []
        if results:
            correct=sum(r['correct'] is True for r in results)
            signals.append(f'saved practice results: {correct}/{len(results)} correct')
        if signals:reasons.append(skill+': '+', '.join(signals))
        elif any(mentions(skill,s) for s in master.get('skills',[])):unknown.append(skill+': declared; supporting evidence not established')
        else:unknown.append(skill+': evidence not yet available')
    if not reasons and not any(mentions(s,description) for s in master.get('skills',[])):return None
    return {'category':'worth_considering' if reasons else 'needs_clarification','reasons':reasons[:3],'uncertainties':unknown[:5]+['Check employer eligibility and experience requirements.'],'matched_skills':[s for s in master.get('skills',[]) if mentions(s,description)],'eligibility':'Employer eligibility is not confirmed.'}

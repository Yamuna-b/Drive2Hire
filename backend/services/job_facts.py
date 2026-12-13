"""Explicit job facts, preserving the supporting phrase instead of guessing."""
import re

def details(title,jd):
    text=title or ''
    level=re.search(r'\b(?:entry[- ]level|mid[- ]level|senior|junior|staff|principal|lead|intern(?:ship)?)\b',text,re.I)
    if not level:level=re.search(r'(?:seniority|experience|job) level\s*[:\-]\s*(entry[- ]level|mid[- ]level|senior|junior|staff|principal|lead|intern)',jd or '',re.I)
    grade=re.search(r'\bL[1-9]\d?\b',text,re.I) or re.search(r'\b(?:engineer|developer|analyst)\s+(I{1,3}|IV|[1-9])\b',text,re.I)
    relocation=None;phrase=''
    for pattern,value in [(r'[^.\n]{0,60}\b(?:no relocation|relocation(?: assistance| support| package)? (?:is )?(?:not (?:offered|provided|available)|unavailable))\b[^.\n]{0,60}','not_offered'),(r'[^.\n]{0,60}\brelocation (?:assistance|support|package|provided|offered|available)\b[^.\n]{0,60}','offered'),(r'[^.\n]{0,60}\b(?:must|willing to|required to) relocate\b[^.\n]{0,60}','required')]:
        match=re.search(pattern,jd or '',re.I)
        if match:relocation=value;phrase=match.group(0).strip();break
    return {'job_level':(grade.group(1) if grade.lastindex else grade.group(0)) if grade else None,'level_evidence':grade.group(0) if grade else '', 'seniority':(level.group(1) if level.lastindex else level.group(0)) if level else None,'seniority_evidence':level.group(0) if level else '', 'relocation':relocation,'relocation_evidence':phrase}

def metadata(jd):
    from backend.services.experience_alignment import requirement
    experience=requirement(jd)
    location=re.search(r'(?:^|\n)\s*(?:job\s+location|location|based in)\s*[:\-]\s*([^\n]{2,140})',jd or '',re.I)
    mode=re.search(r'\b(remote|hybrid|on[- ]site|work from home)\b',jd or '',re.I)
    employment=re.search(r'\b(full[- ]time|part[- ]time|internship|contract|temporary)\b',jd or '',re.I)
    salary=re.search(r'(?:^|\n)\s*(?:salary|compensation|pay range)\s*[:\-]\s*([^\n]{2,140})',jd or '',re.I)
    return {'location':location.group(1).strip() if location else '', 'work_mode':mode.group(0) if mode else '', 'employment_type':employment.group(0) if employment else '', 'salary':salary.group(1).strip() if salary else '', 'experience':experience['text'] if experience else ''}

"""Conservative numeric job-experience requirement and separate self-report comparison."""
import re
PATTERN=re.compile(r'(?:(?:at least|minimum(?: of)?|minimum experience(?: of)?)\s*)?(\d{1,2}(?:\.\d+)?)\s*(?:\+|[-–]\s*(\d{1,2}(?:\.\d+)?))?\s*(?:years?|yrs?)\s*(?:of\s+)?(?:(?:relevant|professional|commercial|industry|hands[- ]on|work)\s+)*(?:experience)?',re.I)
def requirement(text):
    for line in re.split(r'[\n\r;]',text or ''):
        for found in PATTERN.finditer(line):
            if not re.search(r'experience|minimum|at least|\+',line,re.I):continue
            if re.search(r'(?:maximum|up to|at most)\s*$',line[:found.start()],re.I):continue
            if re.match(r'\s*(?:degree|course|program|education)',line[found.end():],re.I):continue
            minimum=float(found.group(1));maximum=float(found.group(2)) if found.group(2) else None
            if minimum>60 or maximum is not None and maximum<minimum:continue
            return {'minimum_years':minimum,'maximum_years':maximum,'text':line.strip()[:300],'kind':'preferred' if re.search(r'preferred|nice to have|desirable',line,re.I) else 'required','scope':'experience described in the quoted requirement'}
    return None

def compare(text,answers):
    required=requirement(text)
    if not required:return {'status':'not_stated','requirement':None,'message':'No unambiguous numeric experience requirement was detected.'}
    value=(answers or {}).get('Relevant experience years','')
    try:
        years=float(value)
        if not 0<=years<=60:raise ValueError()
    except (TypeError,ValueError):return {'status':'needs_clarification','requirement':required,'message':'Confirm your experience relevant to this requirement.'}
    meets=years>=required['minimum_years']
    return {'status':'meets_stated_minimum' if meets else 'below_stated_minimum','requirement':required,'declared_years':years,'source':'self_report','message':f"You reported {years:g} years; this posting states {required['minimum_years']:g}+ years. "+('The stated minimum is met on your self-report.' if meets else 'Your reported experience is below the stated minimum.')+' This does not verify experience or guarantee eligibility.'}

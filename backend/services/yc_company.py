"""Read publicly embedded YC company records; validate name and batch before use."""
import html,json,re
from urllib.parse import urljoin,urlparse

def identity(name):
    batch=re.search(r'\b([WSF]\d{2})\b',name,re.I)
    clean=re.sub(r'\([^)]*\bYC\b[^)]*\)','',name,flags=re.I)
    clean=re.sub(r'\bYC\s*[WSF]\d{2}\b','',clean,flags=re.I).strip()
    return clean,batch.group(1).upper() if batch else None

def parse_yc(document,requested,url):
    match=re.search(r'data-page=[\"]([^\"]+)[\"]',document)
    if not match:return None
    try:props=json.loads(html.unescape(match.group(1))).get('props',{});company=props.get('company',{})
    except (ValueError,TypeError,AttributeError):return None
    if not isinstance(props,dict) or not isinstance(company,dict):return None
    name,batch=identity(requested)
    key=lambda value:re.sub(r'[^a-z0-9]','',str(value).lower())
    if key(company.get('name'))!=key(name) or (batch and company.get('batch')!=batch):return None
    source={'name':'Y Combinator company profile','url':url}
    leaders=[{'name':f['full_name'],'role':f.get('title') or 'Founder','contact':None,'source_url':url,'scope':'Published active founder record; not an inferred CEO/CTO title'} for f in company.get('founders',[]) if isinstance(f,dict) and f.get('is_active') and f.get('full_name')]
    jobs=[]
    for job in props.get('jobPostings',[]):
        if not isinstance(job,dict):continue
        if key(job.get('companyName'))!=key(name):continue
        link=urljoin(url,job.get('url',''))
        if urlparse(link).hostname!='www.ycombinator.com' or '/jobs/' not in urlparse(link).path:continue
        jobs.append({'title':job.get('title',''),'salary':job.get('salaryRange') or 'Not disclosed','stack':[s if isinstance(s,str) else s.get('name','') for s in (job.get('skills') or []) if isinstance(s,(str,dict))],'locations':[job['location']] if job.get('location') else [],'url':link,'source':'Live YC company job listings','availability':'Listed on fetched YC company page; confirm availability before applying'})
    tags=company.get('tags') or []
    description=company.get('long_description') or company.get('one_liner') or ''
    return {'name':company.get('name'),'public_description':description,'about_company':description,'industry':', '.join(tags) or 'Not available','company_type':', '.join(tags)+' (YC categories)' if tags else 'Not stated','locations':[company['location']] if company.get('location') else [],'website':company.get('website') or '', 'leadership':leaders,'related_jobs':jobs,'typical_roles':jobs,'products_services':[{'name':company['one_liner'],'source_url':url}] if company.get('one_liner') else [],'sources':[source],'identity_source':url}

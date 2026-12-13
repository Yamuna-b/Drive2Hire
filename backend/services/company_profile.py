"""Public company facts and live structured job listings with provenance."""
import asyncio, json, re, html, socket, ipaddress
from datetime import datetime, timezone
from urllib.parse import urlparse
import xml.etree.ElementTree as ET
import httpx
from backend.services.jd_parser import parse_jd

HEADERS={'User-Agent':'Drive2Hire/0.5 (public placement research)','Accept':'application/json,text/html'}
def plain(value):return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',str(value or '')))).strip()
def company_key(value):
    from backend.services.yc_company import identity
    return re.sub(r'\s+',' ',re.sub(r'\b(?:inc|llc|ltd|limited|corporation|corp|company)\b','',re.sub(r'[^a-z0-9 ]','',identity(value)[0].lower()))).strip()

def technical_skills(skills):
    excluded={'performance','performance optimization','problem solving','communication','teamwork','data structures & algorithms','data structures and algorithms','agile methodologies','agile','scrum','web development','backend development','frontend development','leadership','collaboration','time management'}
    return [s for s in dict.fromkeys(skills) if s.casefold() not in excluded]

def clean_about(value):
    value=plain(value)
    if len(value)<40 or sum(word in value.lower() for word in ['stipend:','duration:','start date:','responsibilities','requirements','nice to have'])>=3:return ''
    return value
def layers(skills):
    groups={'Frontend':[],'Backend':[],'Cloud':[],'Infrastructure':[],'Databases':[],'Languages & other':[]}
    rules={'Frontend':['react','angular','vue','html','css','tailwind','next.js'],'Backend':['fastapi','django','flask','spring','node.js','express','rest','graphql'],'Cloud':['aws','azure','gcp','google cloud','ec2','s3','lambda'],'Infrastructure':['docker','kubernetes','terraform','jenkins','ci/cd','linux','git','ansible'],'Databases':['sql','mongo','redis','cassandra','oracle','prisma']}
    for skill in technical_skills(skills):
        group=next((g for g,keys in rules.items() if any(k in skill.lower() for k in keys)),'Languages & other');groups[group].append(skill)
    return groups

def parse_postings(document,company,url,now=None):
    today=(now or datetime.now(timezone.utc)).date().isoformat();found=[]
    def visit(value):
        if isinstance(value,list):
            for item in value:visit(item)
        elif isinstance(value,dict):
            if value.get('@type')=='JobPosting' or 'JobPosting' in (value.get('@type') if isinstance(value.get('@type'),list) else []):
                org=value.get('hiringOrganization') or {};name=org.get('name','') if isinstance(org,dict) else str(org)
                if company_key(name)!=company_key(company):return
                if value.get('validThrough') and str(value['validThrough'])[:10]<today:return
                salary=value.get('baseSalary');salary_text='Not disclosed'
                if isinstance(salary,dict):
                    amount=salary.get('value',{});amount=amount if isinstance(amount,dict) else {'value':amount};salary_text=' '.join(str(x) for x in [salary.get('currency',''),amount.get('minValue') or amount.get('value',''),'-' if amount.get('maxValue') else '',amount.get('maxValue',''),amount.get('unitText','')] if x!='')
                elif salary:salary_text=str(salary)
                description=plain(value.get('description'));parsed=parse_jd(description);skills=[s['name'] for s in parsed['mandatory_skills']+parsed['nice_to_have_skills']]
                location=value.get('jobLocation') or [];location=location if isinstance(location,list) else [location];locations=[]
                for place in location:
                    address=place.get('address',{}) if isinstance(place,dict) else {};locations.append(', '.join(str(address.get(k,'')) for k in ['addressLocality','addressRegion','addressCountry'] if address.get(k)))
                found.append({'title':plain(value.get('title') or value.get('name')),'salary':salary_text,'stack':skills,'locations':locations,'url':url,'source':'Live JobPosting JSON-LD','date_posted':value.get('datePosted'),'valid_through':value.get('validThrough'),'availability':'Listed on fetched page; check application availability with employer'})
            for key in ['@graph','mainEntity','itemListElement','item']: 
                if key in value:visit(value[key])
    for source in re.findall(r'<script[^>]*type=[\"\']application/ld\+json[\"\'][^>]*>(.*?)</script>',document,re.I|re.S):
        try:visit(json.loads(html.unescape(source)))
        except (ValueError,TypeError):pass
    return found

async def safe_page(client,url):
    for _ in range(3):
        parsed=urlparse(url)
        if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.port not in {None,443}:return ''
        try:
            addresses=await asyncio.to_thread(socket.getaddrinfo,parsed.hostname,443,type=socket.SOCK_STREAM)
            if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):return ''
        except (OSError,ValueError):return ''
        async with client.stream('GET',url,follow_redirects=False,timeout=6) as response:
            if response.is_redirect:
                from urllib.parse import urljoin
                url=urljoin(url,response.headers.get('location',''));continue
            if response.status_code!=200:return ''
            chunks=[];length=0
            async for chunk in response.aiter_bytes():
                length+=len(chunk)
                if length>1024*1024:return ''
                chunks.append(chunk)
            return b''.join(chunks).decode('utf-8',errors='replace')
    return ''

async def enrich(company,job_title,about,skills,page_url,page_salary):
    skills=technical_skills(skills);about=clean_about(about)
    stamp=datetime.now(timezone.utc).isoformat();result={'company_type':'Not stated','industry':'Not available','locations':[],'products_services':[],'leadership':[],'recruiter_contacts':[],'typical_roles':[],'related_jobs':[],'sources':[],'fetched_at':stamp,'stack_layers':layers(skills),'warnings':[]}
    if re.search(r'\bproduct[- ]based\b',about,re.I):result['company_type']='Product-based (current page)'
    elif re.search(r'\bservice[- ]based\b',about,re.I):result['company_type']='Service-based (current page)'
    if job_title:result['typical_roles'].append({'title':job_title,'salary':page_salary or 'Not disclosed','stack':skills,'url':page_url,'source':'Current job page'})
    async with httpx.AsyncClient(timeout=6,headers=HEADERS) as client:
        async def yc():
            from backend.services.yc_company import identity,parse_yc
            name,batch=identity(company)
            if not batch or not re.search(r'\bYC\b',company,re.I):return
            slug=re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')
            if not slug:return
            url='https://www.ycombinator.com/companies/'+slug
            try:
                profile=parse_yc(await safe_page(client,url),company,url)
                if profile:
                    current=result['typical_roles'];result.update(profile);result['typical_roles']=current+profile['typical_roles']
                else:result['warnings'].append('YC company name/batch could not be confirmed')
            except (httpx.HTTPError,ValueError):result['warnings'].append('YC company source unavailable')
        async def wikidata():
            if re.search(r'\bYC\s*[WSF]\d{2}\b',company,re.I):return
            try:
                r=await client.get('https://www.wikidata.org/w/api.php',params={'action':'wbsearchentities','search':company,'language':'en','format':'json','limit':5});r.raise_for_status()
                match=next((e for e in r.json().get('search',[]) if company_key(e.get('label',''))==company_key(company)),None)
                if not match:return
                result['public_description']=match.get('description','');eid=match['id'];r=await client.get('https://www.wikidata.org/w/api.php',params={'action':'wbgetentities','ids':eid,'props':'claims','format':'json'});r.raise_for_status();claims=r.json().get('entities',{}).get(eid,{}).get('claims',{})
                def values(prop):
                    rows=[]
                    for claim in claims.get(prop,[]):
                        if claim.get('rank')=='deprecated':continue
                        ended=any(str(q.get('datavalue',{}).get('value',{}).get('time','')).lstrip('+')[:10]<=stamp[:10] for q in claim.get('qualifiers',{}).get('P582',[]))
                        if ended:continue
                        value=claim.get('mainsnak',{}).get('datavalue',{}).get('value')
                        if value:rows.append(value)
                    return rows[:10]
                industry=values('P452');locations=values('P159')+values('P276');products=values('P1056');leaders=values('P169');websites=values('P856')
                ids=list(dict.fromkeys(v['id'] for v in industry+locations+products+leaders if isinstance(v,dict) and v.get('id')))
                labels={}
                if ids:
                    response=await client.get('https://www.wikidata.org/w/api.php',params={'action':'wbgetentities','ids':'|'.join(ids[:50]),'props':'labels','languages':'en','format':'json'});response.raise_for_status();labels={key:value.get('labels',{}).get('en',{}).get('value',key) for key,value in response.json().get('entities',{}).items()}
                source=f'https://www.wikidata.org/wiki/{eid}';result['sources'].append({'name':'Wikidata company record','url':source});result['website']=next((w for w in websites if isinstance(w,str) and w.startswith('https://')),'')
                result['industry']=', '.join(labels[v['id']] for v in industry if isinstance(v,dict) and v.get('id') in labels) or 'Not available'
                result['locations']=[labels[v['id']] for v in locations if isinstance(v,dict) and v.get('id') in labels]
                result['products_services']=[{'name':labels[v['id']],'source_url':source} for v in products if isinstance(v,dict) and v.get('id') in labels]
                result['leadership']=[{'name':labels[v['id']],'role':'Chief executive officer','contact':None,'source_url':source,'scope':'Public knowledge-base statement; check employer for current officeholder'} for v in leaders if isinstance(v,dict) and v.get('id') in labels]
            except (httpx.HTTPError,ValueError,KeyError):result['warnings'].append('Company knowledge-base information unavailable')
        async def search_jobs():
            try:
                r=await client.get('https://www.bing.com/search',params={'q':f'"{company}" careers jobs openings','format':'rss'});r.raise_for_status();root=ET.fromstring(r.text)
                links=[i.findtext('link','') for i in root.findall('./channel/item') if re.search(r'jobs?|careers|positions|vacanc',i.findtext('link',''),re.I)][:4]
                async def fetch(url):
                    try:return parse_postings(await safe_page(client,url),company,url)
                    except (httpx.HTTPError,ValueError):return []
                postings=await asyncio.gather(*(fetch(url) for url in links))
                for group in postings:
                    for posting in group:
                        if posting['url'] not in {j['url'] for j in result['related_jobs']}:result['related_jobs'].append(posting);result['typical_roles'].append(posting)
            except (httpx.HTTPError,ET.ParseError):result['warnings'].append('Public related-job search unavailable')
        await asyncio.gather(yc(),wikidata(),search_jobs())
        if result.get('website'):
            try:
                document=await safe_page(client,result['website'])
                # Executives and contacts are accepted only when explicitly stated on the public official page.
                for name,role in re.findall(r'([A-Z][a-z]+(?: [A-Z][a-z]+){1,3})\s*[,|–-]\s*(CEO|CTO|Chief Executive Officer|Chief Technology Officer)\b',plain(document))[:8]:
                    if not any(p['name']==name for p in result['leadership']):result['leadership'].append({'name':name,'role':role,'contact':None,'source_url':result['website'],'scope':'Explicitly stated on fetched official page'})
                for email in set(re.findall(r'mailto:([^?\"\'<> ]+@[^?\"\'<> ]+)',document)):
                    if re.search(r'career|recruit|jobs|talent|hr@',email,re.I):result['recruiter_contacts'].append({'email':email,'source_url':result['website']})
                if document:result['sources'].append({'name':'Official website','url':result['website']})
            except (httpx.HTTPError,ValueError):pass
    result['note']='Public-source facts may be incomplete. Salary values belong to individual listings; knowledge-base locations are not a complete office directory. No private contact data or guessed executives are generated.'
    return result

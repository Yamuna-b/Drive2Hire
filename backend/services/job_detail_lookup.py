"""Bounded public lookup: fill fields only from explicitly same-vacancy structured data."""
import asyncio,json,re,html,xml.etree.ElementTree as ET
from urllib.parse import urlparse,parse_qs,urlunparse,urlencode
import httpx
from backend.services.company_profile import safe_page,company_key,HEADERS,plain
from backend.services.job_facts import metadata

def identity(url):
    try:
        p=urlparse(url)
        if p.scheme!='https' or not p.hostname:return ''
        if p.hostname=='linkedin.com' or p.hostname.endswith('.linkedin.com'):
            job=re.search(r'/jobs/view/(\d+)',p.path)
            identifier=job.group(1) if job else parse_qs(p.query).get('currentJobId',[''])[0]
            if identifier:return 'linkedin-job:'+identifier
        query={k:v for k,v in parse_qs(p.query).items() if not k.lower().startswith('utm_') and k not in {'trackingId','refId','eBP','alternateChannel'}}
        return urlunparse(('https',p.hostname.lower(),p.path.rstrip('/'),'',urlencode(sorted((k,value) for k,values in query.items() for value in values)),''))
    except ValueError:return ''

def matching_facts(document,page_url,company,title):
    expected=identity(page_url)
    if not expected:return None
    def walk(value):
        if isinstance(value,list):
            for item in value:yield from walk(item)
        elif isinstance(value,dict):
            if value.get('@type')=='JobPosting' or isinstance(value.get('@type'),list) and 'JobPosting' in value['@type']:yield value
            for key in ('@graph','mainEntity','itemListElement','item'):
                if key in value:yield from walk(value[key])
    for block in re.findall(r'<script[^>]*type=[\"\']application/ld\+json[\"\'][^>]*>(.*?)</script>',document,re.S|re.I):
        try:jobs=walk(json.loads(html.unescape(block)))
        except (ValueError,TypeError):continue
        for job in jobs:
            refs=[job.get('url'),job.get('@id')];same=job.get('sameAs',[]);refs+=same if isinstance(same,list) else [same]
            if not any(isinstance(ref,str) and identity(ref)==expected for ref in refs):continue
            org=job.get('hiringOrganization') or {}
            if not isinstance(org,dict) or company_key(org.get('name',''))!=company_key(company):continue
            if plain(job.get('title','')).casefold()!=title.strip().casefold():continue
            facts=metadata(plain(job.get('description','')))
            location=job.get('jobLocation',[]);location=location if isinstance(location,list) else [location];names=[]
            for item in location:
                address=item.get('address',{}) if isinstance(item,dict) else {}
                if isinstance(address,dict):
                    parts=[address.get(key) for key in ('addressLocality','addressRegion','addressCountry')]
                    parts=[v.get('name','') if isinstance(v,dict) else v for v in parts];name=', '.join(str(v) for v in parts if v)
                    if name:names.append(name)
            if names:facts['location']='; '.join(names)
            if job.get('jobLocationType')=='TELECOMMUTE':facts['work_mode']='Remote'
            if isinstance(job.get('employmentType'),str):facts['employment_type']=job['employmentType']
            return {k:v for k,v in facts.items() if v}
    return None

async def resolve(page_url,company,title):
    if not identity(page_url) or not company or not title:return {'facts':{},'status':'insufficient_identity'}
    async def lookup():
        async with httpx.AsyncClient(timeout=5,headers=HEADERS) as client:
            key=identity(page_url)
            reference='https://www.linkedin.com/jobs/view/'+key.split(':')[-1]+'/' if key.startswith('linkedin-job:') else key
            links=[reference]
            try:
                response=await client.get('https://www.bing.com/search',params={'q':f'"{company}" "{title}" "{reference}"','format':'rss'})
                if response.status_code==200:links += [item.findtext('link','') for item in ET.fromstring(response.text).findall('./channel/item')][:3]
            except (httpx.HTTPError,ET.ParseError):pass
            async def check(url):
                try:return (url,matching_facts(await safe_page(client,url),page_url,company,title))
                except (httpx.HTTPError,ValueError,KeyError):return (url,None)
            results=await asyncio.gather(*(check(url) for url in dict.fromkeys(links)))
            for url,facts in results:
                if facts:return {'facts':facts,'status':'same_vacancy_verified','source_url':url}
            return {'facts':{},'status':'same_vacancy_not_verified'}
    try:return await asyncio.wait_for(lookup(),timeout=10)
    except (TimeoutError,httpx.HTTPError):return {'facts':{},'status':'lookup_unavailable'}

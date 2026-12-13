"""Bounded public GitHub evidence with explicit provenance and partial-failure reporting."""
import asyncio
import base64
import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import quote
import httpx

async def collect(username):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}',username):
        return {'error':'Invalid GitHub username'}
    stamp=datetime.now(timezone.utc).isoformat()
    headers={'Accept':'application/vnd.github+json','User-Agent':'Drive2Hire'}
    if os.getenv('GITHUB_TOKEN'):headers['Authorization']='Bearer '+os.environ['GITHUB_TOKEN']
    warnings=[]
    async with httpx.AsyncClient(timeout=10,headers=headers) as client:
        response=await client.get(f'https://api.github.com/users/{quote(username)}/repos',params={'per_page':100,'sort':'pushed','type':'owner'})
        if response.status_code!=200:
            return {'error':f'GitHub repository request failed ({response.status_code}); check username or rate limits','retrieved_at':stamp}
        repos=response.json()
        truncated=False
        # Page repository metadata without fetching every dependency file.
        for page in range(2,11):
            if not response.links.get('next'):break
            response=await client.get(f'https://api.github.com/users/{quote(username)}/repos',params={'per_page':100,'sort':'pushed','type':'owner','page':page})
            if response.status_code!=200:
                warnings.append('Some repositories could not be loaded; retry GitHub sync.');truncated=True;break
            repos.extend(response.json())
        truncated=truncated or bool(response.links.get('next'))
        # Sample recently pushed owned repositories; forks are labelled and excluded from skill evidence.
        selected=sorted(repos,key=lambda r:r.get('pushed_at') or '',reverse=True)[:5]
        async def enrich(repo):
            owner=(repo.get('owner') or {}).get('login',username);name=repo['name'];root=f'https://api.github.com/repos/{quote(owner,safe="")}/{quote(name,safe="")}'
            result={'name':name,'description':repo.get('description'),'url':repo.get('html_url'),'language':repo.get('language'),'languages':[], 'frameworks':[], 'topics':repo.get('topics') or [],'stars':repo.get('stargazers_count',0),'fork':repo.get('fork',False),'pushed_at':repo.get('pushed_at'),'retrieved_at':stamp,'source':'GitHub public repository API','stack_sources':[],'evidence_eligible':not repo.get('fork',False)}
            lang=await client.get(root+'/languages')
            if lang.status_code==200:
                result['language_bytes']=lang.json();result['languages']=list(lang.json());result['stack_sources'].append('repository language byte counts')
            else:
                result['languages']=[repo['language']] if repo.get('language') else [];result['stack_warning']='Full language breakdown unavailable'
            if repo.get('fork'):return result
            # One root listing and at most one bounded dependency file per selected repository.
            listing=await client.get(root+'/contents')
            if listing.status_code==200 and isinstance(listing.json(),list):
                names={f.get('name') for f in listing.json()}
                dependency=next((f for f in ['package.json','requirements.txt','pyproject.toml'] if f in names),None)
                if dependency:
                    content=await client.get(root+'/contents/'+dependency)
                    if content.status_code==200:
                        obj=content.json()
                        if obj.get('encoding')=='base64' and obj.get('size',0)<=100000:
                            source=base64.b64decode(obj.get('content','')).decode('utf-8',errors='replace')
                            if dependency=='package.json':
                                package=json.loads(source);deps={**package.get('dependencies',{}),**package.get('devDependencies',{})};result['frameworks']=list(deps)[:60]
                            elif dependency=='pyproject.toml':
                                import tomllib
                                parsed=tomllib.loads(source);deps=parsed.get('project',{}).get('dependencies',[]);result['frameworks']=[re.split(r'[<>=!~\[; ]',s)[0] for s in deps if isinstance(s,str)][:60]
                            else:
                                result['frameworks']=[re.split(r'[<>=!~\[; ]',line.strip())[0] for line in source.splitlines() if line.strip() and not line.lstrip().startswith(('#','-','http'))][:60]
                            result['stack_sources'].append(dependency+' declared dependencies (not proof of usage)')
            return result
        enriched=await asyncio.gather(*(enrich(repo) for repo in selected),return_exceptions=True)
        output=[]
        for repo,item in zip(selected,enriched):
            if isinstance(item,Exception):warnings.append(f"{repo['name']}: stack details unavailable")
            else:output.append(item)
        enriched_by_url={item['url']:item for item in output}
        output=[enriched_by_url.get(repo.get('html_url')) or {'name':repo['name'],'url':repo.get('html_url'),'description':repo.get('description'),'language':repo.get('language'),'languages':[repo['language']] if repo.get('language') else [],'frameworks':[],'fork':repo.get('fork',False),'evidence_eligible':not repo.get('fork',False),'retrieved_at':stamp,'source':'GitHub public repository metadata','stack_sources':['primary language metadata'],'pushed_at':repo.get('pushed_at')} for repo in repos]
        events=await client.get(f'https://api.github.com/users/{quote(username)}/events/public',params={'per_page':30})
        activity={'available':events.status_code==200,'source':'latest public GitHub events (not total commits)','retrieved_at':stamp,'events':[]}
        if events.status_code==200:
            activity['events']=[{'type':e.get('type'),'repo':(e.get('repo') or {}).get('name'),'created_at':e.get('created_at')} for e in events.json()[:30]]
        else:warnings.append('Recent public activity unavailable')
        return {'username':username,'total_repos':len(repos),'repository_count_scope':'owned public repositories; up to 1000 per refresh','truncated':truncated,'top_repos':output,'activity':activity,'retrieved_at':stamp,'warnings':warnings,'source':'api.github.com','scope':'Public repository list with detailed inspection of five recent repositories. Declared stacks do not prove proficiency.'}

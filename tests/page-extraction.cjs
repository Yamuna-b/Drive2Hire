const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('extension/content-scripts/job-page-extractor.js','utf8');
const url='https://www.linkedin.com/jobs/search-results/?currentJobId=4453416357';
const description='Python and FastAPI required. Responsibilities include building backend services and testing REST APIs.';
function run({consent=true,excluded=false,detail=true,realPolicy=false,policyError=false,domError=false,jobs=null}={}){
 let reads=0,policyUrl;
 const document={
  URL:url,title:'Backend Engineer',body:{innerText:'Location: Chennai\n'+description},
  querySelector(selector){reads++;if(detail&&selector==='.jobs-search__job-details--container')return {...document,innerText:'Location: Chennai\n'+description};if(selector==='h1')return {innerText:'Backend Engineer'};return null;},
  querySelectorAll(selector){reads++;if(domError&&selector==='details:not([open])')throw Error('DOM unavailable');if(selector==='script[type="application/ld+json"]')return [{textContent:JSON.stringify(jobs||{'@type':'JobPosting',title:'Backend Engineer',description,hiringOrganization:{name:'Example'},jobLocation:{address:{addressLocality:'Chennai'}}})}];return [];},
  createElement(){return {set innerHTML(value){this.textContent=value.replace(/<[^>]*>/g,'');},get innerText(){return this.textContent;}};}
 };
 const context=vm.createContext({URL,console:{log(){}},window:{location:{href:url},getSelection:()=>null},document,
  setTimeout:fn=>{fn();return 1;},chrome:{storage:{local:{get:async()=>({analysisConsent:consent,excludedHosts:excluded?['linkedin.com']:[]})}}},
  Drive2HireSitePolicy:{isExcluded:async value=>{if(policyError)throw Error('Policy storage unavailable');policyUrl=value;return excluded;}}
 });
 if(realPolicy)vm.runInContext(fs.readFileSync('extension/shared/site-policy.js','utf8'),context);
 return {result:vm.runInContext(source,context),reads:()=>reads,policyUrl:()=>policyUrl};
}
(async()=>{
 const blocked=run({excluded:true});assert.equal((await blocked.result).ok,false);assert.equal(blocked.policyUrl(),url);assert.equal(blocked.reads(),0,'Excluded pages must not be read');
 const denied=run({consent:false});assert.equal((await denied.result).ok,false);assert.equal(denied.reads(),0,'Consent must precede page reads');
 const listing=await run({detail:false}).result;assert.equal(listing.reason,'not_a_single_job_posting');
 const extracted=await run().result;assert.equal(extracted.ok,true);assert.equal(extracted.payload.location,'Chennai');assert.equal(extracted.payload.company,'Example');assert.equal(extracted.payload.jd,description);
 const real=await run({realPolicy:true}).result;assert.equal(real.ok,true);assert.equal(real.payload.location,'Chennai');
 const realBlocked=run({realPolicy:true,excluded:true});assert.equal((await realBlocked.result).ok,false);assert.equal(realBlocked.reads(),0);
 const policyFailure=await run({policyError:true}).result;assert.equal(policyFailure.reason,'extraction_failed');assert.match(policyFailure.hint,/Policy storage unavailable/);
 const domFailure=await run({domError:true}).result;assert.equal(domFailure.reason,'extraction_failed');assert.match(domFailure.hint,/DOM unavailable/);
 const manifest=JSON.parse(fs.readFileSync('extension/manifest.json','utf8'));assert(!manifest.content_scripts.some(entry=>entry.js.some(file=>file.includes('extractor')||file.includes('page-extract'))),'Job reading must be requested, not run by page-load registration');
 const unrelated=await run({jobs:[{'@type':'JobPosting',url:'https://www.linkedin.com/jobs/view/999/',description:'Unrelated suggestion requires Rust '.repeat(8)}]}).result;assert.equal(unrelated.ok,false,'Explicitly different structured vacancy must not be used');
 const selected=await run({jobs:[{'@type':'JobPosting',url:'https://www.linkedin.com/jobs/view/999/',description:'Suggested Rust position '.repeat(8)},{'@type':'JobPosting',url:'https://www.linkedin.com/jobs/view/4453416357/',title:'Backend Engineer',description}]}).result;assert.equal(selected.payload.jd,description,'Select structured posting by the active job ID, not the first suggestion');
 assert(!source.includes('pageText.slice(marker)'));assert(!source.includes('let best = jd'),'No requirement-based broadening into surrounding page');
 console.log('13 page extraction and selected-job isolation checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});

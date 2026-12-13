// Optional local observation of visible problem pages; never guesses topics or verdicts.
(() => {
 if(window.__drive2hireCodingParserLoaded)return;window.__drive2hireCodingParserLoaded=true;
 let sessionId='',problemKey='',visibleMs=0,lastTick=Date.now(),currentProblem=null,timer;
 function readProblem(){
  const host=location.hostname.replace(/^www\./,'');const path=location.pathname;let platform,selector;
  if(host==='leetcode.com'&&/^\/problems\//.test(path)){platform='leetcode';selector='[data-cy="question-title"], .text-title-large';}
  else if(host==='codeforces.com'&&/^\/(?:problemset\/problem\/|contest\/\d+\/problem\/)/.test(path)){platform='codeforces';selector='.problem-statement .title';}
  else if(/(?:^|\.)geeksforgeeks.org$/.test(host)&&/\/problems\//.test(path)){platform='gfg';selector='.problem-tab__name, [class*="problemTitle"]';}
  else return null;
  const title=document.querySelector(selector)?.textContent?.trim();if(!title)return null;
  const difficultyText=document.querySelector('[class*="text-difficulty-"], [data-difficulty], .difficulty')?.textContent||'';
  const difficulty=difficultyText.match(/\b(Easy|Medium|Hard)\b/i)?.[1]||null;
  const topics=[...new Set(Array.from(document.querySelectorAll('a[href*="/tag/"], .topic-tag, .problem-statement .tag-box')).map(e=>e.textContent.trim()).filter(Boolean))];
  return {platform,problem_id:path,problem_name:title,difficulty,topics,topic:topics[0]||null,url:location.href,source:'visible problem-page DOM; not an accepted-submission record'};
 }
 async function update(){
  const now=Date.now(),delta=Math.min(now-lastTick,5000);lastTick=now;
  if(globalThis.Drive2HireSitePolicy && await Drive2HireSitePolicy.isExcluded(location.href))return;
  const {codingTrackingConsent}=await chrome.storage.local.get('codingTrackingConsent');
  if(codingTrackingConsent!==true||document.visibilityState!=='visible')return;
  const problem=readProblem();if(!problem)return;
  const key=problem.platform+problem.problem_id;if(key!==problemKey){problemKey=key;visibleMs=0;sessionId=crypto.randomUUID();}else visibleMs+=delta;currentProblem=problem;
  chrome.runtime.sendMessage({type:'liveCodingUpdate',payload:{activeProblem:problem,sessionId,visibleSeconds:Math.floor(visibleMs/1000),elapsedMinutes:Math.floor(visibleMs/60000),isAccepted:null,timestamp:now,source:'local visible-page observation'}},()=>void chrome.runtime.lastError);
 }
 const tick=()=>update().catch(error=>{if(/Extension context/.test(error.message)){clearInterval(timer);}});
 timer=setInterval(tick,3000);tick();
 chrome.runtime.onMessage.addListener((message,_sender,respond)=>{if(message?.type==='getCodingSessionState'){respond({ok:true,activeProblem:currentProblem,visibleMilliseconds:visibleMs});return false;}});
})();

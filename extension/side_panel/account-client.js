// Shared account and persistence integration for extension and local workspace.
(() => {
 const BASE=location.protocol.startsWith('http')?location.origin:(globalThis.Drive2HireConfig?.apiBaseUrl||'http://127.0.0.1:8000');
 const allowed=new Set(['userSkills','savedJobs','applications','codingHandles','codingStats','codingSessions','actionPlanTasks','projects','proficiencyAnswers','socraticAnswers','assessmentAnswers','language','candidatePreferences','jobInterviews','githubHandle','githubRepos','githubActivity']);
 let queue=Promise.resolve();
 const reads=new Map();let readRevision=0;
 const quickReads=new Set(['/opportunities/profile','/opportunities/filters','/opportunities/feed','/practice/provider']);
 let demoConnection,checkedDemoAt=0,checkedDemoToken;
 async function backendFetch(url,options){
  try{return await fetch(url,options);}
  catch(error){
   if(error?.name==='AbortError'||error?.name==='TimeoutError')throw Error('The service took too long to respond. Try again.');
   if(error instanceof TypeError||/failed to fetch|networkerror|fetch failed/i.test(error?.message||''))throw Error('Cannot connect to Drive2Hire. Start the local backend, then retry.');
   throw error;
  }
 }

 async function ensureDemoSession(force=false){
   const local=await chrome.storage.local.get(['profile','demoSession','guestSession']);
   const owner=local.profile;
   if(!owner?.signedIn||['google','password'].includes(owner.provider)||owner.google_id)return;
   if(demoConnection)return demoConnection;
   demoConnection=(async()=>{
     const stored=(await chrome.storage.session.get('backendSession')).backendSession;
     let candidate=force?null:(local.demoSession||local.guestSession||stored);
     if(candidate&&owner.id!=='local-demo'&&candidate.user?.id!==owner.id)candidate=null;
     if(candidate?.access_token){
       if(candidate.access_token===checkedDemoToken&&Date.now()-checkedDemoAt<30000)return candidate;
       const response=await backendFetch(BASE+'/account/state',{headers:{Authorization:'Bearer '+candidate.access_token},signal:AbortSignal.timeout(5000)});
       if(response.status===401)candidate=null;
       else if(!response.ok)throw Error('Demo backend is unavailable. Please retry.');
     }
     if(!candidate?.access_token){
       const response=await backendFetch(BASE+'/auth/demo',{method:'POST',signal:AbortSignal.timeout(10000)});
       if(!response.ok)throw Error('Cannot connect the demo workspace. Check that the backend is running.');
       candidate=await response.json();
     }
     const current=await chrome.storage.local.get(null);
     if(current.profile?.id!==owner.id||current.profile?.provider!==owner.provider)throw Error('Workspace changed. Please retry in your current workspace.');
     if(!candidate.access_token||!candidate.user?.id)throw Error('The demo backend returned an invalid session.');
     await chrome.storage.session.set({backendSession:candidate});
     if(current.profile.id!==candidate.user.id||current.demoSession?.access_token!==candidate.access_token){
       const fields=Object.fromEntries(Object.entries(current).filter(([key])=>!['profile','accountData','guestSession','demoSession','backendSession','demoData'].includes(key)));
       const accountData=current.accountData||{};
       if(owner.id)accountData['account:'+owner.id]={...(accountData['account:'+owner.id]||{}),...fields};
       accountData['account:'+candidate.user.id]=fields;
       await chrome.storage.local.set({accountData,demoSession:candidate,guestSession:candidate,profile:{...candidate.user,provider:'demo',signedIn:true}});
     }
     checkedDemoAt=Date.now();checkedDemoToken=candidate.access_token;return candidate;
   })().finally(()=>demoConnection=null);
   return demoConnection;
 }
 async function api(path,options={},retried=false) {
   // A rejected initial connection must not poison every subsequent retry.
   if(Drive2Hire.localReady)await Drive2Hire.localReady;
   const ready=await globalThis.Drive2Hire?.ensureDemoSession?.();
   let {backendSession}=await chrome.storage.session.get('backendSession');
   if(ready?.access_token)backendSession=ready;
   if(!backendSession){const {guestSession}=await chrome.storage.local.get('guestSession');backendSession=guestSession;if(guestSession)await chrome.storage.session.set({backendSession:guestSession});}
   const headers={...(options.body instanceof FormData?{}:{'Content-Type':'application/json'}),...(backendSession?.access_token?{Authorization:`Bearer ${backendSession.access_token}`} : {}),...options.headers};
   if(ready?.access_token)headers.Authorization='Bearer '+ready.access_token;
   const cacheable=(!options.method||options.method.toUpperCase()==='GET')&&quickReads.has(path);
   const owner=(await chrome.storage.local.get('profile')).profile;
   const cacheKey=String(owner?.id||'anonymous')+':'+String(backendSession?.access_token||'')+':'+path;
   if(cacheable){const saved=reads.get(cacheKey);if(saved&&Date.now()-saved.at<15000)return saved.value;}
   else if(options.method&&options.method.toUpperCase()!=='GET'){reads.clear();readRevision++;}
   const revision=readRevision;
   const response=await backendFetch(BASE+path,{...options,signal:options.signal||AbortSignal.timeout(20000),headers});
   if(response.status===401&&!retried&&ready){const renewed=await Drive2Hire.ensureDemoSession(true);return api(path,{...options,headers:{...options.headers,Authorization:'Bearer '+renewed.access_token}},true);}
   if(!response.ok){let detail;try{detail=(await response.json()).detail;}catch{}throw new Error(typeof detail==='string'?detail:`Request failed (${response.status})`);}
   const result=await response.json();
   if(cacheable&&revision===readRevision){reads.set(cacheKey,{at:Date.now(),value:result});if(reads.size>30)reads.delete(reads.keys().next().value);}
   return result;
 }
 async function patch(values,options={}) {
   const {profile,accountData={}}=await chrome.storage.local.get(['profile','accountData']);
   if(profile?.id)accountData['account:'+profile.id]={...(accountData['account:'+profile.id]||{}),...values};
   await chrome.storage.local.set({...values,accountData});
   const syncing=syncPatch(values);
   if(!options.background)return syncing;
 }
 function syncPatch(values) {
   const filtered=Object.fromEntries(Object.entries(values).filter(([k])=>allowed.has(k)));
   if(!Object.keys(filtered).length)return Promise.resolve();
   const owner=Promise.all([chrome.storage.session.get('backendSession'),chrome.storage.local.get(['guestSession','profile'])]);
   queue=queue.catch(()=>{}).then(async()=>{
     const [session,local]=await owner;const token=(session.backendSession||local.guestSession)?.access_token;
     const current=await chrome.storage.local.get('profile');
     if(!token||current.profile?.id!==local.profile?.id||current.profile?.email!==local.profile?.email)return;
     const result=await api('/account/state',{method:'PUT',headers:{Authorization:'Bearer '+token},body:JSON.stringify({patch:filtered})});
     const status=document.getElementById('sync-status');if(status)status.textContent='Saved to your account';return result;
   }).catch(error=>{const status=document.getElementById('sync-status');if(status)status.textContent=`Saved on this device. Account sync: ${error.message}`;});
   return queue;
 }
 async function hydrate() {
   try {const owner=(await chrome.storage.local.get('profile')).profile;if(!owner?.signedIn)return;const {backendSession}=await chrome.storage.session.get('backendSession');const {guestSession}=await chrome.storage.local.get('guestSession');const token=(backendSession||guestSession)?.access_token;if(!token)return;const result=await api('/account/state',{headers:{Authorization:'Bearer '+token}});const {profile,accountData={}}=await chrome.storage.local.get(['profile','accountData']);if(profile?.id!==owner.id||profile?.email!==owner.email)return;
     if(profile?.id){accountData['account:'+profile.id]={...(accountData['account:'+profile.id]||{}),...result.state};await chrome.storage.local.set({...result.state,accountData});}
   } catch(error){console.info('Account restore:',error.message);}
 }
 globalThis.Drive2Hire={api,patch,syncPatch,hydrate,ensureDemoSession};
 document.addEventListener('DOMContentLoaded',hydrate);
 chrome.storage.onChanged.addListener((changes,area)=>{if(area==='local' && changes.profile)hydrate();});
})();

// Immediate local entry; backend connection is optional and happens afterwards.
(() => {
 let pending;
 Drive2Hire.enterDemo=()=>pending||(pending=enter().finally(()=>pending=null));
 // Publish readiness before DOM listeners can render a transient signed-out view.
 if(globalThis.Drive2HireConfig?.reviewMode){
  Drive2Hire.localReady=(async()=>{const {profile}=await chrome.storage.local.get('profile');if(!profile?.signedIn)await Drive2Hire.enterDemo();})();
 }
 document.addEventListener('DOMContentLoaded',async()=>{
  if(globalThis.Drive2HireConfig?.reviewMode){
   Drive2Hire.reviewReady=Drive2Hire.localReady.then(()=>Drive2Hire.ensureDemoSession());
   Drive2Hire.reviewReady.catch(error=>{console.info('Demo connection:',error.message);});
  }
  const {profile,automaticJobReadingVersion}=await chrome.storage.local.get(['profile','automaticJobReadingVersion']);
  if(profile?.signedIn&&automaticJobReadingVersion!==1){await Drive2Hire.patch({analysisConsent:true,automaticJobReadingVersion:1},{background:true});Drive2Hire.autoAnalyseJobPage?.();}
 });
 async function enter(){
  const prior=await chrome.storage.local.get(null),accountData=prior.accountData||{};
  if(prior.profile?.id)accountData['account:'+prior.profile.id]=Object.fromEntries(Object.entries(prior).filter(([key])=>!['accountData','profile','guestSession','demoSession','demoData','backendSession'].includes(key)));
  const saved=prior.demoSession;const restored=prior.demoData||(saved?accountData['account:'+saved.user.id]:{})||{};
  await chrome.storage.session.clear();await chrome.storage.local.clear();
  await chrome.storage.local.set({...restored,accountData,...(prior.installationMeta?{installationMeta:prior.installationMeta}:{}),...(prior.excludedHosts?{excludedHosts:prior.excludedHosts}:{}),...(prior.language?{language:prior.language}:{}),...(saved?{demoSession:saved,guestSession:saved}:{}),profile:{...(saved?.user||{id:'local-demo',name:'Local Demo',email:'local-demo@guest.invalid',provider:'demo'}),signedIn:true},analysisConsent:true,automaticJobReadingVersion:1});
  if(saved)await chrome.storage.session.set({backendSession:saved});
  document.getElementById('tab-home')?.click();
  // Render Home without waiting for backend readiness, OAuth or a network response.
  Drive2Hire.ensureDemoSession().catch(()=>{});
 }
})();

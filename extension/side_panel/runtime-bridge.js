// A standalone local workspace uses the same UI as the extension.
// Only the Chrome extension can read another tab; this is a settings/dashboard preview.
if (!globalThis.chrome?.storage) {
  globalThis.DRIVE2HIRE_WEB = true;
  const changed = [];
  const messageListeners = [];
  const area = (name, backing) => ({
    async get(keys) {
      const data=JSON.parse(backing.getItem(`drive2hire.${name}`)||'{}');
      if(keys===null)return data;
      return Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(k=>[k,data[k]]));
    },
    async set(values) {
      const data=JSON.parse(backing.getItem(`drive2hire.${name}`)||'{}');
      backing.setItem(`drive2hire.${name}`,JSON.stringify({...data,...values}));
      queueMicrotask(()=>changed.forEach(fn=>fn(values,name)));
    },
    async remove(keys) {
      const data=JSON.parse(backing.getItem(`drive2hire.${name}`)||'{}');
      (Array.isArray(keys)?keys:[keys]).forEach(k=>delete data[k]);
      backing.setItem(`drive2hire.${name}`,JSON.stringify(data));
      queueMicrotask(()=>changed.forEach(fn=>fn({},name)));
    },
    async clear(){backing.removeItem(`drive2hire.${name}`);queueMicrotask(()=>changed.forEach(fn=>fn({},name)));}
  });
  let generation=0;
  globalThis.chrome={
    storage:{local:area('local',localStorage),session:area('session',sessionStorage),onChanged:{addListener:fn=>changed.push(fn)}},
    tabs:{query:async()=>[{id:1,url:location.href}],create:async({url})=>window.open(url,'_blank','noopener')},
    identity:{clearAllCachedAuthTokens:async()=>{}},
    runtime:{lastError:null,onMessage:{addListener:fn=>messageListeners.push(fn)},sendMessage(message,done){
      (async()=>{
        if(message.type==='googleSignIn')throw new Error('Google browser sign-in is available in the Chrome extension. Use a guest profile here.');
        if(message.type==='getCompanyContext')return {ok:false};
        if(message.type==='prepareJobContext'||message.type==='analyseCurrentTab')throw new Error('Open this job in Chrome and use the installed Drive2Hire side panel. The local preview cannot read Chrome tabs.');
        return {ok:false,error:'This action requires the Chrome extension.'};
      })().then(done).catch(error=>done?.({ok:false,error:error.message}));
    }}
  };
}

if (globalThis.DRIVE2HIRE_WEB) chrome.storage.session.remove(['manualJobInputs','liveAnalysis','liveJobData','liveAnalysedAt']);

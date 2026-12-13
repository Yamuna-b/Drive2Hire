const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
function storage(initial = {}) {
  let data = { ...initial };
  return { get: async keys => keys === null ? {...data} : Object.fromEntries((Array.isArray(keys) ? keys : [keys]).map(k => [k,data[k]])),
    set: async values => Object.assign(data, values), remove: async keys => (Array.isArray(keys) ? keys : [keys]).forEach(k => delete data[k]), clear: async () => {data={};} };
}
const events={};
const event = name => ({addListener: fn => {events[name]=fn;}});
const local=storage({profile:{email:'old@example.invalid',signedIn:true},analysisConsent:true,installationMeta:{tourSeenAt:'test-install'}});
const session=storage({liveAnalysis:{old:true}});
let analyseCalls=0;
const context=vm.createContext({console,URL,URLSearchParams,AbortController,AbortSignal,setTimeout,clearTimeout,
  chrome:{storage:{local,session},tabs:{onActivated:event('activate'),onUpdated:event('update'),get:async id=>({id,url:'https://example.invalid/jobs/1'}),query:async()=>[{id:1}]},
    runtime:{onInstalled:event('install'),onMessage:event('message'),sendMessage:(_,cb)=>cb?.()},
    sidePanel:{setPanelBehavior:async()=>{}}, identity:{getRedirectURL:()=> 'https://example.chromiumapp.org/google',launchWebAuthFlow:async()=> 'https://example.chromiumapp.org/google?state=fixture-state&code=fixture-code'}},
  fetch:async url=>{
    if(url.endsWith('/job/analyse'))analyseCalls++;
    const data=url.endsWith('/auth/google/start') ? {state:'fixture-state',authorization_url:'https://accounts.google.com/example'} : url.endsWith('/auth/google') ? {access_token:'backend-token',user:{id:42,name:'New User',email:'new@example.invalid',google_id:'new'}} : {status:'ok'};
    return {ok:true,status:200,json:async()=>data};
  }
});
vm.runInContext(fs.readFileSync('extension/background/service-worker.js','utf8'),context);
(async()=>{
  await vm.runInContext('completeGoogleSignIn()',context);
  assert.equal((await session.get('backendSession')).backendSession.access_token,'backend-token');
  assert.equal((await local.get('profile')).profile.id,42);
  assert.equal((await local.get('installationMeta')).installationMeta.tourSeenAt,'test-install','Account switching must not repeat the install tour');
  context.chrome.identity.launchWebAuthFlow=async()=> 'https://example.chromiumapp.org/google?state=wrong-state&code=fixture-code';
  await assert.rejects(vm.runInContext('completeGoogleSignIn()',context),/did not match/);
  let injected;
  context.chrome.scripting={executeScript:async options=>{injected=options;return [{result:{ok:true,payload:{jd:'Python required'}}}];}};
  assert.equal((await vm.runInContext('extractFromTab(1)',context)).ok,true);
  assert.equal(injected.world,'ISOLATED');
  assert.equal(injected.files.at(-1),'content-scripts/job-page-extractor.js');
  events.activate({tabId:2});
  await new Promise(resolve=>setTimeout(resolve,25));
  assert.equal(analyseCalls,0,'Tab changes must not trigger an API analysis');
  assert.equal((await session.get('liveAnalysis')).liveAnalysis,undefined);
  await local.set({analysisConsent:false});
  await assert.rejects(vm.runInContext('handleJobData({jd:"Python"})',context),/privacy controls/);
  await local.set({analysisConsent:true,useLLM:true});
  let requestBody;
  context.fetch=async(url,options)=>{if(url.endsWith('/job/analyse'))requestBody=JSON.parse(options.body);return {ok:true,json:async()=>({title:'Ready result'})};};
  context.chrome.scripting.executeScript=async()=>{throw Error('Prepared job must not be extracted twice');};
  const first=await vm.runInContext('preparedJobs.set(1,{url:"https://example.invalid/jobs/1",at:Date.now(),payload:{jd:"Python required",source:"https://example.invalid/jobs/1"}});analyseTabIdInternal(1,{}, {},"English",true)',context);
  assert.equal(first.ok,true,first.error);
  const initial=first.analysis;
  assert.equal(requestBody.use_llm,false,'The initial result must not wait for the model');
  assert.equal(initial.update_pending,true);
  const refined=await context.refineCurrentJob({analysisId:initial.analysis_id,tabId:1,expectedPageUrl:'https://example.invalid/jobs/1'});
  assert.equal(refined.ok,true);assert.equal(requestBody.use_llm,true);
  assert.equal((await session.get('liveAnalysis')).liveAnalysis.update_pending,false);
  let startRequest,finishRequest;
  const started=new Promise(resolve=>startRequest=resolve);
  context.fetch=async(url)=>{
    if(url.endsWith('/job/analyse')){startRequest();return new Promise(resolve=>{finishRequest=()=>resolve({ok:true,json:async()=>({title:'Obsolete result'})});});}
    return {ok:true,json:async()=>({status:'ok'})};
  };
  const late=context.refineCurrentJob({analysisId:initial.analysis_id,tabId:1,expectedPageUrl:'https://example.invalid/jobs/1'});
  await started;await session.set({liveAnalysis:{analysis_id:'newer-job',title:'Keep this result'}});finishRequest();
  assert.equal((await late).superseded,true);
  assert.equal((await session.get('liveAnalysis')).liveAnalysis.title,'Keep this result');
  context.fetch=async()=>{throw Error('Provider unavailable');};
  const failedUpdate=await context.refineCurrentJob({analysisId:'newer-job',tabId:1,expectedPageUrl:'https://example.invalid/jobs/1'});
  assert.equal(failedUpdate.update_failed,true);
  assert.equal((await session.get('liveAnalysis')).liveAnalysis.title,'Keep this result');
  assert.equal((await session.get('liveAnalysis')).liveAnalysis.update_pending,false);
  console.log('12 extension behaviour checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});

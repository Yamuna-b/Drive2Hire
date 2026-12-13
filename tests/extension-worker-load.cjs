const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const path=require('node:path'),assert=require('node:assert/strict');
(async()=>{
 const root=path.resolve('extension');
 const manifest=require(path.join(root,'manifest.json'));
 const context=await chromium.launchPersistentContext('',{
  headless:true,...(process.env.CHROMIUM_EXECUTABLE_PATH?{executablePath:process.env.CHROMIUM_EXECUTABLE_PATH}:{}),
  ignoreDefaultArgs:['--disable-extensions'],
  args:[`--disable-extensions-except=${root}`,`--load-extension=${root}`]
 });
 try{
  const worker=context.serviceWorkers()[0]||await context.waitForEvent('serviceworker',{timeout:20000});
  const result=await worker.evaluate(()=>({version:chrome.runtime.getManifest().version,config:Drive2HireConfig.apiBaseUrl,policy:typeof Drive2HireSitePolicy.isExcluded}));
  assert.equal(result.version,manifest.version);assert.equal(result.policy,'function');assert.equal(result.config,'http://127.0.0.1:8000');
  assert(worker.url().endsWith('/background/worker-entry.js'),'Chrome must register the new self-contained worker URL');
  console.log('Source extension loaded in isolated Chromium: service worker registered; config and site-policy imports succeeded; version '+result.version);
 }finally{await context.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

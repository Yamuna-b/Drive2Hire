// Isolated Chromium regression: no real accounts, employer pages or personal data.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
(async()=>{
 const launchOptions={headless:true,...(process.env.CHROMIUM_EXECUTABLE_PATH?{executablePath:process.env.CHROMIUM_EXECUTABLE_PATH}:{})};
 const browser=await chromium.launch(launchOptions);
 const screenshotDir=path.resolve('tmp','startup-browser');fs.mkdirSync(screenshotDir,{recursive:true});
 try{
  const page=await browser.newPage({viewport:{width:440,height:850}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));let allowAuth=false,authCalls=0,requirements=0;
  await page.addInitScript(()=>{
   const listeners=[],local={},session={};
   const area=(name,store)=>({get:async keys=>keys===null?{...store}:Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(k=>[k,store[k]])),set:async values=>{const changes={};for(const [k,v] of Object.entries(values)){if(JSON.stringify(store[k])===JSON.stringify(v))continue;changes[k]={oldValue:store[k],newValue:v};store[k]=v;}if(Object.keys(changes).length)queueMicrotask(()=>listeners.forEach(f=>f(changes,name)));},clear:async()=>{for(const k of Object.keys(store))delete store[k];},remove:async keys=>{for(const k of (Array.isArray(keys)?keys:[keys]))delete store[k];}});
   window.chrome={storage:{local:area('local',local),session:area('session',session),onChanged:{addListener:f=>listeners.push(f)}},tabs:{query:async()=>[{id:1,url:'https://example.invalid/jobs/one',status:'complete'}]},runtime:{onMessage:{addListener(){}},sendMessage:(message,done)=>done({ok:true,tabId:1,page_url:'https://example.invalid/jobs/one',payload:{title:'Fixture developer',jd:'Python required'}})}};
  });
  await page.route('**/*',async route=>{
   const u=new URL(route.request().url()),json=(data,status=200)=>route.fulfill({status,contentType:'application/json',body:JSON.stringify(data)});
   if(u.pathname==='/health')return json({status:'ok',database:'connected'});
   if(u.pathname==='/auth/demo'){authCalls++;return allowAuth?json({access_token:'fixture',user:{id:123,name:'Local Demo',email:'fixture@guest.invalid',provider:'demo'}}):json({detail:'Unavailable fixture'},503);}
   if(u.pathname==='/job/requirements'){requirements++;return json({detail:'Fixture requirements temporarily unavailable'},503);}
   if(!u.pathname.startsWith('/app/')&&!u.pathname.startsWith('/shared/'))return json({state:{},jobs:[],opportunities:[],items:[],applications:[]});
   const relative=decodeURIComponent(u.pathname.slice(u.pathname.startsWith('/shared/')?8:5));
   const file=path.resolve(u.pathname.startsWith('/shared/')?'extension/shared':'extension/side_panel',relative);
   const allowed=path.resolve('extension');assert(file.startsWith(allowed));
   if(!fs.existsSync(file))return route.fulfill({status:404,body:''});
   const ext=path.extname(file),types={'.js':'application/javascript','.css':'text/css','.html':'text/html','.json':'application/json','.png':'image/png'};
   return route.fulfill({contentType:types[ext]||'application/octet-stream',body:fs.readFileSync(file)});
  });
  // URL mirrors the local workspace, but Chrome APIs are isolated fixtures.
  await page.goto('http://127.0.0.1:8000/app/focusbar.html');
  await page.locator('.tour-coach').waitFor({state:'visible'});
  assert(!await page.locator('#content').innerText().then(t=>t.includes('Opening your demo')));
  assert((await page.locator('#content').innerText()).includes('Profile overview'),await page.locator('#content').innerText());
  assert.equal(await page.locator('.tour-coach small').innerText(),'1 / 14');
  await page.clock.install();await page.clock.fastForward(30000);
  assert.equal(await page.locator('.tour-coach small').innerText(),'1 / 14','Tour must never auto-advance');
  await page.clock.resume();
  await page.screenshot({path:path.join(screenshotDir,'startup-manual-tour.png')});
  await page.getByRole('button',{name:'Next',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('.tour-coach small')?.textContent==='2 / 14');
  await page.getByRole('button',{name:'Close',exact:true}).click();
  await page.locator('#tab-job').click();
  await page.waitForFunction(()=>document.querySelector('#content .error'));
  assert(!(await page.locator('#content').innerText()).includes('Reading your current job'));
  await page.screenshot({path:path.join(screenshotDir,'job-recoverable-error.png')});
  const before=authCalls;allowAuth=true;
  await page.getByRole('button',{name:'Analyze this page',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('#content')?.textContent.includes('Fixture requirements temporarily unavailable'));
  assert(authCalls>before,'Retry must reconnect instead of reusing rejected startup promise');assert(requirements>0);
  assert.equal(await page.locator('#backend-status').innerText(),'Backend available');
  assert.deepEqual(errors,[]);
  console.log('Chromium passed: ready Home before onboarding; manual-only tour; visible Job error; successful session retry after startup failure; no page errors.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

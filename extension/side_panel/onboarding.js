// Brief per-opening brand intro and a non-modal, anchored first-install guide.
(() => {
 const make=(tag,value)=>{const e=document.createElement(tag);if(value)e.textContent=value;return e;};
 let finishStartup;
 Drive2Hire.startupReady=new Promise(resolve=>finishStartup=resolve);
 const reduced=()=>globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
 function placement(anchor,card,viewport){
  const gap=12,pad=12,minTop=Math.max(pad,viewport.topInset||pad),width=Math.min(320,viewport.width-2*pad);
  const left=Math.max(pad,Math.min(anchor.left+anchor.width/2-width/2,viewport.width-width-pad));
  const below=anchor.bottom+gap;
  const above=anchor.top-gap-card.height;
  return {left,width,top:below+card.height<=viewport.height-pad?below:above>=minTop?above:Math.max(minTop,viewport.height-card.height-pad)};
 }
 async function startTour(force=false){
  if(globalThis.Drive2HireTourActive)return;
  const {installationMeta={},profile}=await chrome.storage.local.get(['installationMeta','profile']);
  if(!force&&installationMeta.tourSeenAt)return;
  if(globalThis.Drive2HireTourActive)return;
  const signedIn=profile?.signedIn===true;
  const steps=[
   ['Home','#tab-home','Welcome to Drive2Hire','Start here for your profile, saved jobs and next steps.'],
   ['Home',signedIn?'#btn-home-settings':'#btn-google','Your account',signedIn?'Edit your profile here. Your saved skill-check answers stay with your account.':'Continue with your Google account to keep your answers and progress.'],
   ['Settings','#tab-settings','Set up your profile','Resume, coding profiles and preferences are together in Settings.'],
   ...(signedIn?[
    ['Settings','#resume-file','Upload your resume','Choose a file once. Your skills and resume sections are organised automatically.'],
    ['Settings','#github-handle','Connect your projects','Add your GitHub profile to bring in your projects and technologies.'],
    ['Settings','#h-lc','Connect your coding profiles','Add the profiles you use. Your practice activity and progress will appear in Coding.'],
    ['Settings','#interview-language','Choose your language','Read skill-check questions and explanations in the language you prefer. You can also type your own answers.'],
    ['Settings','#review-saved-answers','Your answers are remembered','Review or update saved answers here. You will only be asked new questions for future jobs.'],
    ['Settings','#chk-coding-observation','Track your coding practice','Check this box if you want FocusBar to observe visible coding problem titles, tags and time on page. This does not prove that a problem was solved. You can leave it off.'],
    ['Settings','#chk-consent-job','Allow job-page reading','Turn this on when you want FocusBar to read the job page you are viewing.']
   ]:[]),
   ['Job','#tab-job','Understand a job','Open a job posting in Chrome, then choose Job. See your match, missing skills and a clear preparation plan.'],
   ['Company','#tab-company','Get to know the company','Find company information and available openings for the job you analysed.'],
   ['Coding','#tab-coding','Build your skills','See your activity, practise questions and set small preparation goals.'],
   ['Home','#tab-home','You are ready','Start with your profile, then open a job you are interested in. You can replay this guide from Settings.']
  ];
  globalThis.Drive2HireTourActive=true;
  const card=make('section');card.className='tour-coach';card.style.visibility='hidden';card.setAttribute('role','dialog');card.setAttribute('aria-modal','false');card.setAttribute('aria-labelledby','tour-coach-title');
  const counter=make('small'),title=make('h2');title.id='tour-coach-title';const body=make('p');body.setAttribute('aria-live','polite');
  const actions=make('div');actions.className='tour-actions';
  const back=make('button','Back'),next=make('button','Next'),close=make('button','Close');
  actions.append(back,next,close);card.append(counter,title,body,actions);document.body.append(card);
  let index=0,anchor,closed=false,showRevision=0,resizeObserver,mutationObserver;
  const clearHighlight=()=>{document.querySelectorAll('.tour-anchor').forEach(e=>e.classList.remove('tour-anchor'));};
  const position=()=>{
   if(!anchor?.isConnected){anchor=document.querySelector(steps[index]?.[1])||document.getElementById('tab-'+steps[index]?.[0].toLowerCase());anchor?.classList.add('tour-anchor');}if(!anchor)return;
   const a=anchor.getBoundingClientRect();card.style.width=Math.min(320,innerWidth-24)+'px';card.style.maxHeight=Math.max(100,Math.max(innerHeight-a.bottom-24,a.top-24))+'px';const height=card.getBoundingClientRect().height;
   const point=placement(a,{height},{width:innerWidth,height:innerHeight,topInset:(document.querySelector('nav')?.getBoundingClientRect().bottom||0)+12});
   card.style.width=point.width+'px';card.style.left=point.left+'px';card.style.top=point.top+'px';
  };
  const finish=async()=>{
   if(closed)return;closed=true;clearHighlight();card.remove();resizeObserver?.disconnect();mutationObserver?.disconnect();
   window.removeEventListener('resize',position);document.removeEventListener('scroll',position,true);document.removeEventListener('keydown',key);
   globalThis.Drive2HireTourActive=false;
   await chrome.storage.local.set({installationMeta:{...installationMeta,tourSeenAt:new Date().toISOString()}});
   document.getElementById('tab-home')?.click();
  };
  async function show(){
   if(closed)return;if(index>=steps.length){finish();return;}
   const revision=++showRevision;clearHighlight();
   back.disabled=true;next.disabled=true;
   const [tab,selector,heading,description]=steps[index];
   if(document.querySelector('nav .active')?.dataset.tab!==tab||!document.querySelector(selector)){
    const rendered=new Promise(resolve=>{let timeout;const done=event=>{if(event?.detail?.tab&&event.detail.tab!==tab)return;clearTimeout(timeout);document.removeEventListener('drive2hire:tab-rendered',done);resolve();};document.addEventListener('drive2hire:tab-rendered',done);timeout=setTimeout(done,1200);});
    document.getElementById('tab-'+tab.toLowerCase())?.click();await rendered;
   }
   // Tab supplements may finish after the main view. Wait briefly for the actual control.
   for(let attempt=0;attempt<8&&!document.querySelector(selector);attempt++)await new Promise(r=>setTimeout(r,80));
   if(closed||revision!==showRevision)return;
   anchor=document.querySelector(selector)||document.getElementById('tab-'+tab.toLowerCase());
   counter.textContent=`${index+1} / ${steps.length}`;title.textContent=heading;body.textContent=description;
   back.disabled=index===0;next.disabled=false;next.textContent=index===steps.length-1?'Finish':'Next';
   clearHighlight();anchor?.classList.add('tour-anchor');anchor?.scrollIntoView({block:'nearest',behavior:'instant'});
   position();card.style.visibility='visible';
  }
  const key=event=>{if(event.key==='Escape'){event.preventDefault();finish();}};
  back.onclick=()=>{index=Math.max(0,index-1);show();};next.onclick=()=>{index++;show();};close.onclick=finish;
  window.addEventListener('resize',position);document.addEventListener('scroll',position,true);document.addEventListener('keydown',key);
  if(globalThis.ResizeObserver){resizeObserver=new ResizeObserver(position);resizeObserver.observe(card);}
  if(globalThis.MutationObserver){mutationObserver=new MutationObserver(position);mutationObserver.observe(document.getElementById('content'),{childList:true,subtree:true});}
  await show();
 }
 Drive2Hire.startTour=async()=>{await Drive2Hire.startupReady;return startTour(true);};
 Drive2Hire.tourPlacement=placement;
 document.addEventListener('DOMContentLoaded',()=>{
  const splash=document.getElementById('brand-intro');
  const finish=async()=>{
   await Drive2Hire.localReady;await Drive2Hire.initialViewReady;
   splash?.classList.add('leaving');
   setTimeout(()=>{splash?.remove();finishStartup();startTour().catch(console.error);},reduced()?0:180);
  };
  setTimeout(finish,reduced()?200:850);
 });
})();

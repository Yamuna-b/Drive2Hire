// First-install tour and a job-specific interview shared by every Analyze button.
(() => {
 let currentLanguage='English';
 const tr=value=>globalThis.Drive2HireInterviewMessages?.[currentLanguage]?.[value]||value;
 const text=(tag,value)=>{const e=document.createElement(tag);e.textContent=tr(value);if(globalThis.Drive2HireInterviewMessages?.Tamil?.[value])e.dataset.i18n=value;return e;};
 const refreshLabels=d=>d.querySelectorAll('[data-i18n]').forEach(e=>{if(e.firstChild?.nodeType===3)e.firstChild.nodeValue=tr(e.dataset.i18n);});
 const send=message=>new Promise((resolve,reject)=>chrome.runtime.sendMessage(message,r=>{if(!r?.ok)reject(Error(r?.error||chrome.runtime.lastError?.message||'Extension request failed'));else resolve(r);}));
 let pending=false;
 function dialog(title){const d=document.createElement('dialog');d.className='drive-dialog';if(globalThis.Drive2HireGuidedChat){d.classList.add('chat-drawer');const header=document.createElement('header');header.className='chat-dialog-header';const logo=document.createElement('img');logo.src='brand/mascot.png';logo.alt='';const names=document.createElement('div');names.append(text('h2','Drive2Hire Assistant'),text('small',title));header.append(logo,names);d.append(header);}else d.append(text('h2',title));document.body.append(d);return d;}
 async function interview(context,skills,options={}){
  const data=await chrome.storage.local.get(['candidatePreferences','language','useLLM','jobInterviews']);currentLanguage=data.language||'English';let first=!data.candidatePreferences?.completedAt;
  const initial=await Drive2Hire.api('/practice/interview/start',{method:'POST',body:JSON.stringify({skills,language:currentLanguage,review:options.review===true})});
  first=first&&!initial.preferences?.completedAt;
  const savedExperience=Object.fromEntries(Object.entries(initial.experience||{}).filter(([name])=>skills.some(s=>s.toLowerCase()===name.toLowerCase())));
  const roleRequirement=context.experienceRequirement;
  const roleKey=((context.payload.title||'Current role')+'|'+(roleRequirement?.text||'')).toLowerCase();
  const savedRole=data.candidatePreferences?.roleExperience?.[roleKey];
  if(!first&&!options.review&&initial.questions.length===0&&!roleRequirement){
    const assessment=await Drive2Hire.api('/practice/interview/grade',{method:'POST',body:JSON.stringify({attempt_id:initial.attempt_id,answers:{}})});
    const answers={'Experience example':initial.example||'','Assessment reference':assessment.attempt_id};for(const r of assessment.results||[])if(r.other_answer)answers[r.skill+': '+(r.question||'Your answer')]=r.other_answer;return {answers,experience:savedExperience,language:currentLanguage,jobKey:context.page_url};
  }
  const opener=document.activeElement;
  const d=dialog(options.review?'Your saved answers':'Your skill check');
  d.append(text('p',`${context.payload.title||'Current job'} — ${context.payload.company||'company not stated'}.`));
  let roleYears=null;
  if(roleRequirement){
    const prompt=text('div',roleRequirement.text);prompt.className='card';
    const label=text('label','How many years of experience do you have relevant to this requirement?');
    roleYears=document.createElement('input');roleYears.type='number';roleYears.min='0';roleYears.max='60';roleYears.step='0.1';roleYears.required=true;roleYears.value=savedRole?String(savedRole.years):'';
    label.append(roleYears);prompt.append(label,text('p','Enter 0 if you have no relevant work experience. Count internships only when relevant; do not count course duration as work experience. This is your declaration, not verified employment.'));d.append(prompt);
  }
  const fields={};const input=(label,key,value='',multi=false)=>{const l=text('label',label);const field=document.createElement(multi?'textarea':'input');field.value=value;field.maxLength=3000;if(multi)field.rows=3;l.append(field);d.append(l);fields[key]=field;};
  if(first){const profileBox=document.createElement('details');profileBox.className='interview-details';profileBox.append(text('summary','Your profile'));input('Target roles (optional)','roles');input('Background (optional)','background','',true);input('Main goal (optional)','goals','',true);profileBox.append(fields.roles.parentElement,fields.background.parentElement,fields.goals.parentElement);d.append(profileBox);}
  const languageLabel=text('label','Language');const language=document.createElement('select');['English','Tamil','Hindi','Telugu','Bengali'].forEach(v=>{const o=text('option',v);o.value=v;language.append(o);});language.value=data.language||'English';languageLabel.append(language);d.append(languageLabel);
  const experienceDetails=document.createElement('details');experienceDetails.className='interview-details';experienceDetails.append(text('summary','Add skill experience (optional)'));d.append(experienceDetails);
  const structured={};const evidence=await chrome.storage.local.get('githubRepos');
  for(const skill of skills){
    const group=document.createElement('fieldset');group.append(text('legend',skill));
    const years=document.createElement('input');years.type='number';years.min='0';years.max='60';years.step='0.5';years.value=String(savedExperience[skill]?.years||0);const yl=text('label','Years used');yl.append(years);
    const confidence=document.createElement('select');for(const value of ['Not stated','Not used','Learning','Comfortable','Strong']){const option=text('option',value);option.value=value;confidence.append(option);}confidence.value=savedExperience[skill]?.confidence||'Not stated';const cl=text('label','Confidence');cl.append(confidence);
    const projects=document.createElement('div');projects.className='project-choices';const choices=[];
    const savedProjects=savedExperience[skill]?.repositories|| (savedExperience[skill]?.repository?[savedExperience[skill].repository]:[]);
    const projectsToShow=[...(evidence.githubRepos||[])];for(const url of savedProjects)if(!projectsToShow.some(p=>p.url===url))projectsToShow.push({name:url.split('/').filter(Boolean).slice(-1)[0],url});
    for(const project of projectsToShow){const choice=document.createElement('input');choice.type='checkbox';choice.value=project.url;choice.checked=savedProjects.includes(project.url);const pl=text('label',project.name+(project.fork?' (fork)':''));pl.prepend(choice);projects.append(pl);choices.push(choice);}
    if(!choices.length)projects.append(text('small','Connect GitHub in Settings to choose projects.'));
    const pl=text('div','GitHub projects');pl.append(projects);group.append(yl,cl,pl);experienceDetails.append(group);structured[skill]={years,confidence,choices};
  }
  const questionArea=document.createElement('div');d.append(questionArea);let questions=[];
  const provider=text('small','');
  let attemptId=null;let questionRevision=0;let draftSelections={};let draftOther={};let customFields={};let exampleInput;let draftExample=initial.example||'';let initialQuestions=initial;let stopVoice=()=>{};let chat=null;let chatFooter=null;
  d.addEventListener('close',()=>stopVoice());
  async function loadQuestions(){const revision=++questionRevision;currentLanguage=language.value;refreshLabels(d);stopVoice();for(const select of questionArea.querySelectorAll('select[data-question-id]'))draftSelections[select.dataset.questionId]=select.value;for(const [id,field] of Object.entries(customFields))draftOther[id]=field.value;draftExample=exampleInput?.value??draftExample;proceed.disabled=true;chat?.destroy();questionArea.replaceChildren();provider.textContent=tr('Loading assessment…');try{
    const out=initialQuestions||await Drive2Hire.api('/practice/interview/start',{method:'POST',body:JSON.stringify({skills,language:language.value,attempt_id:attemptId,review:options.review===true})});initialQuestions=null;if(revision!==questionRevision)return;attemptId=out.attempt_id;questions=out.questions;
    provider.textContent=`${questions.length} ${tr('Technical questions')} · ${out.language||language.value}`;
    customFields={};
    questions.forEach((q,index)=>{const group=document.createElement('fieldset');group.append(text('legend',`${index+1}. ${q.skill}: ${q.question}`));const select=document.createElement('select');select.dataset.questionId=q.id;const placeholder=text('option','Choose an answer');placeholder.value='';select.append(placeholder);[...q.options,"I don’t know yet",'Other answer'].forEach((option,i)=>{const o=text('option',option);o.value=i===q.options.length?'-1':i===q.options.length+1?'-2':String(i);select.append(o);});select.value=draftSelections[q.id]??(out.saved_answers?.[q.id]?.answer==null||out.saved_answers[q.id]?.answer===-3?'':String(out.saved_answers[q.id].answer));group.append(select);const ownLabel=text('label','Or write your answer (optional)');ownLabel.className='other-answer';const own=document.createElement('textarea');own.rows=2;own.maxLength=3000;own.value=draftOther[q.id]??out.saved_answers?.[q.id]?.other_answer??'';ownLabel.append(own);group.append(ownLabel);customFields[q.id]=own;questionArea.append(group);});
    const label=text('label','Experience example (optional)');const answer=document.createElement('textarea');answer.rows=2;answer.maxLength=3000;answer.value=draftExample;exampleInput=answer;label.append(answer);if(!globalThis.Drive2HireGuidedChat)questionArea.append(label);
    const voiceBox=document.createElement('div');if(globalThis.Drive2HireGuidedChat&&chatFooter)chatFooter.append(voiceBox);else questionArea.append(voiceBox);
    const reviewVoice=reviewing=>{stopVoice();voiceBox.replaceChildren();if(globalThis.Drive2HireGuidedChat){Promise.resolve().then(()=>{if(!reviewing&&chat?.composer&&globalThis.Drive2HireVoice)stopVoice=Drive2HireVoice.mount({container:voiceBox,answer:chat.composer,status,language:()=>language.value,tr});});}else if(reviewing&&globalThis.Drive2HireVoice)stopVoice=Drive2HireVoice.mount({container:voiceBox,answer,status,language:()=>language.value,tr});};
    if(globalThis.Drive2HireGuidedChat)chat=Drive2HireGuidedChat.mount({area:questionArea,questions,submit:proceed,status,language:language.value,startIndex:chat?.position()||0,onReviewChange:reviewVoice,composerHost:chatFooter});else reviewVoice(true);
    proceed.disabled=false;
   }catch(error){provider.textContent=error.message;status.textContent=tr('Could not load the assessment. Please retry.');}
  }
  language.addEventListener('change',()=>{Drive2Hire.patch({language:language.value},{background:true});loadQuestions();});
  const status=text('p','');status.setAttribute('aria-live','polite');d.append(status);
  const cancel=text('button','Cancel');const proceed=text('button','Analyse job');d.append(cancel,proceed);const header=d.querySelector('header');if(header){cancel.textContent='×';delete cancel.dataset.i18n;cancel.className='chat-close';cancel.setAttribute('aria-label',tr('Cancel'));header.append(cancel);const body=document.createElement('div');body.className='chat-dialog-body';chatFooter=document.createElement('div');chatFooter.className='chat-dialog-footer';for(const child of Array.from(d.children))if(child!==header&&child!==status&&child!==proceed)body.append(child);chatFooter.append(status,proceed);d.append(body,chatFooter);}if(globalThis.Drive2HireGuidedChat&&typeof d.show==='function')d.show();else d.showModal();loadQuestions();
  return new Promise(resolve=>{
   let done=false;const finish=value=>{if(done)return;done=true;d.close();d.remove();if(opener?.isConnected!==false)opener?.focus?.({preventScroll:true});resolve(value);};cancel.onclick=()=>finish(null);d.addEventListener('cancel',event=>{event.preventDefault();finish(null);});d.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();finish(null);}});
   proceed.onclick=async()=>{if(roleYears&&(!roleYears.value.trim()||!roleYears.checkValidity())){status.textContent='Enter your relevant experience between 0 and 60 years.';roleYears.focus();return;}if(chat&&!chat.isReview()){chat.review();return;}if(Object.values(structured).some(v=>!v.years.checkValidity())){status.textContent=tr('Enter experience between 0 and 60 years.');return;}const selections=[...questionArea.querySelectorAll('select[data-question-id]')];if(selections.some(v=>!v.value&&!customFields[v.dataset.questionId]?.value.trim() || v.value==='-2'&&!customFields[v.dataset.questionId]?.value.trim())){status.textContent=tr('Choose an option or type your own answer.');return;}const answers={'Experience example':exampleInput?.value.trim()||''};if(roleYears)answers['Relevant experience years']=roleYears.value;
    proceed.disabled=true;cancel.disabled=true;try{const experience=Object.fromEntries(Object.entries(structured).map(([skill,v])=>[skill,{years:Number(v.years.value),confidence:v.confidence.value,repositories:v.choices.filter(c=>c.checked).map(c=>c.value),repository:v.choices.find(c=>c.checked)?.value||''}]));const assessment=await Drive2Hire.api('/practice/interview/grade',{method:'POST',body:JSON.stringify({attempt_id:attemptId,answers:Object.fromEntries(selections.map(v=>[v.dataset.questionId,v.value===''?-2:Number(v.value)])),other_answers:Object.fromEntries(Object.entries(customFields).map(([id,field])=>[id,field.value.trim()])),experience,example:answers['Experience example'],preferences:first?{roles:fields.roles.value.trim()||'Exploring roles',background:fields.background.value,goals:fields.goals.value}:{}})});answers['Assessment reference']=assessment.attempt_id;for(const r of assessment.results||[])if(r.other_answer)answers[r.skill+': '+(r.question||'Your answer')]=r.other_answer;const key=context.page_url||context.payload.page_url||context.payload.title||'pasted job';const prior=data.jobInterviews||{};const record={assessment,experience,title:context.payload.title||'',company:context.payload.company||'',answers,language:language.value,answeredAt:new Date().toISOString(),skills};const entries=Object.entries({...prior,[key]:record}).slice(-30);const patch={jobInterviews:Object.fromEntries(entries),socraticAnswers:answers,language:language.value};if(first)patch.candidatePreferences={roles:fields.roles.value.trim()||'Exploring roles',background:fields.background.value,goals:fields.goals.value,completedAt:new Date().toISOString()};if(roleYears)patch.candidatePreferences={...(data.candidatePreferences||{}),...(patch.candidatePreferences||{}),roleExperience:{...(data.candidatePreferences?.roleExperience||{}),[roleKey]:{years:Number(roleYears.value),scope:roleRequirement.text,updatedAt:new Date().toISOString()}}};await Drive2Hire.patch(patch,{background:true});
      finish({answers,experience,language:language.value,jobKey:key});
    }catch(e){status.textContent=e.message;proceed.disabled=false;cancel.disabled=false;}
   };
  });
 }
 Drive2Hire.reviewSavedInterview=async()=>{const out=await Drive2Hire.api('/practice/interview/memory');if(!out.skills.length)return {empty:true};return interview({payload:{title:'Your saved answers',company:''},page_url:'account-review'},out.skills,{review:true});};
 Drive2Hire.startSkillCheck=(skills,context={payload:{title:'Practice skill check',company:''},page_url:'practice-skill-check'},options={})=>interview(context,skills,options);
 Drive2Hire.refreshEvidence=async(options={})=>{
  const data=await chrome.storage.local.get(['githubHandle','codingHandles','githubActivity','codingSyncedAt']);const tasks=[];const warnings=[];
  if(data.githubHandle&&(!options.maxAgeMs||Date.now()-Date.parse(data.githubActivity?.retrieved_at||0)>options.maxAgeMs||!data.githubActivity?.retrieved_at))tasks.push((async()=>{try{const r=await Drive2Hire.api('/github/repos/'+encodeURIComponent(data.githubHandle),{signal:AbortSignal.timeout(30000)});if(r.error)throw Error(r.error);await Drive2Hire.patch({githubRepos:r.top_repos||[],githubActivity:r.activity||{},githubSyncStatus:{ok:true,at:r.retrieved_at}});}catch(e){await Drive2Hire.patch({githubRepos:[],githubActivity:{},githubSyncStatus:{ok:false,error:e.message,at:new Date().toISOString()}});warnings.push('GitHub unavailable; previous evidence excluded.');}})());
  if(Object.values(data.codingHandles||{}).some(Boolean)&&(!options.maxAgeMs||Date.now()-(data.codingSyncedAt||0)>options.maxAgeMs))tasks.push((async()=>{try{const r=await Drive2Hire.api('/progress/sync',{method:'POST',body:JSON.stringify({handles:data.codingHandles}),signal:AbortSignal.timeout(60000)});await Drive2Hire.patch({codingStats:r.stats||{},codingSyncedAt:Date.now()});if(!r.ok)warnings.push('Some coding platforms are unavailable.');}catch(e){await Drive2Hire.patch({codingStats:{},codingSyncedAt:Date.now()});warnings.push('Coding sources unavailable; previous evidence excluded.');}})());
  await Promise.all(tasks);const status=document.getElementById('sync-status');if(status)status.textContent=warnings.join(' ')||(tasks.length?'Connected evidence refreshed from public sources.':'No public profiles connected; analysis uses your available local evidence.');return warnings;
 };
 async function prefetchCompany(context){
  const p=context.payload;if(!p.company)return;
  const cacheKey=JSON.stringify([p.company,p.title||'',context.page_url||p.source||'']);
  const value=await Drive2Hire.api('/company/from-page',{method:'POST',body:JSON.stringify({company_name:p.company,job_title:p.title,jd:p.jd||'',about_company:p.about_company||'',company_followers:p.company_followers||'',page_url:context.page_url||p.source||'',page_salary:p.salary||''}),signal:AbortSignal.timeout(35000)});
  const stored=await chrome.storage.session.get('prefetchedCompanies');
  const records={...(stored.prefetchedCompanies||{}),[cacheKey]:value};
  await chrome.storage.session.set({prefetchedCompanies:Object.fromEntries(Object.entries(records).slice(-4))});
  document.dispatchEvent?.(new CustomEvent('drive2hire:company-prefetched',{detail:{cacheKey}}));
 }
 Drive2Hire.analyseWithInterview=async(message,callback)=>{
  if(pending){callback?.({ok:false,error:'An analysis interview is already open.'});return;}pending=true;
  Drive2Hire.jobAnalysisError=null;
  try{
   const context=await send({type:'prepareJobContext',tabId:message.tabId});
   const evidenceTask=Drive2Hire.refreshEvidence({maxAgeMs:120000}).catch(()=>[]);
   prefetchCompany(context).catch(()=>{});
   const out=await Drive2Hire.api('/job/requirements',{method:'POST',body:JSON.stringify({jd:context.payload.jd||'',page_skills:context.payload.page_skills||[]})});
   if(message.automatic && document.querySelector('nav .active')?.dataset.tab!=='Job'){callback?.({ok:false,error:'Automatic analysis cancelled because you changed tabs.'});return;}
   const taxonomyTask=Drive2Hire.api('/taxonomy/resolve',{method:'POST',body:JSON.stringify({skills:(out.skills||[]).slice(0,40)})}).catch(()=>null);
   context.experienceRequirement=out.experience_requirement;
   const result=await interview(context,out.skills||[]);
   if(!result){callback?.({ok:false,error:'Analysis cancelled. Your previous result is unchanged.'});return;}
   document.dispatchEvent?.(new CustomEvent('drive2hire:analysis-started',{detail:{title:context.payload.title,company:context.payload.company}}));
   const response=await send({...message,tabId:context.tabId,expectedPageUrl:context.page_url,interviewAnswers:result.answers,skillExperience:result.experience,interviewLanguage:result.language,fastAnalysis:true});
   callback?.(response);
   if(response.analysis?.analysis_id && ['location','work_mode','experience_text','employment_type'].some(key=>!response.analysis[key])){
     const currentId=response.analysis.analysis_id;
     Drive2Hire.api('/job/details',{method:'POST',body:JSON.stringify({page_url:context.page_url||context.payload.source||'',company:response.analysis.company||'',title:response.analysis.title||''}),signal:AbortSignal.timeout(15000)}).then(async details=>{
       if(!Object.keys(details.facts||{}).length)return;
       const stored=await chrome.storage.session.get('liveAnalysis');if(stored.liveAnalysis?.analysis_id!==currentId)return;
       const update={...stored.liveAnalysis};
       for(const [key,value] of Object.entries(details.facts)){const field=key==='experience'?'experience_text':key;if(!update[field]&&value)update[field]=value;}
       update.detail_source=details.source_url;await chrome.storage.session.set({liveAnalysis:update});
     }).catch(()=>{});
   }
   if(response.analysis?.analysis_id)Promise.all([evidenceTask,taxonomyTask]).then(()=>send({type:'refineCurrentJob',tabId:context.tabId,expectedPageUrl:context.page_url,analysisId:response.analysis.analysis_id})).catch(()=>{});
  }catch(e){Drive2Hire.jobAnalysisError=e.message;callback?.({ok:false,error:e.message});}finally{pending=false;}
 };
 const automaticAttempts=new Set();
 Drive2Hire.autoAnalyseJobPage=async()=>{
  if(globalThis.Drive2HireTourActive||globalThis.DRIVE2HIRE_WEB||pending||document.querySelector('dialog[open]')||document.querySelector('nav .active')?.dataset.tab!=='Job')return;
  const local=await chrome.storage.local.get(['profile','analysisConsent']);if(!local.profile?.signedIn||local.analysisConsent!==true)return;
  const [tab]=await chrome.tabs.query({active:true,lastFocusedWindow:true});if(!tab?.id||!/^https?:/i.test(tab.url||''))return;
  await chrome.storage.session.set({linkedTabId:tab.id});
  if(tab.status && tab.status!=='complete')return;
  const key=tab.id+'|'+tab.url;const {liveAnalysis}=await chrome.storage.session.get('liveAnalysis');if(liveAnalysis||automaticAttempts.has(key))return;
  automaticAttempts.add(key);
  Drive2Hire.analyseWithInterview({type:'analyseCurrentTab',tabId:tab.id,automatic:true},response=>{
    // Keep failures idle until an explicit retry or a different page, instead
    // of starting another interview on every storage-driven re-render.
    if(document.querySelector('nav .active')?.dataset.tab!=='Job'){automaticAttempts.delete(key);return;}
    if(response.ok){document.getElementById('tab-job')?.click();return;}
    Drive2Hire.jobAnalysisError=response.error;
    document.getElementById('tab-job')?.click();
  });
 };
 document.addEventListener('drive2hire:tab-rendered',event=>{if(event.detail.tab==='Job')Drive2Hire.autoAnalyseJobPage().catch(console.error);});
})();

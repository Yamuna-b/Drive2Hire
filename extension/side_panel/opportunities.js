// Live opportunities and reviewed application preparation on Home.
(() => {
 const el=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
 const button=(parent,text,action)=>{const b=el('button',text);b.className='btn';b.onclick=action;parent.append(b);return b;};
 function field(parent,label,value='',type='input'){const l=el('label',label),i=el(type);i.value=value;i.maxLength=type==='textarea'?2000:300;l.append(i);parent.append(l);return i;}
 document.addEventListener('drive2hire:tab-rendered',async event=>{
  if(event.detail.tab==='Settings'){
   const root=document.getElementById('content');if(root.querySelector('#job-discovery-filters'))return;
   const box=el('section');box.id='job-discovery-filters';box.className='card';box.append(el('h3','Job preferences'));root.prepend(box);
   const notice=el('p');notice.setAttribute('role','status');box.append(notice);
   try{const {filters:f}=await Drive2Hire.api('/opportunities/filters');if(!box.isConnected)return;
    function checklist(title,values,saved){
     const selected=new Set(String(saved||'').split(',').map(v=>v.trim()).filter(Boolean));
     const details=el('details');details.className='job-filter-checklist';const summary=el('summary');details.append(summary);
     const search=el('input');search.type='search';search.placeholder='Search '+title.toLowerCase();search.setAttribute('aria-label',search.placeholder);details.append(search);
     const options=el('div');options.className='job-filter-options';details.append(options);const inputs=[];
     const update=()=>{summary.textContent=title+': '+(selected.size?[...selected].join(', '):'Any');};
     for(const value of [...new Set([...values,...selected])]){const label=el('label'),input=el('input');input.type='checkbox';input.checked=selected.has(value);input.onchange=()=>{input.checked?selected.add(value):selected.delete(value);update();};label.append(input,document.createTextNode(value));options.append(label);inputs.push({value,label});}
     search.oninput=()=>inputs.forEach(item=>item.label.hidden=!item.value.toLowerCase().includes(search.value.toLowerCase()));
     button(details,'Clear selection',()=>{selected.clear();options.querySelectorAll('input').forEach(i=>i.checked=false);update();});box.append(details);update();return {get value(){return [...selected].join(', ');}};
    }
    const roles=checklist('Target roles',['Software Engineer','Frontend Developer','Backend Developer','Full Stack Developer','Python Developer','Java Developer','Web Developer','Mobile App Developer','Data Analyst','Data Scientist','Machine Learning Engineer','AI Engineer','Cloud Engineer','DevOps Engineer','QA / Test Engineer','Cybersecurity Analyst','UI / UX Designer','Database Engineer'],f.roles);
    const location=checklist('Location',['Bengaluru','Chennai','Hyderabad','Pune','Mumbai','Delhi NCR','Noida','Gurugram','Kolkata','Ahmedabad','Coimbatore','Kochi','Thiruvananthapuram','Madurai','Mysuru','Mangaluru','Bhubaneswar','Indore','Chandigarh','Remote'],f.location);
    const select=(label,key,items)=>{const l=el('label',label),input=el('select');for(const [value,text] of items){const o=el('option',text);o.value=value;o.selected=String(f[key]??'')===value;input.append(o);}l.append(input);box.append(l);return input;};
    const type=select('Job type','job_type',[['','Any'],['internship','Internship'],['full-time','Full-time'],['part-time','Part-time'],['contract','Contract']]);
    const experience=select('Experience level','experience',[['','Student-friendly'],['entry','Entry / new graduate'],['junior','Junior'],['mid','Mid-level'],['senior','Senior']]);
    const mode=select('Work mode','work_mode',[['','Any'],['remote','Remote'],['hybrid','Hybrid'],['on-site','On-site']]);
    const refresh=select('Update jobs every','refresh_minutes',[['30','30 minutes'],['60','1 hour']]);
    button(box,'Save job preferences',async()=>{try{await Drive2Hire.api('/opportunities/filters',{method:'PUT',body:JSON.stringify({roles:roles.value,location:location.value,job_type:type.value,experience:experience.value,work_mode:mode.value,refresh_minutes:Number(refresh.value)})});notice.textContent='Saved. Your Home jobs will use these preferences.';}catch(e){notice.textContent=e.message;}});
   }catch(e){notice.textContent=e.message;}return;
  }
  if(event.detail.tab!=='Home')return;
  const data=await chrome.storage.local.get(['profile','userSkills','candidatePreferences']);if(!data.profile?.signedIn||document.querySelector('nav .active')?.dataset.tab!=='Home')return;
  const root=document.getElementById('content');if(root.querySelector('#opportunity-workspace'))return;
  const wrap=el('section');wrap.id='opportunity-workspace';(root.querySelector('h2')||root.firstChild).after(wrap);
  const setup=el('details');setup.className='card';setup.append(el('summary','Your application profile'));wrap.append(setup);const status=el('p');status.setAttribute('role','status');wrap.append(status);
  const selectedJobs=new Set();
  // Start independent reads together instead of serial round trips before the feed.
  const firstFeed=Drive2Hire.api('/opportunities/feed').then(value=>({value}),error=>({error}));
  let initialFeed=true;
  const [filtersResult,profileResult]=await Promise.allSettled([Drive2Hire.api('/opportunities/filters'),Drive2Hire.api('/opportunities/profile')]);
  let refreshMinutes=filtersResult.status==='fulfilled'?(filtersResult.value.filters.refresh_minutes||30):30;
  let master=profileResult.status==='fulfilled'?(profileResult.value.profile||{}):{};
  if(!wrap.isConnected)return;setup.open=false;
  const name=field(setup,'Name',master.name||data.profile.name),education=field(setup,'Education',master.education||'','textarea'),skills=field(setup,'Skills (comma separated)',(master.skills||(data.userSkills||[]).map(s=>typeof s==='string'?s:s.name||s.skill_name).filter(Boolean)).join(', '),'textarea'),projects=field(setup,'Confirmed project descriptions (one per line)',(master.projects||[]).join('\n'),'textarea'),roles=field(setup,'Target roles',master.roles||data.candidatePreferences?.roles||''),location=field(setup,'Preferred location',master.location||''),availability=field(setup,'Availability',master.availability||'');
  const contactEmail=field(setup,'Application contact email',master.contact_email||((data.profile.email||'').endsWith('@guest.invalid')?'':data.profile.email||''));contactEmail.type='email';
  const firstName=field(setup,'First name for applications',master.first_name||''),lastName=field(setup,'Last name for applications',master.last_name||''),phone=field(setup,'Phone (optional)',master.phone||'');phone.type='tel';
  const confirm=el('label','I confirm these facts are accurate.'),confirmed=el('input');confirmed.type='checkbox';confirm.prepend(confirmed);setup.append(confirm);
  button(setup,'Save confirmed profile',async()=>{try{await Drive2Hire.api('/opportunities/profile',{method:'PUT',body:JSON.stringify({name:name.value,education:education.value,skills:skills.value.split(',').map(s=>s.trim()).filter(Boolean),projects:projects.value.split('\n').map(s=>s.trim()).filter(Boolean),roles:roles.value,location:location.value,availability:availability.value,contact_email:contactEmail.value.trim(),first_name:firstName.value.trim(),last_name:lastName.value.trim(),phone:phone.value.trim(),confirmed:confirmed.checked})});status.textContent='Profile saved. These facts will be reused.';setup.open=false;await loadFeed();}catch(e){status.textContent=e.message;}});
  const discovery=el('section');discovery.className='card';discovery.append(el('h3','Jobs for you'));const results=el('div');results.append(el('p','Finding jobs for you…'));discovery.append(results);wrap.prepend(discovery);
  const batchPrepare=button(discovery,'Prepare selected jobs',async()=>{if(!selectedJobs.size){status.textContent='Select the jobs you want to prepare.';return;}batchPrepare.disabled=true;try{const out=await Drive2Hire.api('/opportunities/prepare-batch',{method:'POST',body:JSON.stringify({job_keys:[...selectedJobs].slice(0,20)})});await loadQueue();const errors=out.results.filter(r=>!r.ok);status.textContent=out.prepared+' applications prepared.'+(errors.length?' '+errors.map(r=>r.detail).join(' '):' Review the materials below.');selectedJobs.clear();await loadFeed();}catch(e){status.textContent=e.message;}finally{batchPrepare.disabled=false;}});
  async function loadFeed(){
   try{let out;if(initialFeed){initialFeed=false;const response=await firstFeed;if(response.error)throw response.error;out=response.value;}else out=await Drive2Hire.api('/opportunities/feed');if(!wrap.isConnected)return;results.replaceChildren();
    if(!out.jobs.length&&!data.userSkills?.length&&!master.skills?.length){results.append(el('p','Add your resume or skills in Settings to find relevant jobs.'));return;}
    for(const job of out.jobs){const card=el('article');card.className='card';card.append(el('h4',job.title),el('p',job.company+' · '+job.location),el('p',job.category.replaceAll('_',' ')));
     const choice=el('label','Select this job'),chosen=el('input');chosen.type='checkbox';chosen.disabled=job.stale;chosen.checked=selectedJobs.has(job.key);chosen.onchange=()=>{if(chosen.checked){if(selectedJobs.size>=20){chosen.checked=false;status.textContent='Choose up to 20 jobs at a time.';return;}selectedJobs.add(job.key);}else selectedJobs.delete(job.key);};choice.prepend(chosen);card.prepend(choice);
     for(const reason of job.reasons)card.append(el('p',reason));
     const details=el('details');details.append(el('summary','Details'));for(const item of job.uncertainties)details.append(el('p',item));details.append(el('p','Discovered: '+new Date(job.first_seen_at).toLocaleString()),el('p','Last checked: '+new Date(job.last_checked_at).toLocaleString()));const link=el('a','View employer listing');link.href=job.url;link.target='_blank';link.rel='noopener noreferrer';details.append(link);card.append(details);
     if(job.stale)card.append(el('p','Awaiting a fresh source check.'));
     const prepare=button(card,'Auto apply',async()=>{prepare.disabled=true;try{await Drive2Hire.api('/opportunities/prepare',{method:'POST',body:JSON.stringify({job_key:job.key})});await loadQueue();queue.scrollIntoView({behavior:'smooth',block:'start'});status.textContent='Review your prepared application below. Confirm before sending to the employer.';}catch(e){status.textContent=e.message;}finally{prepare.disabled=job.stale;}});prepare.disabled=job.stale;
     for(const [label,action] of [[job.saved?'Saved':'Save','saved'],['Not interested','dismissed']])button(card,label,async()=>{try{await Drive2Hire.api('/opportunities/feed/'+encodeURIComponent(job.key)+'/decision',{method:'PUT',body:JSON.stringify({action})});await loadFeed();}catch(e){status.textContent=e.message;}});results.append(card);
    }
    if(!out.jobs.length)results.append(el('p',out.configured_sources?'No relevant opportunities yet. We will show them after successful source refreshes.':'Opportunity discovery is awaiting developer source setup. Your profile and application queue are available.'));
   }catch(e){status.textContent=e.message;}
  }
  button(discovery,'Refresh opportunities',loadFeed);
  const queue=el('section');queue.className='card';queue.append(el('h3','Prepared for employer applications'));const list=el('div');queue.append(list);wrap.append(queue);let selections={};let documentUrls=[];let previewCleanups=[];
  async function loadQueue(){const out=await Drive2Hire.api('/opportunities/queue');previewCleanups.forEach(cleanup=>cleanup?.());previewCleanups=[];documentUrls.forEach(url=>URL.revokeObjectURL(url));documentUrls=[];list.replaceChildren();selections={};for(const item of out.applications.filter(item=>item.packet.job.mode!=='demo'&&item.packet.job.source!=='demo')){const article=el('article');article.className='card';const job=item.packet.job;article.append(el('h4',job.title+' · '+job.company),el('p',item.status.replaceAll('_',' ')),el('p',item.packet.eligibility));for(const missing of item.packet.missing||[])article.append(el('p','Needed: '+missing));const details=el('details');details.append(el('summary','Review application'));for(const [label,value] of Object.entries({Destination:item.packet.destination,Resume:item.packet.resume.filename,...item.packet.answers})){const p=el('p'),b=el('strong',label+': ');p.append(b,document.createTextNode(value));details.append(p);}if(item.packet.resume_changes&&item.packet.resume.origin!=='user_upload')details.append(el('p','Prepared from your confirmed profile. No qualifications added. Your original upload is unchanged.'));details.append(el('pre',item.packet.resume.content));if(item.packet.resume.preview_truncated)details.append(el('p','Preview shortened. Open the downloaded resume to review the complete document.'));const download=el('a','Download prepared resume');download.href=URL.createObjectURL(new Blob([item.packet.resume.bytes_base64?Uint8Array.from(atob(item.packet.resume.bytes_base64),c=>c.charCodeAt(0)):item.packet.resume.content],{type:item.packet.resume.mime_type||'text/plain'}));documentUrls.push(download.href);download.download=item.packet.resume.filename;details.append(download);article.append(details);
   const previewHost=el('section');details.append(previewHost);let previewShown=false;button(details,'Preview / print resume',()=>{if(previewShown)return;previewShown=true;previewCleanups.push(Drive2HireResumePreview.mount(previewHost,item.packet.resume));});
   if(['needs_input','ready_for_review','approved','handoff_opened','failed'].includes(item.status)){
    const editor=el('section');details.append(editor);let opened=false;
    button(details,'Choose resume skills and projects',async()=>{if(opened)return;opened=true;try{const profile=await Drive2Hire.api('/opportunities/profile');if(!profile.profile?.confirmed)throw Error('Confirm your profile first.');opened=true;const master=profile.profile;editor.append(el('h4','Skills'));const skillChoices=[];for(const value of master.skills||[]){const label=el('label',value),input=el('input');input.type='checkbox';input.checked=(item.packet.resume_selection?.skills||master.skills).includes(value);label.prepend(input);editor.append(label);skillChoices.push({input,value});}editor.append(el('h4','Projects'));const projectChoices=[];(master.projects||[]).forEach((value,index)=>{const label=el('label',value),input=el('input');input.type='checkbox';input.checked=(item.packet.resume_selection?.project_indices||master.projects.map((_,i)=>i)).includes(index);label.prepend(input);editor.append(label);projectChoices.push({input,index});});button(editor,'Prepare selected content',async()=>{try{await Drive2Hire.api('/opportunities/queue/'+item.id+'/resume/selection',{method:'PUT',body:JSON.stringify({profile_hash:profile.profile_hash,skills:skillChoices.filter(c=>c.input.checked).map(c=>c.value),project_indices:projectChoices.filter(c=>c.input.checked).map(c=>c.index)})});await loadQueue();status.textContent='Resume updated using confirmed facts. Review again before confirming.';}catch(e){status.textContent=e.message;}});}catch(e){opened=false;status.textContent=e.message;}});
    const uploadLabel=el('label','Use your own resume'),upload=el('input');upload.type='file';upload.accept='.pdf,.docx,.txt';uploadLabel.append(upload);details.append(uploadLabel);
    upload.onchange=async()=>{const file=upload.files?.[0];if(!file)return;if(file.size>2*1024*1024){status.textContent='Choose a resume no larger than 2 MiB.';upload.value='';return;}upload.disabled=true;try{const form=new FormData();form.append('file',file);await Drive2Hire.api('/opportunities/queue/'+item.id+'/resume',{method:'PUT',body:form});await loadQueue();status.textContent='Your resume is attached. Review it again before confirming.';}catch(e){status.textContent=e.message;upload.disabled=false;}};
    if(item.packet.resume.origin==='user_upload')details.append(el('p','Your uploaded resume is selected. Its claims have not been independently verified.'));
    if(item.packet.generated_resume&&['user_upload','confirmed_selection'].includes(item.packet.resume.origin))button(details,'Restore original prepared resume',async()=>{try{await Drive2Hire.api('/opportunities/queue/'+item.id+'/resume/generated',{method:'POST'});await loadQueue();status.textContent='Prepared resume selected. Review again before confirming.';}catch(e){status.textContent=e.message;}});
   }
   if(['ready_for_review','approved'].includes(item.status)){const label=el('label','I reviewed this exact application'),check=el('input');check.type='checkbox';check.onchange=()=>{if(check.checked)selections[item.id]=item.content_hash;else delete selections[item.id];};label.prepend(check);article.append(label);}
   if(['needs_input','ready_for_review','approved','handoff_opened','failed'].includes(item.status)){const value=field(details,'Availability answer',item.packet.answers.availability);button(details,'Update answer',async()=>{try{await Drive2Hire.api('/opportunities/queue/'+item.id,{method:'PUT',body:JSON.stringify({availability:value.value})});await loadQueue();status.textContent='Updated. Review again before approval.';}catch(e){status.textContent=e.message;}});}
   if(job.mode!=='demo'){
    const link=el('a','View employer application');link.href=job.url;link.target='_blank';link.rel='noopener noreferrer';article.append(link);
    if(['approved','handoff_opened'].includes(item.status))button(article,'Open reviewed application',async()=>{try{const out=await Drive2Hire.api('/opportunities/queue/'+item.id+'/handoff',{method:'POST',body:JSON.stringify({content_hash:item.content_hash})});await chrome.tabs.create({url:out.url});await loadQueue();status.textContent='Employer application opened. Submit there, then report the outcome below.';}catch(e){status.textContent=e.message;}});
    if(['handoff_opened','outcome_unknown'].includes(item.status)){
     article.append(el('p','What happened on the employer website?'));
     for(const [outcome,label] of [['submitted','I submitted on the employer website'],['not_submitted','I did not submit'],['unknown','I am not sure']])button(article,label,async()=>{try{await Drive2Hire.api('/opportunities/queue/'+item.id+'/outcome',{method:'POST',body:JSON.stringify({outcome})});await loadQueue();status.textContent='Your reported outcome was saved. Employer receipt has not been independently verified.';}catch(e){status.textContent=e.message;}});
    }
   }
   if(job.source==='greenhouse'&&!['submitted','submitting','outcome_unknown','user_reported_submitted'].includes(item.status)){
    button(details,'Load authorized employer form',async()=>{try{await Drive2Hire.api('/opportunities/queue/'+item.id+'/greenhouse/form',{method:'POST'});await loadQueue();status.textContent='Employer questions loaded. Review every required answer.';}catch(e){status.textContent=e.message;}});
    const form=item.packet.employer_form;
    if(form){
     details.append(el('h4','Employer application'),el('p','Submission destination: '+form.endpoint));
     for(const notice of form.notices||[])if(notice)details.append(el('p',notice));
     for(const blocked of form.blocked||[])details.append(el('p','Complete on employer website: '+blocked));
     const inputs=[];
     for(const group of form.groups){
      const usable=group.fields.filter(f=>f.name!=='resume'&&f.name!=='resume_text');
      if(!usable.length)continue;
      for(const f of usable){
       const label=el('label',group.label+(group.required?' *':''));let input;
       if(f.type.startsWith('multi_value')){input=el('select');input.multiple=f.type==='multi_value_multi_select';if(!input.multiple){const blank=el('option','Choose an answer');blank.value='';input.append(blank);}for(const v of f.values||[]){const option=el('option',v.label);option.value=String(v.value);const saved=item.packet.employer_answers?.[f.name];option.selected=Array.isArray(saved)?saved.map(String).includes(String(v.value)):String(saved??'')===String(v.value);input.append(option);}}
       else{input=el(f.type==='textarea'?'textarea':'input');input.value=item.packet.employer_answers?.[f.name]||'';input.maxLength=5000;}
       label.append(input);details.append(label);inputs.push({input,field:f});
      }
     }
     button(details,'Save employer answers',async()=>{const answers={};for(const {input,field:f} of inputs){const value=input.multiple?[...input.selectedOptions].map(o=>o.value):input.value;if(value!==''&&(!Array.isArray(value)||value.length))answers[f.name]=value;}try{await Drive2Hire.api('/opportunities/queue/'+item.id+'/greenhouse/answers',{method:'PUT',body:JSON.stringify({answers})});await loadQueue();status.textContent='Answers saved. Review and confirm this application again.';}catch(e){status.textContent=e.message;}});
     if(item.status==='approved'&&!form.blocked?.length)button(article,'Submit approved application',async()=>{try{status.textContent='Sending your approved application…';const result=await Drive2Hire.api('/opportunities/queue/'+item.id+'/greenhouse/submit',{method:'POST',signal:AbortSignal.timeout(60000),body:JSON.stringify({content_hash:item.content_hash})});await loadQueue();status.textContent=result.status==='submitted'?'Greenhouse accepted your application.':result.status==='failed'?'The employer API rejected this request. Review before trying again.':'Submission outcome is uncertain. Do not resubmit until confirmed.';}catch(e){status.textContent=e.message+' Refresh the queue to check the outcome before retrying.';}});
    }
   }
   if(item.confirmation){const c=item.confirmation;article.append(el('p',c.kind==='greenhouse_api_acknowledgment'?'Accepted by Greenhouse API':c.kind==='user_reported'?'Outcome reported by you; employer receipt unverified':c.kind==='manual_handoff'?'Employer page opened; application not yet confirmed':c.kind==='provider_rejection'?'Employer API rejected request':c.kind==='unknown'?'Outcome uncertain; do not resend blindly':c.receiver||'Confirmation recorded'));if(c.provider_request_id)article.append(el('p','Provider request: '+c.provider_request_id));}list.append(article);
  }if(!out.applications.some(item=>item.packet.job.mode!=='demo'&&item.packet.job.source!=='demo'))list.append(el('p','Confirm your profile, then prepare a shortlist.'));}
  button(queue,'Confirm reviewed materials',async()=>{try{await Drive2Hire.api('/opportunities/approve',{method:'POST',body:JSON.stringify({applications:selections})});await loadQueue();status.textContent='Materials approved. Choose supported submission or continue on the employer website.';}catch(e){status.textContent=e.message;}});
  button(queue,'Refresh queue',()=>loadQueue().catch(e=>status.textContent=e.message));await Promise.all([loadFeed(),loadQueue().catch(e=>{if(wrap.isConnected)status.textContent=e.message;})]);
  const refreshTimer=setInterval(()=>{if(!wrap.isConnected){clearInterval(refreshTimer);previewCleanups.forEach(cleanup=>cleanup?.());documentUrls.forEach(url=>URL.revokeObjectURL(url));return;}loadFeed();},refreshMinutes*60000);
 });
})();

// In-extension support-style assistant. It routes to real features, not generated answers.
(() => {
 const el=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node;};
 const skillAliases={python:'Python',sql:'SQL',react:'React',javascript:'JavaScript',js:'JavaScript',java:'Java',docker:'Docker',git:'Git',typescript:'TypeScript',html:'HTML',css:'CSS'};
 function intent(value){const input=value.trim().toLowerCase();if(skillAliases[input])return {action:'skill',skill:skillAliases[input]};if(/\b(job|analyse|analyze|match)\b/.test(input))return {action:'job'};if(/\b(resume|profile|github|connect|upload|language)\b/.test(input))return {action:'profiles'};if(/\b(skill|assessment|practice|learn|coding)\b/.test(input))return {action:'skills'};if(/\b(help|start|next|hello|hi)\b/.test(input))return {action:'help'};return {action:'unknown'};}
 const COPY={
  English:['Placement assistant','Hi there 👋','What would you like to work on today?','Analyse this job','Check my skills','Connect my profiles','What should I do next?','Write your message…','Send message','Close chat','Open Drive2Hire Assistant','Choose a reply below, or write a message.','Which skill would you like to check?','I can help with job analysis, skill checks and profile setup. Choose an option below.'],
  Tamil:['வேலைவாய்ப்பு உதவியாளர்','வணக்கம் 👋','இன்று எதில் உதவி வேண்டும்?','இந்த வேலையைப் பகுப்பாய்வு செய்','என் திறன்களைச் சரிபார்','என் சுயவிவரங்களை இணை','அடுத்து என்ன செய்வது?','உங்கள் செய்தியை எழுதுங்கள்…','செய்தி அனுப்பு','அரட்டையை மூடு','Drive2Hire உதவியாளரைத் திற','கீழே தேர்ந்தெடுக்கவும் அல்லது செய்தி எழுதவும்.','எந்தத் திறனைச் சரிபார்க்க விரும்புகிறீர்கள்?','வேலைப் பகுப்பாய்வு, திறன் மதிப்பீடு மற்றும் சுயவிவர அமைப்பில் உதவ முடியும்.'],
  Hindi:['प्लेसमेंट सहायक','नमस्ते 👋','आज आप किस पर काम करना चाहेंगे?','इस नौकरी का विश्लेषण','मेरे कौशल जाँचें','मेरी प्रोफ़ाइल जोड़ें','आगे क्या करूँ?','अपना संदेश लिखें…','संदेश भेजें','चैट बंद करें','Drive2Hire सहायक खोलें','नीचे उत्तर चुनें या संदेश लिखें।','कौन सा कौशल जाँचना चाहेंगे?','मैं नौकरी विश्लेषण, कौशल जाँच और प्रोफ़ाइल सेटअप में मदद कर सकता हूँ।'],
  Telugu:['ప్లేస్‌మెంట్ సహాయకుడు','నమస్కారం 👋','ఈ రోజు దేనిపై పని చేయాలనుకుంటున్నారు?','ఈ ఉద్యోగాన్ని విశ్లేషించండి','నా నైపుణ్యాలు చూడండి','నా ప్రొఫైల్‌లను కలపండి','తర్వాత ఏమి చేయాలి?','మీ సందేశం రాయండి…','సందేశం పంపండి','చాట్ మూసివేయండి','Drive2Hire సహాయకుడిని తెరవండి','కింద సమాధానం ఎంచుకోండి లేదా సందేశం రాయండి.','ఏ నైపుణ్యాన్ని తనిఖీ చేయాలనుకుంటున్నారు?','ఉద్యోగ విశ్లేషణ, నైపుణ్య తనిఖీ మరియు ప్రొఫైల్ సెటప్‌లో సహాయపడగలను.'],
  Bengali:['প্লেসমেন্ট সহায়ক','নমস্কার 👋','আজ কোন বিষয়ে কাজ করতে চান?','এই চাকরি বিশ্লেষণ করুন','আমার দক্ষতা যাচাই','আমার প্রোফাইল যুক্ত করুন','এরপর কী করব?','আপনার বার্তা লিখুন…','বার্তা পাঠান','চ্যাট বন্ধ করুন','Drive2Hire সহায়ক খুলুন','নিচে উত্তর বেছে নিন অথবা বার্তা লিখুন।','কোন দক্ষতা যাচাই করতে চান?','চাকরি বিশ্লেষণ, দক্ষতা যাচাই এবং প্রোফাইল সেটআপে সাহায্য করতে পারি।']
 };
 globalThis.Drive2HireAssistant={intent};
 document.addEventListener('DOMContentLoaded',async()=>{
  const {language='English'}=await chrome.storage.local.get('language');const copy=COPY[language]||COPY.English;
  const launcher=el('button');launcher.type='button';launcher.className='assistant-launcher';launcher.setAttribute('aria-label',copy[10]);launcher.setAttribute('aria-expanded','false');launcher.setAttribute('aria-controls','drive2hire-assistant');const icon=el('img');icon.src='brand/mascot.png';icon.alt='';launcher.append(icon);
  const panel=el('section');panel.id='drive2hire-assistant';panel.className='assistant-panel';panel.hidden=true;panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','false');panel.setAttribute('aria-label','Drive2Hire Assistant');
  const header=el('header');header.className='assistant-header';const avatar=el('img');avatar.src='brand/mascot.png';avatar.alt='';const names=el('div');names.append(el('h2','Drive2Hire'),el('p',copy[0]));const close=el('button','⌄');close.type='button';close.setAttribute('aria-label',copy[9]);header.append(avatar,names,close);
  const thread=el('div');thread.className='assistant-messages';thread.setAttribute('role','log');thread.setAttribute('aria-live','polite');thread.setAttribute('aria-relevant','additions');
  const form=el('form');form.className='assistant-composer';const input=el('input');input.type='text';input.maxLength=500;input.placeholder=copy[7];input.setAttribute('aria-label',copy[7]);const send=el('button','➤');send.type='submit';send.setAttribute('aria-label',copy[8]);form.append(input,send);panel.append(header,thread,form);document.body.append(panel,launcher);
  let busy=false;
  function message(text,student=false){const row=el('div');row.className='assistant-message'+(student?' is-student':'');row.append(el('p',text));thread.append(row);thread.scrollTop=thread.scrollHeight;}
  function quick(items){const choices=el('div');choices.className='assistant-quick-replies';for(const [label,action] of items){const button=el('button',label);button.type='button';button.onclick=()=>run(action,label);choices.append(button);}thread.append(choices);thread.scrollTop=thread.scrollHeight;}
  const menu=()=>quick([[copy[3],{action:'job'}],[copy[4],{action:'skills'}],[copy[5],{action:'profiles'}],[copy[6],{action:'help'}]]);
  function open(){panel.hidden=false;launcher.hidden=true;launcher.setAttribute('aria-expanded','true');input.focus();}
  function minimize(){panel.hidden=true;launcher.hidden=false;launcher.setAttribute('aria-expanded','false');launcher.focus();}
  launcher.onclick=()=>{const existing=document.querySelector('dialog.chat-drawer[open]');if(existing){existing.focus();return;}open();};close.onclick=minimize;
  panel.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();minimize();}});
  async function run(command,label){
   if(busy)return;busy=true;send.disabled=true;if(label)message(label,true);
   try{
    if(command.action==='profiles'){message(language==='English'?'Add your resume and coding profiles in Settings. Your resume is organised as soon as you upload it.':copy[5]);document.getElementById('tab-settings')?.click();minimize();}
    else if(command.action==='job'){
     if(globalThis.DRIVE2HIRE_WEB){message('To read a live job page, open the installed Chrome extension and choose Job. You can try a skill check here.');menu();}
     else{minimize();document.getElementById('tab-job')?.click();await Drive2Hire.autoAnalyseJobPage?.();}
    }
    else if(command.action==='skills'){
     const result=await Drive2Hire.api('/practice/assessment?language='+encodeURIComponent(language));const skills=[...new Set(result.questions.map(q=>q.skill))];message(copy[12]);quick(skills.map(skill=>[skill,{action:'skill',skill}]));
    }
    else if(command.action==='skill'){
     minimize();const result=await Drive2Hire.startSkillCheck([command.skill],{payload:{title:command.skill,company:''},page_url:'assistant-skill-check:'+command.skill},{review:true});message(result?'Your answers are saved. What would you like to do next?':'You can return to your skill check when you are ready.');menu();
    }
    else if(command.action==='help'){
     const data=await chrome.storage.local.get(['resumeText','githubHandle','codingHandles']);message(!data.resumeText?'Start by uploading your resume in Settings. Then open a job you are interested in and choose Job.':!data.githubHandle?'Your resume is available. Connect GitHub or a coding profile to add more evidence, or open Job to continue.':'Your profile is ready to use. Open a job posting and choose Job, or check a skill here.');menu();
    }
    else{message(copy[13]);menu();}
   }catch(error){message(error.message||'Please try again.');if(panel.hidden)open();}finally{busy=false;send.disabled=false;}
  }
  form.addEventListener('submit',event=>{event.preventDefault();const value=input.value.trim();if(!value||busy)return;input.value='';run(intent(value),value);});
  message(copy[1]+'\n'+copy[2]);menu();
  globalThis.Drive2HireAssistant.open=open;
  await Drive2Hire.startupReady;launcher.classList.add('is-ready');
 });
})();

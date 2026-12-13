// Present the existing owned assessment one question at a time. No answer generation.
(() => {
 const LABELS={
  English:['Back','Continue','Review answers','Edit answer','Your answers','Explain this question','Choose the option closest to your understanding. You can choose “I don’t know yet” or type your own answer.','Choose an option or type your own answer.','Question','of','Your answers help plan your preparation. This is not a certification.'],
  Tamil:['பின்','தொடரவும்','பதில்களைச் சரிபார்க்கவும்','பதிலைத் திருத்தவும்','உங்கள் பதில்கள்','இந்தக் கேள்வியை விளக்கவும்','உங்கள் புரிதலுக்கு ஏற்ற பதிலைத் தேர்ந்தெடுக்கவும். தெரியவில்லை என்பதைத் தேர்ந்தெடுக்கலாம் அல்லது உங்கள் பதிலை எழுதலாம்.','ஒரு பதிலைத் தேர்ந்தெடுக்கவும் அல்லது உங்கள் பதிலை எழுதவும்.','கேள்வி','மொத்தம்','உங்கள் பதில்கள் தயாரிப்பைத் திட்டமிட உதவும். இது சான்றிதழ் அல்ல.'],
  Hindi:['पीछे','आगे','उत्तर देखें','उत्तर बदलें','आपके उत्तर','यह प्रश्न समझाएँ','अपनी समझ के अनुसार विकल्प चुनें। आप नहीं पता चुन सकते हैं या अपना उत्तर लिख सकते हैं।','एक विकल्प चुनें या अपना उत्तर लिखें।','प्रश्न','कुल','आपके उत्तर तैयारी की योजना बनाने में मदद करते हैं। यह प्रमाणपत्र नहीं है।'],
  Telugu:['వెనుకకు','కొనసాగించండి','సమాధానాలను చూడండి','సమాధానం మార్చండి','మీ సమాధానాలు','ఈ ప్రశ్నను వివరించండి','మీ అవగాహనకు దగ్గరగా ఉన్న ఎంపికను ఎంచుకోండి. తెలియదు అని ఎంచుకోవచ్చు లేదా మీ సమాధానం రాయవచ్చు.','ఒక ఎంపికను ఎంచుకోండి లేదా మీ సమాధానం రాయండి.','ప్రశ్న','మొత్తం','మీ సమాధానాలు సన్నాహక ప్రణాళికకు సహాయపడతాయి. ఇది ధృవపత్రం కాదు.'],
  Bengali:['পিছনে','এগিয়ে যান','উত্তর দেখুন','উত্তর পরিবর্তন করুন','আপনার উত্তর','এই প্রশ্নটি ব্যাখ্যা করুন','আপনার বোঝার সঙ্গে মেলে এমন উত্তর বেছে নিন। জানি না বেছে নিতে পারেন অথবা নিজের উত্তর লিখতে পারেন।','একটি বিকল্প বেছে নিন অথবা নিজের উত্তর লিখুন।','প্রশ্ন','মোট','আপনার উত্তর প্রস্তুতির পরিকল্পনায় সাহায্য করে। এটি কোনও শংসাপত্র নয়।']
 };
 const SHELL={
  English:['Send answer','Type your answer…','You','Hi! Let’s work through a few questions together. Choose a reply or write your own.','Your answers are ready. You can edit a reply above before finishing.'],
  Tamil:['பதிலை அனுப்பவும்','உங்கள் பதிலை எழுதுங்கள்…','நீங்கள்','சில கேள்விகளை ஒன்றாகப் பார்ப்போம். பதிலைத் தேர்ந்தெடுக்கவும் அல்லது உங்கள் பதிலை எழுதவும்.','உங்கள் பதில்கள் தயாராக உள்ளன. முடிப்பதற்கு முன் மேலே திருத்தலாம்.'],
  Hindi:['उत्तर भेजें','अपना उत्तर लिखें…','आप','आइए कुछ सवाल साथ में देखें। विकल्प चुनें या अपना उत्तर लिखें।','आपके उत्तर तैयार हैं। समाप्त करने से पहले ऊपर उत्तर बदल सकते हैं।'],
  Telugu:['సమాధానం పంపండి','మీ సమాధానం రాయండి…','మీరు','కొన్ని ప్రశ్నలను కలిసి చూద్దాం. సమాధానం ఎంచుకోండి లేదా మీ సమాధానం రాయండి.','మీ సమాధానాలు సిద్ధంగా ఉన్నాయి. ముగించే ముందు పైన మార్చవచ్చు.'],
  Bengali:['উত্তর পাঠান','আপনার উত্তর লিখুন…','আপনি','একসঙ্গে কয়েকটি প্রশ্ন দেখি। উত্তর বেছে নিন অথবা নিজের উত্তর লিখুন।','আপনার উত্তর প্রস্তুত। শেষ করার আগে উপরে উত্তর পরিবর্তন করতে পারেন।']
 };
 const element=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node;};
 function mount({area,questions,submit,status,language='English',startIndex=0,onReviewChange=()=>{},composerHost=null}){
  const stopReminders=globalThis.Drive2HireAssessmentReminders?.mount(area);
  const words=LABELS[language]||LABELS.English,shell=SHELL[language]||SHELL.English;
  const groups=Array.from(area.children).filter(node=>node.tagName==='FIELDSET');
  const extras=Array.from(area.children).filter(node=>!groups.includes(node));
  const progress=element('p');progress.className='chat-progress';progress.setAttribute('role','status');
  const transcript=element('div');transcript.className='chat-transcript';transcript.setAttribute('role','log');transcript.setAttribute('aria-label','Conversation');transcript.setAttribute('aria-live','off');
  const recap=element('section');recap.className='chat-recap';
  const navigation=element('div');navigation.className='chat-navigation';
  const back=element('button',words[0]),next=element('button',shell[0]);back.type=next.type='button';next.className='btn chat-send';
  const composer=element('textarea');composer.className='chat-fixed-input';composer.rows=1;composer.maxLength=3000;composer.placeholder=shell[1];composer.setAttribute('aria-label',shell[1]);
  const dock=element('div');dock.className='chat-composer-row';dock.append(composer,next);navigation.append(back,dock);
  area.prepend(progress,transcript);area.append(recap);if(composerHost)composerHost.prepend(navigation);else area.append(navigation);area.classList.add('guided-chat');
  let index=Math.min(Math.max(0,startIndex),groups.length),previousReview,returnToIndex=null;
  function message(kind,value){const row=element('div');row.className='chat-message '+kind;const name=element('small',kind==='assistant'?'Drive2Hire':shell[2]);const bubble=element('div');bubble.className='chat-bubble';bubble.append(element('p',value));row.append(name,bubble);return row;}
  const entries=groups.map((group,i)=>{
   group.classList.add('chat-question');const select=group.querySelector('select'),answer=group.querySelector('textarea'),legend=group.querySelector('legend');
   select.hidden=true;select.tabIndex=-1;legend.className='chat-sr-only';
   const prompt=message('assistant',questions[i]?.question||legend.textContent);prompt.classList.add('chat-current-prompt');
   const choices=element('div');choices.className='chat-choices';choices.setAttribute('role','group');choices.setAttribute('aria-label',questions[i]?.question||'Answer choices');
   const buttons=[];
   function refresh(){buttons.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.value===select.value)));}
   for(const option of Array.from(select.options).filter(option=>option.value!=='')){
    const button=element('button',option.textContent);button.type='button';button.className='chat-choice';button.dataset.value=option.value;
    button.onclick=()=>{select.value=option.value;refresh();status.textContent='';if(option.value==='-2'){composer.focus();return;}answer.value='';advance();};choices.append(button);buttons.push(button);
   }
   answer.placeholder=shell[1];answer.setAttribute('aria-label',shell[1]);
   const help=element('details');help.className='chat-help';help.append(element('summary',words[5]),element('p',words[6]));
   group.append(prompt,choices,answer.parentElement,help);answer.parentElement.hidden=true;legend.setAttribute('tabindex','-1');
   answer.addEventListener('input',()=>{status.textContent='';if(answer.value.trim()){select.value='-2';refresh();}});
   answer.addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();advance();}});refresh();
   return {group,select,answer,legend,refresh};
  });
  function valid(entry){return entry.select.value==='-2'?Boolean(entry.answer.value.trim()):Boolean(entry.select.value||entry.answer.value.trim());}
  function reply(entry){const selected=Array.from(entry.select.options).find(option=>option.value===entry.select.value);return entry.select.value&&entry.select.value!=='-2'?selected?.textContent||'':entry.answer.value.trim();}
  function history(){
   transcript.replaceChildren(message('assistant',shell[3]));
   const count=Math.min(index,entries.length);
   for(let i=0;i<count;i++){
    const entry=entries[i];transcript.append(message('assistant',questions[i].question));
    const response=message('student',reply(entry));const edit=element('button',words[3]);edit.type='button';edit.className='chat-edit';edit.onclick=()=>{returnToIndex=index;index=i;show();};response.append(edit);transcript.append(response);
   }
  }
  function show(focus=true){
   const reviewing=index===entries.length;
   if(reviewing!==previousReview){previousReview=reviewing;onReviewChange(reviewing);}
   entries.forEach((entry,i)=>entry.group.hidden=reviewing||i!==index);extras.forEach(node=>node.hidden=!reviewing);
   recap.hidden=!reviewing;submit.hidden=!reviewing;back.disabled=index===0;back.hidden=index===0||reviewing;next.hidden=reviewing;dock.hidden=reviewing;composer.value=reviewing?'':entries[index].answer.value;
   progress.textContent=reviewing?words[4]:`${words[8]} ${index+1} / ${entries.length}`;
   history();recap.replaceChildren();if(reviewing)recap.append(message('assistant',shell[4]));
   if(focus){if(!reviewing)entries[index].legend.focus({preventScroll:true});(reviewing?recap:entries[index].group).scrollIntoView?.({block:'nearest',behavior:'smooth'});}
  }
  function advance(){if(index>=entries.length)return;if(!valid(entries[index])){status.textContent=words[7];composer.focus();return;}index=returnToIndex===null?index+1:returnToIndex;returnToIndex=null;status.textContent='';show();}
  composer.addEventListener('input',()=>{if(index>=entries.length)return;const entry=entries[index];entry.answer.value=composer.value;entry.select.value=composer.value.trim()?'-2':'';entry.refresh();status.textContent='';});
  composer.addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();advance();}});
  back.onclick=()=>{returnToIndex=null;index=Math.max(0,index-1);status.textContent='';show();};next.onclick=advance;
  function review(){const missing=entries.findIndex(entry=>!valid(entry));index=missing<0?entries.length:missing;if(missing>=0)status.textContent=words[7];show();return missing<0;}
  show(false);
  return {isReview:()=>index===entries.length,review,position:()=>index,composer,destroy:()=>{stopReminders?.();navigation.remove();}};
 }
 globalThis.Drive2HireGuidedChat={mount,labels:LABELS};
})();

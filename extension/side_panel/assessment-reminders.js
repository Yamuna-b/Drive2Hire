// Local, opt-in reminders. No browsing records or score penalties.
(() => {
 const aiHosts=['chatgpt.com','chat.openai.com','gemini.google.com','claude.ai','copilot.microsoft.com','perplexity.ai','www.perplexity.ai','chat.deepseek.com'];
 function isAi(url){try{return aiHosts.includes(new URL(url).hostname.toLowerCase());}catch{return false;}}
 function mount(area){
  const box=document.createElement('section');box.className='assessment-reminders';
  const label=document.createElement('label'),enabled=document.createElement('input');enabled.type='checkbox';
  label.append(enabled,document.createTextNode('Remind me to answer independently'));
  const info=document.createElement('small');info.textContent='During this skill check only: local reminders for tab switches, copying questions and known AI websites. No browsing history is saved; scores are unchanged.';
  const warning=document.createElement('div');warning.hidden=true;warning.setAttribute('role','alert');warning.className='card';
  const text=document.createElement('p'),dismiss=document.createElement('button');dismiss.type='button';dismiss.className='btn';dismiss.textContent='Continue skill check';dismiss.onclick=()=>{warning.hidden=true;};warning.append(text,dismiss);box.append(label,info,warning);area.before(box);
  let disposed=false,windowId=null,sequence=0;
  function warn(message){if(disposed||!enabled.checked||!area.isConnected)return;text.textContent=message;warning.hidden=false;}
  async function activated(event){
   if(disposed||!enabled.checked||windowId===null||event.windowId!==windowId)return;
   const revision=++sequence;warn('You switched tabs. Return to your skill check and answer using your own understanding.');
   try{const tab=await chrome.tabs.get(event.tabId);if(!disposed&&revision===sequence&&isAi(tab.url))warn('An AI website is open. For a useful skill check, answer independently. This reminder does not establish AI use.');}catch{}
  }
  function copy(){const selection=String(window.getSelection?.()||'');if(selection&&area.contains(window.getSelection?.()?.anchorNode))warn('Question text copied. Please answer independently; copying is not treated as cheating.');}
  function hidden(){if(document.visibilityState==='hidden')warn('You left the skill check. Continue with your own answer when you return.');}
  enabled.onchange=()=>{warning.hidden=true;sequence++;};
  const supported=typeof chrome!=='undefined'&&chrome.tabs?.onActivated&&chrome.tabs?.get;
  if(supported){chrome.tabs.query({active:true,currentWindow:true}).then(tabs=>{if(!disposed)windowId=tabs[0]?.windowId??null;}).catch(()=>{});chrome.tabs.onActivated.addListener(activated);}
  document.addEventListener('copy',copy);document.addEventListener('visibilitychange',hidden);
  return ()=>{disposed=true;sequence++;if(supported)chrome.tabs.onActivated.removeListener(activated);document.removeEventListener('copy',copy);document.removeEventListener('visibilitychange',hidden);box.remove();};
 }
 globalThis.Drive2HireAssessmentReminders={mount,isAi};
})();

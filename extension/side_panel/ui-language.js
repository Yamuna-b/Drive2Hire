// Bundled common interface translations. Student text is never sent to a translator.
(() => {
 let locale='English',dictionary={},scheduled=false;const originals=new WeakMap();
 const codes={English:'en',Tamil:'ta',Hindi:'hi',Telugu:'te',Bengali:'bn'};
 function translate(){scheduled=false;document.documentElement.lang=codes[locale]||'en';const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let node;while(node=walker.nextNode()){if(node.parentElement?.closest('script,style,textarea,pre,code,input,[data-user-content]'))continue;const current=node.nodeValue,base=originals.get(node)||current,key=base.trim();if(!originals.has(node))originals.set(node,current);const translated=dictionary[locale]?.[key]||key;const value=base.replace(key,translated);if(current!==value)node.nodeValue=value;}}
 function schedule(){if(!scheduled){scheduled=true;requestAnimationFrame(translate);}}
 async function refresh(){locale=(await chrome.storage.local.get('language')).language||'English';schedule();}
 document.addEventListener('DOMContentLoaded',async()=>{try{dictionary=await (await fetch('ui-locales.json')).json();}catch{}await refresh();new MutationObserver(schedule).observe(document.body,{childList:true,subtree:true});});
 chrome.storage.onChanged.addListener((changes,area)=>{if(area==='local'&&changes.language)refresh();});
})();

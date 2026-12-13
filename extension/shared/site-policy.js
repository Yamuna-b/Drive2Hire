// Installed-host policy shared by background, content scripts and side panel.
(() => {
 function normalize(value){let raw=String(value||'').trim().toLowerCase().replace(/^\*\./,'');if(!raw)return '';try{if(raw.includes('://'))raw=new URL(raw).hostname;}catch{return '';}raw=raw.replace(/\.$/,'');return /^(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$/.test(raw)?raw:'';}
 function matches(url,hosts){try{const host=new URL(url).hostname.toLowerCase().replace(/\.$/,'');return (hosts||[]).some(value=>{const blocked=normalize(value);return blocked&&(host===blocked||host.endsWith('.'+blocked));});}catch{return false;}}
 async function isExcluded(url){const {excludedHosts=[]}=await chrome.storage.local.get('excludedHosts');return matches(url,excludedHosts);}
 globalThis.Drive2HireSitePolicy={normalize,matches,isExcluded};
})();

const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('extension/side_panel/focusbar.js','utf8');
const begin=source.indexOf('document.getElementById("btn-refresh-coding")?.addEventListener');const end=source.indexOf('document.getElementById("btn-save-edit-urls")',begin);const snippet=source.slice(begin,end);
let handler,message,rendered=0;const button={disabled:false,textContent:'Refresh',addEventListener:(_,fn)=>handler=fn,after:n=>message=n};
const context=vm.createContext({document:{getElementById:id=>id==='btn-refresh-coding'?button:message,createElement:()=>({setAttribute(){}})},data:{codingHandles:{}},syncCodingHandles:async()=>{throw Object.assign(new Error('signal timed out'),{name:'TimeoutError'});},renderActiveTab:async()=>{rendered++;}});
vm.runInContext(snippet,context);
(async()=>{await handler();assert.equal(button.disabled,false);assert.equal(rendered,1);assert(message.textContent.includes('Try again'));assert(message.textContent.includes('saved activity'));console.log('Coding refresh timeout is caught, button restored and retry feedback shown');})().catch(e=>{console.error(e);process.exitCode=1;});

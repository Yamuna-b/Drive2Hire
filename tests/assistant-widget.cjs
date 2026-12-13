const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const {Node}=require('./guided-chat.cjs');
let ready,skill,settings=0;const body=new Node('body');
const document={body,createElement:t=>new Node(t),addEventListener:(event,fn)=>{if(event==='DOMContentLoaded')ready=fn;},querySelector:()=>null,getElementById:id=>id==='tab-settings'?{click(){settings++;}}:null};
const ctx=vm.createContext({document,chrome:{storage:{local:{get:async()=>({language:'English'})}}},Drive2Hire:{startupReady:Promise.resolve(),api:async()=>({questions:[{skill:'Python'},{skill:'SQL'}]}),startSkillCheck:async(...args)=>{skill=args;return true;}},DRIVE2HIRE_WEB:true});
vm.runInContext(fs.readFileSync('extension/side_panel/assistant-widget.js','utf8'),ctx);
(async()=>{
assert.equal(ctx.Drive2HireAssistant.intent('python').skill,'Python');assert.equal(ctx.Drive2HireAssistant.intent('analyze job').action,'job');assert.equal(ctx.Drive2HireAssistant.intent('unrecognised question').action,'unknown');
await ready();const panel=body.children.find(n=>n.className==='assistant-panel'),launcher=body.children.find(n=>n.className==='assistant-launcher');assert(panel.hidden);launcher.onclick();assert(!panel.hidden);assert.equal(launcher.attributes['aria-expanded'],'true');
const form=panel.children.find(n=>n.className==='assistant-composer');form.children[0].value='python';form.events.submit({preventDefault(){}});await new Promise(r=>setImmediate(r));assert.equal(skill[0][0],'Python');assert.equal(skill[2].review,true);assert(panel.hidden);
ctx.Drive2HireAssistant.open();const buttons=panel.querySelectorAll('button');await buttons.find(b=>b.textContent==='Connect my profiles').onclick();assert.equal(settings,1);assert(panel.hidden);
console.log('Assistant launcher, collapse, typed routing, skill check and profile navigation passed');
})().catch(error=>{console.error(error);process.exitCode=1;});

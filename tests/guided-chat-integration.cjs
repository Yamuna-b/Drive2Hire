const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),{Node}=require('./guided-chat.cjs');
const body=new Node('body');let payload,saved;
const ctx=vm.createContext({console,Date,Set,AbortSignal,setTimeout,clearTimeout,document:{body,createElement:tag=>new Node(tag),addEventListener(){},getElementById:()=>null,querySelector:()=>({dataset:{tab:'Job'}})},chrome:{storage:{local:{get:async()=>({candidatePreferences:{completedAt:'fixture'},language:'English',githubRepos:[]})}}},Drive2Hire:{api:async(path,options)=>{
 if(path.endsWith('/start'))return {attempt_id:'fixture-attempt',questions:[{id:'one',skill:'Python',question:'First?',options:['A','B']},{id:'two',skill:'Python',question:'Second?',options:['C','D']}],unassessed_skills:[]};
 payload=JSON.parse(options.body);return {attempt_id:'fixture-attempt',results:[],correct:1,attempted:1,score:100};
},patch:async value=>saved=value}});
for(const path of ['guided-chat.js','guided-analysis.js'])vm.runInContext(fs.readFileSync('extension/side_panel/'+path,'utf8'),ctx);
const flush=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 const result=ctx.Drive2Hire.startSkillCheck(['Python']);await flush();await flush();
 const dialog=body.children.find(e=>e.tagName==='DIALOG'),fields=dialog.querySelectorAll('select[data-question-id]');assert.equal(fields.length,2);assert(fields.every(e=>e.hidden));
 const buttons=()=>dialog.querySelectorAll('button');const next=()=>buttons().find(e=>e.textContent==='Send answer');
 assert.equal(buttons().find(e=>e.textContent==='Analyse job').hidden,true);
 fields[0].parentElement.querySelectorAll('button').find(e=>e.textContent==='B').onclick();
 const own=fields[1].parentElement.querySelector('textarea');own.value='My own explanation';next().onclick();
 const submit=buttons().find(e=>e.textContent==='Analyse job');assert.equal(submit.hidden,false);await submit.onclick();const completed=await result;
 assert.equal(payload.answers.one,1);assert.equal(payload.answers.two,-2);assert.equal(payload.other_answers.two,'My own explanation');assert.equal(completed.answers['Assessment reference'],'fixture-attempt');assert(saved.jobInterviews['practice-skill-check']);assert(dialog.removed);
 console.log('8 real interview + guided-chat integration checks passed');
})().catch(e=>{console.error(e);process.exitCode=1;});

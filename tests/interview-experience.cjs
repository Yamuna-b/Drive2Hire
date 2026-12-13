const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),{Node}=require('./guided-chat.cjs');
const body=new Node('body');let saved;
const ctx=vm.createContext({console,Date,Set,AbortSignal,setTimeout,clearTimeout,document:{body,createElement:tag=>new Node(tag),addEventListener(){},getElementById:()=>null,querySelector:()=>null},chrome:{storage:{local:{get:async()=>({candidatePreferences:{completedAt:'fixture'},language:'English',githubRepos:[]})}}},Drive2Hire:{api:async path=>path.endsWith('/start')?{attempt_id:'fixture',questions:[],unassessed_skills:[]}:{attempt_id:'fixture',results:[]},patch:async value=>saved=value}});
for(const file of ['guided-chat.js','guided-analysis.js'])vm.runInContext(fs.readFileSync('extension/side_panel/'+file,'utf8'),ctx);
const flush=()=>new Promise(r=>setImmediate(r));
(async()=>{
 const promise=ctx.Drive2Hire.startSkillCheck([],{payload:{title:'Backend developer'},page_url:'fixture-role',experienceRequirement:{text:'2+ years of experience',minimum_years:2}});await flush();await flush();
 const dialog=body.children.find(n=>n.tagName==='DIALOG'),years=dialog.querySelectorAll('input').find(n=>n.required),submit=dialog.querySelectorAll('button').find(n=>n.textContent==='Analyse job');
 assert(years,'Relevant experience must be asked even when all skill questions are reused');assert.equal(years.value,'');await submit.onclick();assert.equal(saved,undefined,'Empty experience cannot silently become zero');
 years.value='1';await submit.onclick();const result=await promise;assert.equal(result.answers['Relevant experience years'],'1');assert(Object.values(saved.candidatePreferences.roleExperience).some(v=>v.years===1));
 assert(!fs.readFileSync('extension/side_panel/guided-analysis.js','utf8').includes("'Skip for now'"));
 console.log('Required role experience, answer persistence and removal of skip option passed');
})().catch(e=>{console.error(e);process.exitCode=1;});

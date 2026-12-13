const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.value='';this.textContent='';this.dataset={};}
 append(...items){this.children.push(...items);}
 prepend(...items){this.children.unshift(...items);}
 replaceChildren(...items){this.children=items;}
 setAttribute(){}
 addEventListener(){}
 checkValidity(){return true;}
 showModal(){this.open=true;}
 close(){this.open=false;}
 remove(){this.removed=true;}
 querySelector(tag){return this.querySelectorAll(tag)[0]||null;}
 querySelectorAll(tag){const actual=tag==='select[data-question-id]'?'select':tag;return this.children.flatMap(child=>child instanceof Element?[...(child.tag===actual && (tag!=='select[data-question-id]'||child.dataset.questionId)?[child]:[]),...child.querySelectorAll(tag)]:[]);}
}
const body=new Element('body');const messages=[];let saved;
const context=vm.createContext({console,Date,Set,AbortSignal,setTimeout,clearTimeout,
 document:{body,createElement:tag=>new Element(tag),addEventListener(){},getElementById:()=>null,querySelector:()=>({dataset:{tab:'Job'}})},
 chrome:{storage:{local:{get:async()=>({candidatePreferences:{completedAt:'test'},language:'English',githubRepos:[]})}},runtime:{sendMessage:(message,callback)=>{messages.push(message);callback(message.type==='prepareJobContext'?{ok:true,tabId:1,page_url:'https://example.invalid/job',payload:{title:'Engineer',company:'Example',jd:'Python required'}}:{ok:true,analysis:{analysis_id:'test-fast'}});}}},
 Drive2Hire:{api:async path=>path==='/job/requirements'?{skills:['Python','SQL','React','Docker','Git']}:path==='/practice/interview/start'?{attempt_id:'owned-attempt',questions:Array.from({length:5},(_,i)=>({id:'item-'+i,skill:'Python',question:'Scenario '+i,options:['A','B','C']})),unassessed_skills:[]}:path==='/practice/interview/grade'?{attempt_id:'owned-attempt',correct:3,attempted:5,score:60}:{concepts:[]},patch:async value=>{saved=value;}}
});
vm.runInContext(fs.readFileSync('extension/side_panel/guided-analysis.js','utf8'),context);
let releaseEvidence,refreshFinished=false;
context.Drive2Hire.refreshEvidence=()=>new Promise(resolve=>{releaseEvidence=()=>{refreshFinished=true;resolve([]);};});
const flush=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 let completed;
 const flow=context.Drive2Hire.analyseWithInterview({type:'analyseCurrentTab'},result=>{completed=result;});
 await flush();await flush();
 const dialog=body.children.find(node=>node.tag==='dialog');
 assert(dialog.open);
 assert.deepEqual(dialog.querySelectorAll('button').map(button=>button.textContent),['Cancel','Analyse job']);
 const answers=dialog.querySelectorAll('textarea');assert.equal(answers.length,6);
 assert(dialog.querySelectorAll('details').every(details=>!details.open),'Optional details start collapsed');
 answers.at(-1).value='I built a tested project using this.';
 const options=dialog.querySelectorAll('select[data-question-id]');assert.equal(options.length,5);options.forEach(option=>option.value='0');
 await dialog.querySelectorAll('button').find(button=>button.textContent==='Analyse job').onclick();
 await flow;
 assert(completed.ok&&dialog.removed);
 assert.equal(Object.keys(saved.socraticAnswers).length,2);
 assert.equal(Object.keys(messages.at(-1).interviewAnswers).length,2);
 assert.equal(messages.at(-1).fastAnalysis,true);
 assert.equal(refreshFinished,false,'A stalled source refresh must not delay the first result');
 releaseEvidence();
 await flush();await flush();
 assert.equal(messages.at(-1).type,'refineCurrentJob');
 assert.equal(messages.at(-1).analysisId,'test-fast');
 console.log('7 simplified interview flow checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});

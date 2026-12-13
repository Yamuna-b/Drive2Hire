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

let savedAnswers=false;const calls=[];
context.Drive2Hire.api=async(path,options)=>{
 const payload=options?.body?JSON.parse(options.body):{};calls.push({path,payload});
 if(path==='/job/requirements')return {skills:['Python']};
 if(path==='/practice/interview/start')return {attempt_id:savedAnswers?'reused':'first',questions:savedAnswers?[]:[{id:'python-custom',skill:'Python',question:'Which approach would you use?',options:['A','B']}],experience:{Python:{years:2,confidence:'Comfortable',repositories:[]}},example:'An existing experience example'};
 if(path==='/practice/interview/grade'){savedAnswers=true;return {attempt_id:payload.attempt_id,results:[{skill:'Python',question:'Which approach would you use?',other_answer:'I would use a different Python approach',correct:null}],score:null};}
 return {};
};
context.Drive2Hire.refreshEvidence=async()=>[];
const flush=()=>new Promise(r=>setImmediate(r));
(async()=>{
 let completed;const flow=context.Drive2Hire.analyseWithInterview({type:'analyseCurrentTab'},r=>completed=r);
 await flush();await flush();const popup=body.children.find(e=>e.tag==='dialog'&&!e.removed);
 assert(popup.open);const choice=popup.querySelectorAll('select[data-question-id]')[0];
 assert(choice.children.some(e=>e.value==='-2'&&e.textContent==='Other answer'));
 popup.querySelectorAll('textarea')[0].value='I would use a different Python approach';
 await popup.querySelectorAll('button').find(e=>e.textContent==='Analyse job').onclick();await flow;
 const submitted=calls.find(c=>c.path==='/practice/interview/grade').payload;
 assert.equal(submitted.answers['python-custom'],-2);assert.equal(submitted.other_answers['python-custom'],'I would use a different Python approach');assert.equal(submitted.experience.Python.years,2);
 assert(completed.ok);assert.equal(body.children.filter(e=>e.tag==='dialog'&&!e.removed).length,0);
 const count=body.children.length;await context.Drive2Hire.analyseWithInterview({type:'analyseCurrentTab'},r=>completed=r);
 assert(completed.ok);assert.equal(body.children.length,count,'A previously answered check should not open another popup');
 const analyses=messages.filter(m=>m.type==='analyseCurrentTab');assert.equal(analyses.length,2);assert.equal(analyses[1].interviewAnswers['Assessment reference'],'reused');assert(Object.values(analyses[1].interviewAnswers).includes('I would use a different Python approach'));
 console.log('8 custom answer and automatic reuse checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});

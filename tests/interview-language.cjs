const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.value='';this.textContent='';this.dataset={};}
 append(...items){this.children.push(...items);}
 prepend(...items){this.children.unshift(...items);}
 replaceChildren(...items){this.children=items;}
 setAttribute(){}
 addEventListener(name,handler){(this.listeners??={})[name]=handler;}
 get firstChild(){const owner=this;return {nodeType:3,set nodeValue(value){owner.textContent=value;}};}
 checkValidity(){return true;}
 showModal(){this.open=true;}
 close(){this.open=false;}
 remove(){this.removed=true;}
 querySelector(tag){return this.querySelectorAll(tag)[0]||null;}
 querySelectorAll(tag){const actual=tag==='select[data-question-id]'?'select':tag==='[data-i18n]'?'*':tag;return this.children.flatMap(child=>child instanceof Element?[...((actual==='*'||child.tag===actual) && (tag!=='select[data-question-id]'||child.dataset.questionId) && (tag!=='[data-i18n]'||child.dataset.i18n)?[child]:[]),...child.querySelectorAll(tag)]:[]);}
}
const body=new Element('body');const messages=[];let saved;const apiCalls=[];
const context=vm.createContext({console,Date,Set,AbortSignal,fs,setTimeout,clearTimeout,
 document:{body,createElement:tag=>new Element(tag),addEventListener(){},getElementById:()=>null,querySelector:()=>({dataset:{tab:'Job'}})},
 chrome:{storage:{local:{get:async()=>({candidatePreferences:{completedAt:'test'},language:'Tamil',githubRepos:[{name:'API project',url:'https://github.com/test/api'},{name:'Web project',url:'https://github.com/test/web'}]})}},runtime:{sendMessage:(message,callback)=>{messages.push(message);callback(message.type==='prepareJobContext'?{ok:true,tabId:1,page_url:'https://example.invalid/job',payload:{title:'Engineer',company:'Example',jd:'Python required'}}:{ok:true,analysis:{analysis_id:'test-fast'}});}}},
 Drive2Hire:{api:async (path,options)=>{const payload=options?.body?JSON.parse(options.body):{};apiCalls.push({path,payload});if(path==='/job/requirements')return {skills:['Python','SQL']};if(path==='/practice/interview/start'){const language=payload.language;const rows=JSON.parse(fs.readFileSync('backend/data/interview_locales.json','utf8'))[language];return {attempt_id:'same-attempt',language,questions:['python-mutable','sql-parameter'].map(id=>({id,skill:'Python',...rows[id]})),unassessed_skills:[]};}if(path==='/practice/interview/grade')return {attempt_id:'same-attempt',correct:1,attempted:2,score:50};return {concepts:[]};},patch:async value=>{saved=value;}}
});
vm.runInContext(fs.readFileSync('extension/side_panel/interview-messages.js','utf8'),context);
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
 assert.equal(dialog.querySelectorAll('h2')[0].textContent,'உங்கள் திறன் மதிப்பீடு');
 assert.equal(apiCalls.find(c=>c.path==='/practice/interview/start').payload.language,'Tamil');
 const firstQuestion=dialog.querySelectorAll('select[data-question-id]')[0];firstQuestion.value='1';
 dialog.querySelectorAll('textarea').at(-1).value='என் திட்டத்தில் Python பயன்படுத்தினேன்.';
 const language=dialog.querySelectorAll('select').find(e=>e.listeners?.change);language.value='Hindi';language.listeners.change();await flush();await flush();
 assert.equal(dialog.querySelectorAll('h2')[0].textContent,'आपका कौशल आकलन');
 assert.equal(dialog.querySelectorAll('select[data-question-id]')[0].value,'1','Changing language preserves answers');
 assert(dialog.querySelectorAll('textarea').at(-1).value.includes('Python'),'Changing language preserves typed experience');
 const lastStart=apiCalls.filter(c=>c.path==='/practice/interview/start').at(-1);assert.equal(lastStart.payload.attempt_id,'same-attempt');assert.equal(lastStart.payload.language,'Hindi');
 dialog.querySelectorAll('select[data-question-id]').forEach(e=>e.value='0');
 dialog.querySelectorAll('input').filter(e=>e.type==='checkbox').slice(0,2).forEach(e=>e.checked=true);
 await dialog.querySelectorAll('button').find(e=>e.textContent==='नौकरी का विश्लेषण करें').onclick();await flow;
 assert(completed.ok&&saved.language==='Hindi');
 assert.equal(messages.at(-1).interviewLanguage,'Hindi');
 assert.equal(messages.at(-1).skillExperience.Python.repositories.length,2);
 releaseEvidence();
 await flush();await flush();
 assert.equal(messages.at(-1).type,'refineCurrentJob');
 assert.equal(messages.at(-1).analysisId,'test-fast');
 console.log('8 multilingual interview flow checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});

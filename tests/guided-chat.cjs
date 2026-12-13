const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Node{
 constructor(tag,text=''){this.tagName=tag.toUpperCase();this.textContent=text;this.children=[];this.dataset={};this.attributes={};this.events={};this.value='';this.hidden=false;this.classList={add(){}};}
 append(...nodes){for(const node of nodes){if(node.parentElement)node.parentElement.children=node.parentElement.children.filter(n=>n!==node);node.parentElement=this;this.children.push(node);}}
 prepend(...nodes){nodes.reverse().forEach(node=>{if(node.parentElement)node.parentElement.children=node.parentElement.children.filter(n=>n!==node);node.parentElement=this;this.children.unshift(node);});}
 replaceChildren(...nodes){this.children=[];this.append(...nodes);}
 setAttribute(key,value){this.attributes[key]=value;}
 addEventListener(key,fn){this.events[key]=fn;}
 focus(){this.focused=true;}
 checkValidity(){return true;}
 showModal(){this.open=true;}
 show(){this.open=true;}
 close(){this.open=false;}
 remove(){this.removed=true;}
 get options(){return this.children.filter(n=>n.tagName==='OPTION');}
 querySelectorAll(selector){const tag=selector==='select[data-question-id]'?'SELECT':selector.toUpperCase();return this.children.flatMap(n=>[...(n.tagName===tag&&(selector!=='select[data-question-id]'||n.dataset.questionId)?[n]:[]),...n.querySelectorAll(selector)]);}
 querySelector(selector){return this.querySelectorAll(selector)[0]||null;}
}
const document={createElement:tag=>new Node(tag)};const ctx=vm.createContext({document});vm.runInContext(fs.readFileSync('extension/side_panel/guided-chat.js','utf8'),ctx);
function setup(language='English'){
 const area=new Node('div'),submit=new Node('button'),status=new Node('p'),groups=[];
 for(let i=0;i<2;i++){const group=new Node('fieldset'),select=new Node('select'),label=new Node('label'),answer=new Node('textarea');for(const [value,text] of [['','Choose'],['0','A'],['1','B'],['-1','I do not know'],['-2','Other answer'],['-3','Skip for now']]){const option=new Node('option',text);option.value=value;select.append(option);}label.append(answer);group.append(new Node('legend','Question '+i),select,label);area.append(group);groups.push({group,select,answer});}
 const example=new Node('label','Optional experience');area.append(example);
 const chat=ctx.Drive2HireGuidedChat.mount({area,questions:[{question:'First?'},{question:'Second?'}],submit,status,language});
 const nav=area.children.at(-1);return {area,submit,status,groups,example,chat,back:nav.children[0],next:nav.querySelectorAll('button')[1]};
}
const out=setup();assert(!out.groups[0].group.hidden&&out.groups[1].group.hidden);assert(out.submit.hidden&&out.example.hidden);assert(out.groups[0].select.hidden);
out.next.onclick();assert(out.status.textContent.includes('Choose'));assert.equal(out.chat.position(),0);
out.groups[0].group.querySelectorAll('button').find(b=>b.dataset.value==='1').onclick();assert.equal(out.groups[0].select.value,'1');assert.equal(out.chat.position(),1,'A quick reply sends and advances immediately');assert(out.groups[0].group.hidden);
const thread=out.area.children.find(n=>n.className==='chat-transcript');assert.equal(thread.children.length,3,'Greeting, assistant question and student reply stay visible');assert.equal(thread.children[2].className,'chat-message student');
out.groups[1].answer.value='My own short answer';out.next.onclick();assert(out.chat.isReview());assert(!out.submit.hidden&&!out.example.hidden);assert(out.groups.every(v=>v.group.hidden));assert.equal(thread.children.length,5);
const edit=thread.querySelectorAll('button')[0];edit.onclick();assert.equal(out.chat.position(),0);assert.equal(out.groups[0].select.value,'1');assert.equal(out.groups[1].answer.value,'My own short answer');
out.groups[0].group.querySelectorAll('button').find(b=>b.dataset.value==='-3').onclick();assert(out.chat.isReview(),'Editing a reply returns to the conversation review');assert.equal(out.groups[0].select.value,'-3');
const typed=setup();typed.groups[0].group.querySelectorAll('button').find(b=>b.dataset.value==='-2').onclick();assert.equal(typed.chat.position(),0);typed.chat.composer.value='A typed response';typed.chat.composer.events.input();let prevented=false;typed.chat.composer.events.keydown({key:'Enter',isComposing:true,preventDefault(){prevented=true;}});assert.equal(typed.chat.position(),0,'IME composition must not send');typed.chat.composer.events.keydown({key:'Enter',preventDefault(){prevented=true;}});assert(prevented);assert.equal(typed.chat.position(),1);
const tamil=setup('Tamil');assert.notEqual(tamil.next.textContent,'Send answer');assert.equal(ctx.Drive2HireGuidedChat.labels.Hindi.length,11);
console.log('16 conversational bubbles, quick replies, editing, typing and localisation checks passed');
module.exports={Node};

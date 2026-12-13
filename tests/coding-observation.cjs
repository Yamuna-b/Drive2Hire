const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
async function observe(consent,path='/problems/two-sum/'){
 const messages=[];const context=vm.createContext({console,Date,Array,Set,crypto:{randomUUID:()=>"test-session"},window:{},location:{hostname:'leetcode.com',pathname:path,href:'https://leetcode.com'+path},
 document:{visibilityState:'visible',querySelector:selector=>selector.includes('question-title')?{textContent:'1. Two Sum'}:null,querySelectorAll:()=>[]},
 setInterval:()=>1,clearInterval:()=>{},chrome:{storage:{local:{get:async()=>({codingTrackingConsent:consent})}},runtime:{lastError:null,sendMessage:(message,cb)=>{messages.push(message);cb?.();},onMessage:{addListener:()=>{}}}}});
 vm.runInContext(fs.readFileSync('extension/content-scripts/coding-page-parser.js','utf8'),context);await new Promise(r=>setImmediate(r));return messages;
}
(async()=>{assert.equal((await observe(false)).length,0);assert.equal((await observe(true,'/u/test/')).length,0);const [message]=await observe(true);assert.equal(message.payload.isAccepted,null);assert.equal(message.payload.activeProblem.difficulty,null);assert.equal(message.payload.activeProblem.topics.length,0);console.log('3 coding observation checks passed');})().catch(e=>{console.error(e);process.exitCode=1;});

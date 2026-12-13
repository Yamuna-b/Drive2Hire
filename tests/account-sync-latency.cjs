const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const values={profile:{id:1,email:'one@example.invalid'},guestSession:{access_token:'session-one'}};
const local={get:async keys=>Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(key=>[key,values[key]])),set:async data=>Object.assign(values,data)};
let finishRequest,request;
const context=vm.createContext({console,FormData,AbortSignal,location:{protocol:'http:',origin:'http://localhost'},document:{getElementById:()=>null,addEventListener(){}},chrome:{storage:{local,session:{get:async()=>({}),set:async()=>{}},onChanged:{addListener(){}}}},fetch:async(url,options)=>{request={url,options};return new Promise(resolve=>{finishRequest=()=>resolve({ok:true,json:async()=>({version:1})});});}});
vm.runInContext(fs.readFileSync('extension/side_panel/account-client.js','utf8'),context);
(async()=>{
 await context.Drive2Hire.patch({socraticAnswers:{question:'My example'}},{background:true});
 assert.equal(values.socraticAnswers.question,'My example');
 for(let i=0;i<5&&!request;i++)await new Promise(resolve=>setImmediate(resolve));
 assert(request&&finishRequest,'Sync starts independently');
 assert.equal(request.options.headers.Authorization,'Bearer session-one');
 values.profile={id:2,email:'two@example.invalid'};
 assert.equal(request.options.headers.Authorization,'Bearer session-one','An account switch must not send old answers under the new identity');
 finishRequest();
 console.log('3 non-blocking account sync checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});

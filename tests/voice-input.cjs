const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let speech,recorder,stops=0,uploaded;
class Speech {constructor(){speech=this;}start(){}stop(){this.onend();}abort(){this.onend?.();}}
class Recorder {
 static isTypeSupported(){return true;}
 constructor(){recorder=this;this.state='inactive';}
 start(){this.state='recording';}
 stop(){this.state='inactive';this.ondataavailable({data:new Blob(['test audio'])});this.onstop();}
}
const container={children:[],append(n){this.children.push(n);}},answer={value:''},status={textContent:''};
const ctx=vm.createContext({console,AbortSignal,Blob,FormData,setTimeout,clearTimeout,confirm:()=>true,SpeechRecognition:Speech,MediaRecorder:Recorder,
 navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop(){stops++;}}]})}},
 document:{createElement:()=>({textContent:'',disabled:false})},
 Drive2Hire:{api:async(path,options)=>{uploaded={path,body:options.body,headers:options.headers};return {transcript:'My Python project'};}}
});
vm.runInContext(fs.readFileSync('extension/side_panel/voice-input.js','utf8'),ctx);
(async()=>{
 const cleanup=ctx.Drive2HireVoice.mount({container,answer,status,language:()=> 'Tamil',tr:s=>s});
 const button=container.children[0];await button.onclick();assert.equal(speech.lang,'ta-IN');assert.equal(stops,1);
 speech.onerror({error:'network'});speech.onend();assert.equal(button.textContent,'Record answer');
 await button.onclick();assert.equal(recorder.state,'recording');assert.equal(button.textContent,'Stop microphone');
 await button.onclick();await new Promise(resolve=>setImmediate(resolve));
 assert.equal(uploaded.path,'/practice/transcribe?language=Tamil');assert.equal(uploaded.headers['X-Audio-Consent'],'true');assert(uploaded.body instanceof Blob);
 assert.equal(answer.value,'My Python project');assert.equal(stops,2);cleanup();
 assert(ctx.Drive2HireVoice.errors.NotAllowedError.includes('Allow microphone'));
 console.log('8 microphone fallback and cleanup checks passed');
})().catch(e=>{console.error(e);process.exitCode=1;});

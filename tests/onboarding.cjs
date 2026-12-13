const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const callbacks={},timers=[];let homes=0,removed=0,storageReads=0;
const splash={classList:{add(name){assert.equal(name,'leaving');}},remove(){removed++;}};
const ctx=vm.createContext({console,Date,Promise,Math,
 Drive2Hire:{},matchMedia:()=>({matches:false}),
 setTimeout(fn,ms){timers.push({fn,ms});return timers.length;},clearTimeout(){},
 chrome:{storage:{local:{get:async()=>{storageReads++;return {installationMeta:{tourSeenAt:'already-completed'}};}}}},
 document:{addEventListener(name,fn){callbacks[name]=fn;},getElementById(id){return id==='brand-intro'?splash:id==='tab-home'?{click(){homes++;}}:null;}}
});
vm.runInContext(fs.readFileSync('extension/side_panel/onboarding.js','utf8'),ctx);
const place=ctx.Drive2Hire.tourPlacement;
for(const [anchor,card,screen] of [
 [{left:10,top:70,bottom:110,width:60},{height:200},{width:380,height:800}],
 [{left:320,top:620,bottom:660,width:50},{height:220},{width:380,height:720,topInset:130}],
 [{left:0,top:85,bottom:125,width:300},{height:160},{width:320,height:320}]
]){
 const p=place(anchor,card,screen);assert(p.left>=12&&p.left+p.width<=screen.width-12);assert(p.top>=12&&p.top+card.height<=screen.height-12);assert(p.top>=anchor.bottom+12||p.top+card.height<=anchor.top-12,'Guide must not cover its target');
}
(async()=>{
 let readyLocal;ctx.Drive2Hire.localReady=new Promise(resolve=>readyLocal=resolve);
 let readyView;ctx.Drive2Hire.initialViewReady=new Promise(resolve=>readyView=resolve);
 callbacks.DOMContentLoaded();assert.equal(timers[0].ms,850);assert.equal(removed,0);
 timers.shift().fn();assert.equal(timers.length,0,'Do not fade the logo before the workspace is ready');
 await Promise.resolve();assert.equal(removed,0,'Keep the logo until local workspace initialization finishes');assert.equal(homes,0);readyLocal();
 await Promise.resolve();await Promise.resolve();assert.equal(removed,0,'Do not reveal a partially rendered Home view');readyView();
 await new Promise(resolve=>setImmediate(resolve));assert.equal(timers[0].ms,180);timers.shift().fn();
 await ctx.Drive2Hire.startupReady;await Promise.resolve();assert.equal(removed,1);assert.equal(homes,0,'Startup must not trigger another Home render');assert.equal(storageReads,1);
 console.log('8 startup and anchored-tour checks passed');
})().catch(e=>{console.error(e);process.exitCode=1;});

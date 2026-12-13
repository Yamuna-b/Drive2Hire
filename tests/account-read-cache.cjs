const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let owner=1,calls=0;
const ctx=vm.createContext({console,Date,Map,Set,FormData,AbortSignal,TypeError,location:{protocol:'http:',origin:'http://local'},document:{addEventListener(){},getElementById(){return null;}},chrome:{storage:{local:{get:async()=>({profile:{id:owner,provider:'google',signedIn:true}})},session:{get:async()=>({backendSession:{access_token:'test-'+owner}})},onChanged:{addListener(){}}}},fetch:async()=>{calls++;return {ok:true,json:async()=>({owner,revision:calls})};}});
vm.runInContext(fs.readFileSync('extension/side_panel/account-client.js','utf8'),ctx);
(async()=>{
 const a=await ctx.Drive2Hire.api('/opportunities/filters');const b=await ctx.Drive2Hire.api('/opportunities/filters');assert.equal(a.revision,b.revision);assert.equal(calls,1,'Revisiting a read reuses the short cache');
 await ctx.Drive2Hire.api('/opportunities/filters',{method:'PUT',body:'{}'});const c=await ctx.Drive2Hire.api('/opportunities/filters');assert.equal(calls,3,'A write invalidates prior reads');
 owner=2;assert.equal((await ctx.Drive2Hire.api('/opportunities/filters')).owner,2);assert.equal(calls,4,'Different account cannot use another account cache');
 await ctx.Drive2Hire.api('/opportunities/queue');await ctx.Drive2Hire.api('/opportunities/queue');assert.equal(calls,6,'Execution-sensitive queue reads are never cached');
 console.log('Passed read-cache reuse, write invalidation, account isolation, fresh queue reads.');
})().catch(e=>{console.error(e);process.exitCode=1;});

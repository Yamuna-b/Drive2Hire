// Synthetic PDF bytes verify preservation, not a native PDF-viewer success claim.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let revoked,bytes;const children=[];const ctx=vm.createContext({atob,Uint8Array,Blob,URL:{createObjectURL:blob=>{bytes=blob;return 'blob:fixture';},revokeObjectURL:url=>revoked=url},window:{document:{createElement:tag=>({tag,setAttribute(){},append(){}})}}});
vm.runInContext(fs.readFileSync('extension/side_panel/resume-preview.js','utf8'),ctx);
const raw=Buffer.from('%PDF-1.4\nOriginal test bytes');const doc={filename:'original.pdf',mime_type:'application/pdf',bytes_base64:raw.toString('base64'),content:'Readable preview'};
const cleanup=ctx.Drive2HireResumePreview.mount({append(...nodes){children.push(...nodes);}},doc);const link=children.find(n=>n.tag==='a');assert(link);assert.equal(link.target,'_blank');assert.equal(link.href,'blob:fixture');
(async()=>{assert.deepEqual(Buffer.from(await bytes.arrayBuffer()),raw);cleanup();assert.equal(revoked,'blob:fixture');console.log('Original PDF bytes preserved in local viewer link; object URL is released');})().catch(e=>{console.error(e);process.exitCode=1;});

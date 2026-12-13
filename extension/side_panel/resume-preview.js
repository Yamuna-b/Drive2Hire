// Local printable content preview. No remote renderer, script, or analytics.
(() => {
 const escape=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 function html(document){
  const lines=String(document.content||'').split(/\r?\n/);const heading=lines.shift()||'Resume';
  return '<!doctype html><html><head><meta charset="utf-8"><meta name="referrer" content="no-referrer"><title>'+escape(document.filename||'Resume')+'</title><style>@page{size:A4;margin:18mm}*{box-sizing:border-box}body{max-width:180mm;margin:20px auto;padding:16px;font:11pt/1.5 Arial,sans-serif;color:#111;background:white;overflow-wrap:anywhere}h1{font-size:22pt;line-height:1.2;margin:0 0 12px}h2{font-size:12pt;margin:18px 0 7px;break-after:avoid}p{margin:0 0 6px;white-space:pre-wrap}@media print{body{max-width:none;padding:0;margin:0}h1,h2{break-after:avoid}}</style></head><body><h1>'+escape(heading)+'</h1>'+lines.map(line=>['Education','Skills','Projects'].includes(line)?'<h2>'+escape(line)+'</h2>':'<p>'+escape(line)+'</p>').join('')+'</body></html>';
 }
 function originalBytes(document){return Uint8Array.from(atob(document.bytes_base64||''),c=>c.charCodeAt(0));}
 function mount(parent,document){
  let originalUrl=null;
  if(document.mime_type==='application/pdf'&&document.bytes_base64){
   originalUrl=URL.createObjectURL(new Blob([originalBytes(document)],{type:'application/pdf'}));
   const original=window.document.createElement('a');original.textContent='Open original PDF with its layout';original.href=originalUrl;original.target='_blank';original.rel='noopener noreferrer';original.className='btn';parent.append(original);
  }
  const frame=window.document.createElement('iframe');frame.title='Resume content preview';frame.className='resume-print-preview';frame.setAttribute('sandbox','allow-same-origin allow-modals');
  const note=window.document.createElement('p');note.textContent='Content preview. Original Word/PDF layout may differ. To use a printed PDF, attach that file before confirming materials.';
  const print=window.document.createElement('button');print.type='button';print.className='btn';print.textContent='Print / save as PDF';print.disabled=true;frame.onload=()=>{print.disabled=false;};print.onclick=()=>frame.contentWindow.print();frame.srcdoc=html(document);parent.append(note,frame,print);return ()=>{if(originalUrl)URL.revokeObjectURL(originalUrl);};
 }
 globalThis.Drive2HireResumePreview={html,mount,originalBytes};
})();

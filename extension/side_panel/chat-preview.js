document.addEventListener('DOMContentLoaded',async()=>{
 const start=document.getElementById('start-chat'),status=document.getElementById('preview-status');
 const launch=async()=>{start.disabled=true;document.body.classList.add('conversation-open');try{const result=await Drive2Hire.startSkillCheck(['Python','SQL'],{payload:{title:'Demo Python / SQL role',company:'Review preview'},page_url:'demo-chat-preview'},{review:true});status.textContent=result?'Answers saved to this demo workspace.':'Chat closed.';}catch(e){status.textContent=e.message;}finally{start.disabled=false;document.body.classList.remove('conversation-open');}};
 start.onclick=launch;
 try{await Drive2Hire.reviewReady;start.disabled=false;status.textContent='Ready.';launch();}catch(e){status.textContent=e.message;}
});

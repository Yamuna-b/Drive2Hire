// User-initiated dictation, with short recording fallback and explicit consent.
(() => {
 const errors={
  'not-allowed':'Allow microphone access in Chrome and Windows microphone privacy settings, then try again.',
  NotAllowedError:'Allow microphone access in Chrome and Windows microphone privacy settings, then try again.',
  'audio-capture':'No microphone was found. Connect one and select it in Chrome’s microphone settings.',
  NotFoundError:'No microphone was found. Connect one and select it in Chrome’s microphone settings.',
  NotReadableError:'Your microphone is busy. Close other recording apps and try again.',
  'no-speech':'No speech was heard. Try again and speak closer to the microphone.',
  network:'Live dictation is unavailable. Use Record answer instead.',
  'service-not-allowed':'Live dictation is unavailable. Use Record answer instead.'
 };
 function mount({container,answer,status,language,tr}){
  const Speech=globalThis.SpeechRecognition||globalThis.webkitSpeechRecognition;
  const canRecord=Boolean(globalThis.navigator?.mediaDevices?.getUserMedia&&globalThis.MediaRecorder);
  if(!Speech&&!canRecord){status.textContent='Voice input needs desktop Chrome with microphone access.';return ()=>{};}
  const button=document.createElement('button');button.type='button';button.textContent=tr('Use microphone');container.append(button);
  let recognition,recorder,stream,timer,closed=false,recordMode=!Speech,busy=false;
  const release=()=>{clearTimeout(timer);stream?.getTracks().forEach(t=>t.stop());stream=null;};
  const reset=()=>{busy=false;button.disabled=false;button.textContent=tr(recordMode?'Record answer':'Use microphone');};
  const fail=error=>{const code=error.error||error.name;status.textContent=tr(errors[code]||'Voice input could not start. Check microphone access in Chrome.');if(['network','service-not-allowed'].includes(code)&&canRecord)recordMode=true;reset();};
  button.onclick=async()=>{
   if(busy)return;
   if(recognition){recognition.stop();return;}
   if(recorder?.state==='recording'){recorder.stop();return;}
   if(!confirm(tr(recordMode?'Record up to 60 seconds and send the audio to Google for transcription?':'Voice recognition may send audio to your browser’s speech service. Start microphone?')))return;
   busy=true;button.disabled=true;status.textContent='';
   try{
    if(!navigator.mediaDevices?.getUserMedia)throw {name:'NotAllowedError'};
    stream=await navigator.mediaDevices.getUserMedia({audio:true});
    if(closed){release();return;}
    if(recordMode){
     const mime=['audio/webm;codecs=opus','audio/ogg;codecs=opus','audio/mp4'].find(t=>MediaRecorder.isTypeSupported(t));
     if(!mime)throw {name:'NotSupportedError'};
     const chunks=[];let bytes=0;recorder=new MediaRecorder(stream,{mimeType:mime});
     recorder.ondataavailable=e=>{chunks.push(e.data);bytes+=e.data.size;if(bytes>4*1024*1024&&recorder.state==='recording')recorder.stop();};
     recorder.onerror=event=>{release();fail(event.error||event);};
     recorder.onstop=async()=>{release();if(closed)return;busy=true;button.disabled=true;button.textContent=tr('Transcribing…');
      try{const recording=new Blob(chunks,{type:mime.split(';')[0]});const out=await Drive2Hire.api('/practice/transcribe?language='+encodeURIComponent(language()),{method:'POST',body:recording,headers:{'Content-Type':recording.type,'X-Audio-Consent':'true'},signal:AbortSignal.timeout(40000)});if(!closed){if(out.transcript.trim())answer.value=(answer.value+' '+out.transcript).trim().slice(0,3000);else status.textContent=tr(errors['no-speech']);}}
      catch(error){if(!closed)status.textContent=error.message;}finally{reset();}
     };
     recorder.start(1000);timer=setTimeout(()=>{if(recorder.state==='recording')recorder.stop();},60000);busy=false;button.disabled=false;button.textContent=tr('Stop microphone');status.textContent=tr('Recording…');
    }else{
     release();recognition=new Speech();recognition.lang=({Tamil:'ta-IN',Hindi:'hi-IN',Telugu:'te-IN',Bengali:'bn-IN'})[language()]||'en-IN';recognition.interimResults=false;
     recognition.onresult=e=>{answer.value=(answer.value+' '+e.results[0][0].transcript).trim().slice(0,3000);};
     recognition.onerror=fail;recognition.onend=()=>{recognition=null;reset();};recognition.start();busy=false;button.disabled=false;button.textContent=tr('Stop microphone');
    }
   }catch(error){release();recognition=null;fail(error);}
  };
  return ()=>{closed=true;recognition?.abort();if(recorder?.state==='recording')recorder.stop();release();};
 }
 globalThis.Drive2HireVoice={mount,errors};
})();

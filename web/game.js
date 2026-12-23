'use strict';
const $=id=>document.getElementById(id);
const icons={
 torch:'M14 2 4 14h7l-1 8 10-12h-7z',
 expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
 mute:'M11 4 5 9H2v6h3l6 5z M16 9l6 6m0-6-6 6',
 volume:'M11 4 5 9H2v6h3l6 5z M15 8q4 4 0 8m3-11q7 7 0 14',
 power:'M12 2v10M6 5a9 9 0 1 0 12 0',
 print:'M6 8V3h12v5M6 17H2V8h20v9h-4M6 14h12v7H6zM18 11h.2',
 cam:'M3 7h4l2-3h6l2 3h4q1 0 1 1v11H2V8q0-1 1-1M16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
 plus:'M5 12h14M12 5v14',minus:'M5 12h14',close:'M5 5l14 14M5 19 19 5'
};
function icon(el,name){
 el.querySelector('svg')?.remove();
 el.insertAdjacentHTML('afterbegin','<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[name]+'"/></svg>');
}
document.querySelectorAll('[data-icon]').forEach(el=>icon(el,el.dataset.icon));
let lang=navigator.language?.toLowerCase().startsWith('fr')?'fr':'en';
try{
 const saved=localStorage.phasmeLanguage;
 if(saved==='fr'||saved==='en')lang=saved;
}catch{}
const t=(fr,en)=>lang==='fr'?fr:en;
function soundLabel(){
 const label=sound?t('Couper le son','Mute'):t('Activer le son','Enable sound');
 $('sound').setAttribute('aria-label',label);
 $('sound').title=label;
}
function localize(){
 document.documentElement.lang=lang;
 document.title='Pocket Dimensional 1000 — '+t('Détecteur de résonance','Resonance Camera');
 $('language').textContent=t('EN','FR');
 const names={
  language:t('Switch to English','Passer en français'),
  capture:t('Capturer l’image (Espace)','Capture image (Space)'),
  power:t('Marche ou arrêt','Power on or off'),plus:t('Zoom avant','Zoom in'),
  minus:t('Zoom arrière','Zoom out'),back:t('Réinitialiser le zoom','Reset zoom'),
  mode:t('Changer de langue (M)','Switch language (M)'),print:t('Tirage thermique','Thermal print'),
  close:t('Fermer','Close')
 };
 for(const [id,label] of Object.entries(names)){
  $(id).setAttribute('aria-label',label);$(id).title=label;
 }
 displayLabel();
 soundLabel();torchLabel();
 $('shell').alt=t('Dos du Pocket Dimensional 1000','Back of the Pocket Dimensional 1000');
 $('band').textContent=t('RÉSONANCE DIMENSIONNELLE','DIMENSIONAL RESONANCE');
 if(review){if(review.dots)showProcessing();else showAnalysis();return}
 if(cameraState==='ready'){
  noticeUntil=0;setAction(t('Capturer l’image','Capture image'));status();
  if(engine&&!dialog.open&&detector.last!==null)showPreview();
 }else showPrompt();
}
$('language').onclick=()=>{
 lang=t('en','fr');
 try{localStorage.phasmeLanguage=lang}catch{}
 localize();
};
const video=document.querySelector('video'),dialog=$('modal');
const view=$('view').getContext('2d',{willReadFrequently:true});
const sample=document.createElement('canvas');
sample.width=320;sample.height=240;
const sampler=sample.getContext('2d',{willReadFrequently:true});

// Keep original pixels off-screen. Only the LCD uses the false-colour LUT.
const raw=document.createElement('canvas');
raw.width=640;raw.height=480;
const input=raw.getContext('2d',{willReadFrequently:true});
const display=view.createImageData(320,240);
function displayLabel(){
 const big=document.body.classList.contains('large');
 $('expand').textContent=big?t('Voir le boîtier','Show camera body'):t('Agrandir le viseur','Enlarge viewfinder');
 $('expand').setAttribute('aria-pressed',String(big));
 icon($('expand'),'expand');
}
$('expand').onclick=()=>{
 document.body.classList.toggle('large',!document.body.classList.contains('large'));
 displayLabel();
};
function showPreview(){
 const pixel=display.data;
 const lcd=new Uint16Array(engine.memory.buffer,engine.lcd(x,y,resonance|(bandIndex<<8),lang==='fr'),320*240);
 detector.draw(lcd);
 renderPanel(lcd,pixel);
 view.putImageData(display,0,0);
}
function measure(){
 let sum=0,squares=0,edges=0;
 for(let j=y-32;j<y+32;j++)for(let i=x-32;i<x+32;i++){
  const k=j*320+i,v=yPlane[k];
  sum+=v;squares+=v*v;
  const g=Math.abs(yPlane[k+1]-yPlane[k-1])+Math.abs(yPlane[k+320]-yPlane[k-320]);
  if(g>=38)edges++;
 }
 const mean=sum/4096;
 return {density:edges*100/4096,mean,sigma:Math.sqrt(Math.max(0,squares/4096-mean*mean))};
}
// Only language persists. Retire measurements from earlier versions.
try{localStorage.removeItem('phasmeMeasurements');localStorage.removeItem('phasme')}catch{}
const anchoring=density=>Math.sqrt(100*density);
const decimal=value=>value.toFixed(1).replace('.',t(',','.'));
function signature(m){
 return {
  anchor:anchoring(m.density),
  shift:Math.round((m.mean/255-.5)*240)/10,
  pulse:2*m.sigma,
  planes:1+Number(m.links)
 };
}
function stats(m){
 const {anchor,shift,pulse,planes}=signature(m);
 const sign=shift<0?'−':shift>0?'+':'';
 const readings=[
  [t('Ancrage terrestre','Earth tether'),t('Ancrage','Tether'),decimal(anchor)+' %'],
  [t('Dérive temporelle','Temporal drift'),t('Dérive','Drift'),sign+decimal(Math.abs(shift))+' s'],
  [t('Pouls tachyonique','Tachyon pulse'),t('Pouls','Pulse'),decimal(pulse)+' Hz'],
  [t('Ubiquité','Ubiquity'),t('Ubiquité','Ubiquity'),planes]
 ];
 return '<dl class="stats">'+readings.map(([label,short,value])=>
  `<dt title="${label}" aria-label="${label}">${short}</dt><dd>${value}</dd>`).join('')+'</dl>';
}
// V,U means for the same four 2 × 2 samples per tile as the 211646 NV21 capture.
// Always use the actual photo before the viewfinder palette and filament pass.
function sampleChroma(data,lum,vu){
 let n=0;
 for(let y=0;y<480;y+=16)for(let x=0;x<640;x+=16){
  let r=0,b=0;
  for(const j of [4,5,10,11])for(const i of [4,5,10,11]){
   const k=(y+j)*640+x+i;
   r+=data[4*k]-lum[k];b+=data[4*k+2]-lum[k];
  }
  vu[n++]=128+Math.trunc(r*182/4096);
  vu[n++]=128+Math.trunc(b*144/4096);
 }
}
const x=160,y=120;
const detector=new Resonance();
let review=null,expiry,processingTimer;
const reviewLCD=new Uint16Array(320*240);
function resetLock(){
 detector.reset();
 bandIndex=resonance=0;
}
let resonance=0,engine,ptr,yPlane,zoom=1,stream,request=0,on=true;
let bandIndex=0,shots=0,noticeUntil=0,audio,sound=false;
let fadeTimer,voice,nextPulse=0,nextContact=0;
let printerBuffer,printerLoad;
function loadPrinter(){
 const url=document.documentElement.dataset?.printerAudio;
 if(!url||!audio||printerLoad)return;
 printerLoad=fetch(url).then(response=>{
  if(!response.ok)throw Error('Missing audio');
  return response.arrayBuffer();
 }).then(bytes=>audio.decodeAudioData(bytes)).then(buffer=>{
  if(buffer.duration>0)printerBuffer=buffer;
 }).catch(()=>{printerLoad=null});
}
function silence(){
 if(voice){voice.stop();voice=null}
}
function playBuffer(buffer){
 silence();
 voice=audio.createBufferSource();
 voice.buffer=buffer;
 voice.connect(audio.destination);
 voice.start();
}
function playCue(cue){
 if(!audio||!sound||!engine||document.hidden)return;
 const n=engine.synth(cue,resonance);
 const pcm=new Int16Array(engine.memory.buffer,engine.audio_buffer(),n);
 const buffer=audio.createBuffer(1,n,8000),data=buffer.getChannelData(0);
 for(let i=0;i<n;i++)data[i]=pcm[i]/32768;
 playBuffer(buffer);
}
function startFeed(){
 // Freeze the sound selection for the entire print, even if decoding finishes late.
 const sample=printerBuffer;
 const duration=sample?Math.round(sample.duration*1000):1600;
 const ticket=shots;
 const delay=240;
 dialog.style.setProperty?.('--feed-time',duration+'ms');
 dialog.style.setProperty?.('--shutter-time',delay+'ms');
 if(sound){
  for(let k=0;k<(sample?1:4);k++){
   setTimeout(()=>{
    if(!sound||document.hidden||!dialog.open||shots!==ticket)return;
    if(sample)playBuffer(sample);
    else playCue(3);
   },delay+400*k);
  }
 }
 return Date.now()+delay+duration;
}
function scanSound(next){
 if(!sound||document.hidden)return;
 const now=Date.now();
 if(next&&!bandIndex&&now>=nextContact){
  playCue(1);nextContact=now+1100;nextPulse=now+1050;
 }else if(now>=nextPulse&&resonance>3){
  playCue(0);nextPulse=now+1750-12*resonance;
 }
}
$('sound').onclick=async()=>{
 if(sound){sound=false;silence()}
 else{
  try{
   audio??=new (window.AudioContext||window.webkitAudioContext)();
   await audio.resume();sound=true;loadPrinter();
   playCue(bandIndex?1:0);nextPulse=Date.now()+1000;
  }catch{hint(t('Son indisponible sur cet appareil.','Audio unavailable on this device.'));return}
 }
 icon($('sound'),sound?'volume':'mute');
 soundLabel();
};
function hint(msg,duration=2500){
 $('hint').textContent=msg;noticeUntil=Date.now()+duration;
}
function updateText(id,value){
 const el=$(id);
 if(el.textContent!==value)el.textContent=value;
}
function status(){
 $('screen').classList.toggle('found',!!bandIndex);
 updateShutter();
 updateText('state',bandIndex?t('PRÉSENCE DÉTECTÉE','PRESENCE DETECTED'):t('RECHERCHE','SCANNING'));
 updateText('percent',resonance+' %');
 if(Date.now()>noticeUntil)updateText('hint',bandIndex?
  t('Présence détectée. Déclenchez maintenant.','Presence detected. Capture now.'):
  detector.standing?t('Gardez la cible au centre une seconde.','Hold steady for one second.'):
  t('Centrez un détail isolé, comme une branche sur le ciel.','Centre a detail that stands out, like a branch against the sky.'));
}
function gray(ctx,w,h){
 const image=ctx.getImageData(0,0,w,h),data=image.data;
 for(let i=0,j=0;i<data.length;i+=4,j++){
  yPlane[j]=(data[i]*77+data[i+1]*150+data[i+2]*29)>>8;
 }
 return image;
}
// Follow the decoder. A stalled video must never accumulate a lock.
function followVideo(id){
 let lastTime=-1;
 function next(now,metadata){
  if(id!==request||!stream)return;
  schedule();
  const time=metadata?.mediaTime??video.currentTime;
  if(time===lastTime||document.hidden||review||dialog.open)return;
  lastTime=time;
  frame();
 }
 function schedule(){
  if(video.requestVideoFrameCallback)video.requestVideoFrameCallback(next);
  else window.requestAnimationFrame(next);
 }
 schedule();
}
let torchOn=false,torchBusy=false;
function torchLabel(){
 const label=torchOn?t('Éteindre la lampe','Turn off flashlight'):t('Allumer la lampe','Turn on flashlight');
 const button=$('torch');
 button.setAttribute('aria-pressed',String(torchOn));
 button.setAttribute('aria-label',label);
 button.title=label;
 button.disabled=torchBusy||!!review;
}
async function setTorch(enabled){
 const track=stream?.getVideoTracks()[0],id=request;
 if(!track||torchBusy||torchOn===enabled)return;
 torchBusy=true;torchLabel();
 try{
  await track.applyConstraints({advanced:[{torch:enabled}]});
  if(request!==id)return;
  torchOn=track.getSettings?.().torch??enabled;
  if(torchOn!==enabled)throw Error('Torch setting ignored');
  if(!review){resetLock();status()}
 }catch{
  if(request!==id)return;
  if(!enabled){
   // A driver refusing to release the light must lose the stream.
   stop();cameraState='paused';showPrompt();
  }else hint(t('Lampe indisponible.','Flashlight unavailable.'));
 }finally{
  if(request===id){
   torchBusy=false;torchLabel();
   if(enabled&&torchOn&&(document.hidden||review||dialog.open))setTorch(false);
  }
 }
}
$('torch').onclick=()=>setTorch(!torchOn);
function frame(){
 if(review||!engine||dialog.open||cameraState!=='ready'||!stream)return;
 if(document.hidden||video.readyState<2||video.paused||!video.videoWidth||!video.videoHeight){resetLock();status();return}
 const w=video.videoWidth,h=video.videoHeight;
 const width=Math.min(w,h*4/3)/zoom,height=width*.75;
 input.drawImage(video,(w-width)/2,(h-height)/2,width,height,0,0,640,480);
 sampler.drawImage(raw,0,0,320,240);
 gray(sampler,320,240);
 const result=engine.scan(ptr,320,x,y);
 detector.update(yPlane,result,performance.now());
 resonance=detector.strength;
 const next=detector.band;
 scanSound(next);
 bandIndex=next;showPreview();status();
}
function changeZoom(d){
 if(cameraState!=='ready')return;
 const next=Math.min(3,Math.max(1,zoom+d));
 if(next!==zoom)resetLock();
 zoom=next;
 hint('Zoom × '+decimal(zoom),1000);frame();
}
$('plus').onclick=()=>changeZoom(.5);
$('minus').onclick=()=>changeZoom(-.5);
let pending=false,cameraState='pending',failure='';
function stop(){
 if(review)clearReview(true);
 silence();
 request++;pending=false;
 torchOn=torchBusy=false;$('torch').hidden=true;torchLabel();
 stream?.getTracks().forEach(t=>t.stop());stream=null;video.srcObject=null;
 view.clearRect(0,0,320,240);input.clearRect(0,0,640,480);resetLock();
 $('action').classList.remove('ready','shutter');
 for(const id of ['capture','print'])$(id).disabled=true;
 $('screen').classList.remove('found');
}
function canCapture(){
 return cameraState==='ready'&&!!stream&&video.readyState>=2&&!video.paused&&
  !dialog.open&&!document.hidden&&!!engine&&bandIndex>0&&performance.now()-detector.last<=350;
}
function updateShutter(){
 const enabled=canCapture();
 $('action').classList.toggle('ready',enabled);
 for(const id of ['action','capture','print'])$(id).disabled=!enabled;
}
function setAction(label){
 const shutter=cameraState==='ready';
 $('action').textContent=label;
 $('action').classList.toggle('shutter',shutter);
 if(shutter)updateShutter();
 else{
  $('action').disabled=pending;
  icon($('action'),'cam');
 }
}
function showPrompt(){
 const reason={
  NotAllowedError:t('Autorisez la caméra dans les réglages du site, puis réessayez dans Safari ou Chrome.','Allow camera access in site settings, then retry in Safari or Chrome.'),
  NotFoundError:t('Aucune caméra détectée. Vérifiez votre appareil.','No camera detected. Check your device.'),
  NotReadableError:t('Fermez les autres applications utilisant la caméra, puis réessayez.','Close other apps using your camera, then retry.'),
  Unsupported:t('Ouvrez ce lien directement dans Safari ou Chrome pour utiliser la caméra.','Open this link directly in Safari or Chrome to use the camera.')
 }[failure]||t('Relancez la caméra dans le navigateur du téléphone.','Restart the camera in your phone’s browser.');
 const messages={
  pending:[t('En attente d’accès…','Waiting for access…'),t('Autorisez la caméra pour explorer les alentours.','Allow camera access to scan your surroundings.'),t('Connexion…','Connecting…')],
  failed:[t('Caméra indisponible','Camera unavailable'),reason,t('Réessayer','Retry')],
  off:['',t('Appareil éteint. Appuyez sur ⏻ pour le rallumer.','Camera off. Press ⏻ to turn it on.'),t('Allumer','Power on')],
  paused:[t('Caméra en pause','Camera paused'),t('Relancez la caméra pour reprendre la chasse.','Restart your camera to resume the hunt.'),t('Activer la caméra','Start camera')],
  load:[t('Erreur de chargement','Loading error'),t('Rechargez la page via HTTPS.','Reload the page over HTTPS.'),t('Recharger','Reload')]
 };
 const [message,detail,button]=messages[cameraState];
 $('expand').hidden=true;document.body.classList.remove('large');displayLabel();
 $('screen').classList.add('waiting');
 $('screen').dataset.message=message;
 $('state').textContent=t('CAMÉRA','CAMERA');
 setAction(button);hint(detail);
}
function cameraFailure(error){
 stop();failure=error.name;cameraState='failed';showPrompt();
}
async function startCamera(){
 if(cameraState==='load'){location.reload();return}
 if(pending||stream)return;
 stop();on=true;document.body.classList.remove('off');
 pending=true;cameraState='pending';showPrompt();
 const id=request;
 try{
  if(!navigator.mediaDevices?.getUserMedia){cameraFailure({name:'Unsupported'});return}
  const camera=await navigator.mediaDevices.getUserMedia({
   audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:1280},height:{ideal:960},frameRate:{ideal:30}}
  });
  if(request!==id){camera.getTracks().forEach(t=>t.stop());return}
  stream=camera;
  const track=stream.getVideoTracks()[0];
  track.onended=()=>{if(id===request)cameraFailure({name:'Ended'})};
  video.muted=true;video.playsInline=true;video.srcObject=stream;
  await video.play();
  if(request!==id)return;
  pending=false;cameraState='ready';
  $('expand').hidden=false;
  try{
   $('torch').hidden=!(track.getCapabilities?.().torch&&track.applyConstraints);
  }catch{$('torch').hidden=true}
  followVideo(id);
  $('screen').classList.remove('waiting');
  setAction(t('Capturer l’image','Capture image'));
  noticeUntil=0;zoom=1;frame();
 }catch(error){if(request===id)cameraFailure(error)}
}
$('mode').onclick=()=>$('language').click();
$('back').onclick=()=>{
 if(review){discard();return}
 if(!on)return;
 if(zoom!==1)resetLock();
 zoom=1;frame();
 if(!stream)startCamera();
};
$('power').onclick=()=>{
 if(!on){startCamera();return}
 if(cameraState==='load')return;
 stop();engine?.forget();on=false;document.body.classList.add('off');
 cameraState='off';showPrompt();
};
document.addEventListener('visibilitychange',()=>{
 if(document.hidden)setTorch(false);
 if(review){if(Date.now()>=review.until)discard();return}
 if(cameraState==='ready'){resetLock();status();frame()}
});
window.addEventListener('pagehide',()=>{
 if(on&&cameraState!=='load'){
  stop();cameraState='paused';showPrompt();
 }
});
function modal(html,paper=false){
 dialog.classList.toggle('paper',paper);$('content').innerHTML=html;dialog.showModal();
}
$('close').onclick=()=>dialog.close();
dialog.onclose=()=>{
 clearInterval(fadeTimer);silence();$('content').replaceChildren();resetLock();frame();
};
function recordFamily(shot){
 // One independent flag per discovered ID, shared across tabs. No camera data.
 shot.id=shot.m.links&&engine.species?.();
 if(!shot.id||shot.id>237)return;
 const key='pd1000.v1.'+shot.id;
 try{
  const known=localStorage.getItem(key)==='1';
  if(!known)localStorage.setItem(key,'1');
  if(localStorage.getItem(key)!=='1')return;
  shot.discovery=known?'known':'new';
  let count=0;
  for(let id=1;id<=237;id++)if(localStorage.getItem('pd1000.v1.'+id)==='1')count++;
  shot.count=count;
 }catch{} // Browser blocked persistence.
}
function statusText(shot){
 if(!shot.id)return t('SIGNAL CAPTURÉ','SIGNAL CAPTURED');
 return shot.discovery==='new'?t('NOUVELLE','NEW'):shot.discovery==='known'?t('CONNUE','KNOWN'):t('NON SAUVÉE','UNSAVED');
}
function familyName(shot){
 if(!shot.id)return '';
 const bytes=new Uint8Array(engine.memory.buffer,engine.codename(shot.id,lang==='fr'),24);
 return String.fromCharCode(...bytes.slice(0,bytes.indexOf(0))).replaceAll('@','É');
}
function showProcessing(){
 const first=t('DISCRÉTISATION','DIMENSION'),second=t('DIMENSIONNELLE','DISCRETIZATION');
 rect(reviewLCD,0,0,320,52,0x0044);
 lcdText(reviewLCD,160-first.length*6,8,first,0xbfe9);
 const left=160-(second.length+3)*6;
 lcdText(reviewLCD,left,30,second,0xbfe9);
 lcdText(reviewLCD,left+second.length*12,30,'.'.repeat(review.dots),0x5fff);
 renderPanel(reviewLCD,display.data);
 view.putImageData(display,0,0);
 $('state').textContent=first+' '+second;
 $('hint').textContent=t('Discrétisation dimensionnelle…','Dimension discretization…');
 $('action').textContent=t('Analyse en cours','Analysing');
}
function beginProcessing(){
 // Preserve the locked LCD before the engine reuses the luma buffer.
 reviewLCD.set(new Uint16Array(engine.memory.buffer,engine.lcd(x,y,resonance|(bandIndex<<8),lang==='fr'),320*240));
 detector.draw(reviewLCD);
 for(const id of ['capture','print','action'])$(id).disabled=true;
 $('action').classList.remove('ready');
 showProcessing();
 const shot=review;
 function advance(){
  if(shot!==review)return;
  if(shot.dots===1){
   const frame=gray(input,640,480);
   if(!landmarks&&engine.encounter_color){
    const address=engine.chroma_buffer(),vu=new Uint8Array(engine.memory.buffer,address,2400);
    sampleChroma(frame.data,yPlane,vu);
    shot.m.links=engine.encounter_color(ptr,bandIndex,address);
    vu.fill(0);
   }else shot.m.links=engine.encounter(ptr,2,x,y,bandIndex);
  }
  if(shot.dots<3){
   shot.dots++;
   showProcessing();
   processingTimer=setTimeout(advance,250);
   return;
  }
  if(!shot.m.links){discard();hint(t('Signal perdu. Visez à nouveau.','Signal lost. Aim again.'));return}
  recordFamily(shot);
  shot.dots=0;
  shot.until=Date.now()+60000;
  for(const id of ['capture','print','action'])$(id).disabled=false;
  $('action').classList.add('ready');
  showAnalysis();
  expiry=setTimeout(discard,60000);
 }
 processingTimer=setTimeout(advance,250);
}
function showAnalysis(){
 const {anchor,shift,pulse,planes}=signature(review.m);
 const title=statusText(review);
 const values=[
  [t('ANCRAGE','TETHER'),decimal(anchor)+' %',anchor/100],
  [t('DÉRIVE','DRIFT'),(shift>0?'+':'')+decimal(shift)+' S',.5+shift/24],
  [t('POULS','PULSE'),decimal(pulse)+' HZ',pulse/255],
  [t('UBIQUITÉ','UBIQUITY'),String(planes),Math.min(1,planes/32)]
 ];
 drawAnalysis(reviewLCD,detector,review.id?title:'',values,familyName(review),review.id,
              review.discovery==='new',t('IMPRIMER','PRINT'),review.count);
 renderPanel(reviewLCD,display.data);
 view.putImageData(display,0,0);
 $('state').textContent=title+(review.count?' · '+review.count+'/237':'');
 $('band').textContent=values.map(([k,v])=>k+' '+v).join(', ')+'. '+(review.id?'DID '+review.id+' ':'')+familyName(review);
 $('action').textContent=t('Imprimer le reçu','Print receipt');
 $('action').classList.remove('shutter');
 $('action').disabled=false;
 icon($('action'),'print');
 $('discard').textContent=t('Effacer','Discard');
 $('discard').hidden=false;
 for(const id of ['capture','print','back']){
  const label=id==='back'?$('discard').textContent:$('action').textContent;
  $(id).title=label;
  $(id).setAttribute('aria-label',label);
 }
 $('hint').textContent=t('Analyse terminée. Imprimez dans la minute pour voir la présence.','Analysis complete. Print within a minute to reveal the presence.');
}
function clearReview(undo){
 clearTimeout(processingTimer);clearTimeout(expiry);
 if(undo&&review.snapshot)new Uint8Array(engine.memory.buffer).set(review.snapshot);
 yPlane.fill(0);
 review=null;torchLabel();
 $('discard').hidden=true;
 $('plus').disabled=$('minus').disabled=false;
 resetLock();
}
function discard(){
 if(!review)return;
 clearReview(true);
 localize();frame();
}
$('discard').onclick=discard;
function shoot(){
 if(!on||!stream){startCamera();return}
 if(review){
  if(review.dots)return;
  if(Date.now()>=review.until){discard();return}
  if(!dialog.open&&!document.hidden)printReceipt();
  return;
 }
 if(!canCapture())return;
 // Freeze the two graphs and readings. Keep development off the LCD.
 const m=measure(),time=new Date();
 const snapshot=landmarks?new Uint8Array(engine.memory.buffer).slice():null;
 review={m,time,snapshot,dots:1,until:Infinity};
 setTorch(false);torchLabel();
 $('plus').disabled=$('minus').disabled=true;
 playCue(2);
 beginProcessing();
}
function printReceipt(){
 const {m}=review;
 shots++;
 const name=familyName(review);
 modal(`<div class="slot"></div><div class="feed"><div class="ticket" style="--slip:${Slip.initial.width}/384"><div id="ink">
 <canvas width="${Slip.initial.width}" height="384" id="photo"></canvas>
 <div hidden><div id="measurements"></div><b id="echo"></b></div>
 </div></div></div><p id="timer">${t('Impression en cours…','Printing…')}</p>`,true);
 const {anchor,shift,pulse,planes}=signature(m);
 Slip.paint($('photo'),Slip.initial,yPlane,lang,{
  species:name,speciesId:review.id?'DID '+review.id:'',status:review.id?statusText(review):'',
  fresh:review.discovery==='new',profiles:[detector.cols.bins,detector.rows.bins],
  tetherValue:decimal(anchor)+' %',driftValue:(shift>0?'+':'')+decimal(shift)+' S',
  pulseValue:decimal(pulse)+' HZ',ubiquityValue:String(planes)
 });
 $('measurements').innerHTML=stats(m);
 $('echo').textContent=name;
 clearReview(false);
 localize();
 const start=startFeed();
 fadeTimer=setInterval(()=>{
  const left=Math.min(60,60-(Date.now()-start)/1000);
  $('ink').style.opacity=Math.max(0,left/60)**.72;
  if(Date.now()>=start)$('timer').textContent=t('Effacement dans ','Fades in ')+Math.ceil(left)+' s';
  if(left<=0){clearInterval(fadeTimer);$("ink").parentElement.style.height=$("ink").parentElement.offsetHeight+"px";$('ink').remove();$('timer').textContent=t('Le tirage s’est effacé.','The print has faded.')}
 },200);
}
$('action').onclick=$('capture').onclick=$('print').onclick=shoot;
window.onkeydown=e=>{
 if(dialog.open)return;
 if((e.code==='KeyM'||e.key?.toLowerCase()==='m')&&!e.ctrlKey&&!e.altKey&&!e.metaKey){
  if(!e.repeat)$('mode').click();
  return;
 }
 if(review&&e.code==='Escape'){discard();return}
 if(e.code==='Space'&&e.target?.tagName!=='BUTTON'){e.preventDefault();if(!e.repeat)shoot();return}
};
// Only the explicit comparison route loads a matcher with session memory.
const landmarks=new URLSearchParams(location.search).get('engine')==='landmarks';
fetch(landmarks?'landmarks.wasm':'zone.wasm').then(r=>r.arrayBuffer()).then(b=>WebAssembly.instantiate(b)).then(module=>{
 engine=module.instance.exports;ptr=engine.buffer();

 yPlane=new Uint8Array(engine.memory.buffer,ptr,640*480);
 frame();
 setInterval(()=>{
  if(!review&&!dialog.open&&cameraState==='ready'&&detector.last!==null&&performance.now()-detector.last>350){
   resetLock();status();showPreview();
  }
 },150);
}).catch(()=>{stop();cameraState='load';showPrompt()});
localize();
startCamera();

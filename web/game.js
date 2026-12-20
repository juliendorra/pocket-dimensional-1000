'use strict';
const $=id=>document.getElementById(id);
const icons={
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
  minus:t('Zoom arrière','Zoom out'),back:t('Recentrer','Recenter'),
  mode:t('Changer de langue','Switch language'),print:t('Tirage thermique','Thermal print'),
  close:t('Fermer','Close')
 };
 for(const [id,label] of Object.entries(names)){
  $(id).setAttribute('aria-label',label);$(id).title=label;
 }
 soundLabel();
 $('shell').alt=t('Dos du Pocket Dimensional 1000','Back of the Pocket Dimensional 1000');
 $('band').textContent=t('RÉSONANCE DIMENSIONNELLE','DIMENSIONAL RESONANCE');
 if(cameraState==='ready'){
  noticeUntil=0;setAction(t('Capturer l’image','Capture image'));status();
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
const wave=$('wave').getContext('2d');
// Keep original pixels off-screen. Only the LCD uses the false-colour LUT.
const raw=document.createElement('canvas');
raw.width=640;raw.height=480;
const input=raw.getContext('2d',{willReadFrequently:true});
const display=view.createImageData(320,240);
const palette=new Uint32Array(256);
function showPreview(){
 const pixel=display.data;
 for(let i=0;i<320*240;i++){
  const rgb=palette[yPlane[i]],j=i*4;
  pixel[j]=rgb>>>16;pixel[j+1]=(rgb>>>8)&255;pixel[j+2]=rgb&255;pixel[j+3]=255;
 }
 sampler.putImageData(display,0,0);
 view.drawImage(sample,0,0,640,480);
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
 return '<dl class="stats"><dt>'+t('Ancrage terrestre','Earth tether')+'</dt><dd>'+decimal(anchor)+' %</dd>'+
 '<dt>'+t('Dérive temporelle','Temporal drift')+'</dt><dd>'+sign+decimal(Math.abs(shift))+' s</dd>'+
 '<dt>'+t('Pouls tachyonique','Tachyon pulse')+'</dt><dd>'+decimal(pulse)+' Hz</dd>'+
 '<dt>'+t('Ubiquité','Ubiquity')+'</dt><dd>'+planes+(planes===1?t(' plan',' plane'):t(' plans',' planes'))+'</dd></dl>';
}
let resonance=0,engine,ptr,yPlane,x=160,y=120,zoom=1,stream,request=0,on=true;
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
function status(){
 $('screen').classList.toggle('found',!!bandIndex);
 updateShutter();
 $('state').textContent=bandIndex?t('PRÉSENCE DÉTECTÉE','PRESENCE DETECTED'):t('RECHERCHE','SCANNING');
 $('percent').textContent=resonance+' %';
 if(Date.now()>noticeUntil)$('hint').textContent=bandIndex?
  t('Présence détectée. Déclenchez maintenant.','Presence detected. Capture now.'):
  t('Visez des feuillages, un tissu ou des contours nets.','Aim at foliage, fabric or sharp edges.');
}
function drawWave(){
 wave.clearRect(0,0,640,64);
 wave.fillStyle='#87faff';
 for(let i=0;i<160;i++){
  const p=Math.floor((i+.5)*2),offset=(Math.min(239,y)*320+p);
  let edge=Math.abs(yPlane[offset+1]-yPlane[offset-1]);
  const h=Math.min(62,3+Math.sqrt(edge)*4.5);
  wave.fillRect(i*4,32-h/2,2,h);
 }
}
function gray(ctx,w,h){
 const image=ctx.getImageData(0,0,w,h),data=image.data;
 for(let i=0,j=0;i<data.length;i+=4,j++){
  yPlane[j]=(data[i]*77+data[i+1]*150+data[i+2]*29)>>8;
 }
 return image;
}
function frame(){
 if(!engine||dialog.open||cameraState!=='ready'||!stream)return;
 if(video.readyState<2||video.paused){bandIndex=0;status();return}
 const w=video.videoWidth,h=video.videoHeight;
 if(!w||!h)return;
 const width=Math.min(w,h*4/3)/zoom,height=width*.75;
 input.drawImage(video,(w-width)/2,(h-height)/2,width,height,0,0,640,480);
 sampler.drawImage(raw,0,0,320,240);
 gray(sampler,320,240);
 const result=engine.scan(ptr,320,x,y);
 resonance=result&255;
 const next=result>>8;
 scanSound(next);
 bandIndex=next;showPreview();status();drawWave();
}
function aim(a,b){
 x=Math.min(286,Math.max(33,Math.round(a)));
 y=Math.min(206,Math.max(33,Math.round(b)));
 $('target').style.left=x/3.2+'%';$('target').style.top=y/2.4+'%';frame();
}
function point(e){
 const r=$('screen').getBoundingClientRect();
 aim(320*(e.clientX-r.left)/r.width,240*(e.clientY-r.top)/r.height);
}
$('screen').onpointerdown=e=>{$('screen').setPointerCapture(e.pointerId);point(e)};
$('screen').onpointermove=e=>{if(e.buttons)point(e)};
function changeZoom(d){
 if(cameraState!=='ready')return;
 zoom=Math.min(3,Math.max(1,zoom+d));
 hint('Zoom × '+decimal(zoom),1000);frame();
}
$('plus').onclick=()=>changeZoom(.5);
$('minus').onclick=()=>changeZoom(-.5);
let pending=false,cameraState='pending',failure='';
function stop(){
 silence();
 request++;pending=false;
 stream?.getTracks().forEach(t=>t.stop());stream=null;video.srcObject=null;
 view.clearRect(0,0,640,480);input.clearRect(0,0,640,480);bandIndex=resonance=0;
 $('action').classList.remove('ready','shutter');
 for(const id of ['capture','print'])$(id).disabled=true;
 $('screen').classList.remove('found');
}
function canCapture(){
 return cameraState==='ready'&&!!stream&&video.readyState>=2&&!video.paused&&
  !dialog.open&&!!engine&&bandIndex>0;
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
   audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:1280},height:{ideal:960}}
  });
  if(request!==id){camera.getTracks().forEach(t=>t.stop());return}
  stream=camera;
  const track=stream.getVideoTracks()[0];
  track.onended=()=>{if(id===request)cameraFailure({name:'Ended'})};
  video.muted=true;video.playsInline=true;video.srcObject=stream;
  await video.play();
  if(request!==id)return;
  pending=false;cameraState='ready';
  $('screen').classList.remove('waiting');
  setAction(t('Capturer l’image','Capture image'));
  noticeUntil=0;zoom=1;aim(160,120);
 }catch(error){if(request===id)cameraFailure(error)}
}
$('mode').onclick=()=>$('language').click();
$('back').onclick=()=>{
 if(!on)return;
 zoom=1;aim(160,120);
 if(!stream)startCamera();
};
$('power').onclick=()=>{
 if(!on){startCamera();return}
 if(cameraState==='load')return;
 stop();on=false;document.body.classList.add('off');
 cameraState='off';showPrompt();
};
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
 clearInterval(fadeTimer);silence();$('content').replaceChildren();frame();
};
function thermal(canvas,type){
 const image=gray(input,640,480);
 const links=engine.expose(ptr,2,x,y,type);
 // Serpentine error diffusion. Never write into the LCD canvas.
 const errors=new Float32Array(640*481);
 for(let row=0;row<480;row++){
  const step=row%2?-1:1;
  for(let j=0;j<640;j++){
   const col=step===1?j:639-j,i=row*640+col;
   const val=yPlane[i]*.95+20+errors[i],dot=val<128?0:255,err=(val-dot)/16;
   if(col+step>=0&&col+step<640){errors[i+step]+=7*err;errors[i+640+step]+=err}
   if(col-step>=0&&col-step<640)errors[i+640-step]+=3*err;
   errors[i+640]+=5*err;
   image.data[4*i]=image.data[4*i+1]=image.data[4*i+2]=20;
   image.data[4*i+3]=255-dot;
  }
 }
 canvas.getContext('2d').putImageData(image,0,0);
 yPlane.fill(0);
 return links;
}
function shoot(){
 if(!on||!stream){startCamera();return}
 // Print the same live frame that activated the shutter.
 if(!canCapture())return;
 const type=bandIndex,m=measure();
 shots++;
 playCue(2);
 const serial=String(shots).padStart(3,'0');
 modal(`<div class="slot"></div><div class="feed"><div class="ticket"><div id="ink">
 <strong>POCKET DIMENSIONAL 1000</strong><div class="receipt-label">${t('REÇU DIMENSIONNEL','DIMENSIONAL RECEIPT')}</div>
 <header>${t('N°','No.')} ${serial}<time>${new Date().toLocaleString(t('fr-FR','en-GB'))}</time></header>
 <canvas width="640" height="480" id="photo"></canvas>
 <div id="measurements"></div>
 <footer id="echo"></footer></div></div></div><p id="timer">${t('Impression en cours…','Printing…')}</p>`,true);
 m.links=thermal($('photo'),type);
 $('measurements').innerHTML=stats(m);
 const {shift}=signature(m);
 $('echo').textContent=shift<0?t('ÉCHO DU PASSÉ','ECHO FROM THE PAST'):shift>0?t('ÉCHO DU FUTUR','ECHO FROM THE FUTURE'):t('SYNCHRONE','IN SYNC');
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
 if(e.code==='Space'&&e.target?.tagName!=='BUTTON'){e.preventDefault();if(!e.repeat)shoot();return}
 const d={ArrowLeft:[-6,0],ArrowRight:[6,0],ArrowUp:[0,-6],ArrowDown:[0,6]}[e.key];
 if(d){e.preventDefault();aim(x+d[0],y+d[1])}
};
fetch('hunt.wasm').then(r=>r.arrayBuffer()).then(b=>WebAssembly.instantiate(b)).then(module=>{
 engine=module.instance.exports;ptr=engine.buffer();
 for(let i=0;i<256;i++)palette[i]=engine.palette(i);
 yPlane=new Uint8Array(engine.memory.buffer,ptr,640*480);
 frame();setInterval(()=>{if(!document.hidden)frame()},100);
}).catch(()=>{stop();cameraState='load';showPrompt()});
localize();
startCamera();

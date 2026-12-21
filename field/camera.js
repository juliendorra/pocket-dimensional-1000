'use strict';
const $=id=>document.getElementById(id);
let fr=navigator.language.startsWith('fr');
const say=(en,frText)=>fr?frText:en;
const words={
 field:['Field camera','Caméra de terrain'],start:['Start camera','Activer la caméra'],pause:['Pause','Pause'],
 ref:['Reference','Référence'],reset:['New series','Nouvelle série'],
 how:['One live frame, two thermal prints. Tap the viewfinder to aim. The first saved shot becomes your reference. GPS is optional and saves coordinates when enabled.','Une vue en direct, deux tirages thermiques. Touchez le viseur pour viser. La première prise enregistrée sert de référence. Le GPS facultatif enregistre les coordonnées si activé.'],
 same:['Same place?','Même lieu ?'],yes:['Same','Même lieu'],no:['Different','Autre lieu'],unknown:['Unsure','Incertain'],
 backup:['Download capture (JSON)','Télécharger la prise (JSON)'],discard:['Discard','Écarter'],send:['Save for analysis','Envoyer pour analyse'],archive:['Field archive','Archives'],back:['Camera','Caméra'],
 archiveHelp:['Tap a capture to inspect, download or delete it. Choose a reference for your next shot.','Touchez une prise pour la voir, la télécharger ou la supprimer. Choisissez une référence pour la prochaine prise.'],
 more:['Show more','Voir plus'],close:['Close','Fermer']
};
const word=k=>say(...words[k]);
const now=id=>new Date(id).toLocaleTimeString(fr?'fr-FR':'en-GB',{hour12:false});
const date=id=>new Date(id).toLocaleString(fr?'fr-FR':'en-GB',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});
const names=()=>[say('Indexless','Sans index'),say('Landmarks','Repères')];
const label=v=>word(({same:'yes',different:'no',unsure:'unknown',reference:'ref'})[v]);
function node(parent,tag,text,cls){
 const el=document.createElement(tag);if(cls)el.className=cls;
 if(text!==undefined)el.textContent=text;parent.append(el);return el;
}
function button(parent,text,fn,cls){
 const el=node(parent,'button',text,cls);el.onclick=fn;return el;
}
const imgURL=data=>'data:image/jpeg;base64,'+data;
let savedUntil=0,langIssue='',tab='live',ref=null,shots=[],draft=null,watch=null,fix=null,gpsIssue=false;
let stream=null,pending=false,request=0,zoom=1,x=160,y=120,band=0,signal=0,stamp=0;
let sequence=0,session=crypto.randomUUID(),saving=false,loaded=false,loading=false;
let engines,prior;
const video=document.querySelector('video');
const ctx=(w,h)=>{const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;return canvas.getContext('2d',{willReadFrequently:true})};
const raw=ctx(640,480),small=ctx(320,240),paper=ctx(1024,768),screen=$('view').getContext('2d'),display=screen.createImageData(320,240);
const b64=data=>{let s='';for(let i=0;i<data.length;i+=8192)s+=String.fromCharCode(...data.subarray(i,i+8192));return btoa(s)};
const readPlane=(src,plane)=>{
 const d=src.getImageData(0,0,src.canvas.width,src.canvas.height).data;
 for(let j=0,i=0;i<d.length;j++,i+=4)plane[j]=(d[i]*77+d[i+1]*150+d[i+2]*29)>>8;
};
function photo(ctx){return ctx.canvas.toDataURL('image/jpeg',.92).split(',')[1]}
function printImage(arr){
 const image=ThermalPaper.print(paper,arr);
 ThermalPaper.display(paper.canvas,image,image.width);
 return photo(paper);
}
function warn(msg){$('error').textContent=msg||''}
function failure(e){
 const reason={
  400:say('Invalid capture data.','Données de capture non valides.'),
  401:say('Please sign in again in another tab.','Reconnectez-vous dans un autre onglet.'),
  403:say('Access denied. Open the private site directly.','Accès refusé. Ouvrez directement le site privé.'),
  404:say('This capture is no longer available.','Cette prise n’est plus disponible.'),
  413:say('This upload exceeds 6 MiB.','Cet envoi dépasse 6 Mio.'),
  503:say('Storage is temporarily unavailable.','Stockage temporairement indisponible.')
 }[e?.message]||say('Connection failed. Please retry.','Connexion interrompue. Réessayez.');
 warn(reason+(draft?say(' Your shot is still here. Retry or download it before leaving.',' Votre prise est encore ici. Réessayez ou téléchargez-la avant de quitter.'):''));
 $('backup').hidden=!draft;
}
function download(item){
 const url=URL.createObjectURL(new Blob([JSON.stringify(item)],{type:'application/json'}));
 const a=document.createElement('a');a.href=url;a.download='PD1000-'+item.meta.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),20000);
}
$('backup').onclick=()=>{if(draft)download(draft)};
function show(next){
 tab=next;$('backup').hidden=true;
 $('library').disabled=next==='review';
 for(const id of ['live','review','archive'])$(id).hidden=id!==next;
 warn();window.scrollTo(0,0);
 if(next==='live')liveStatus();
}
function localize(){
 document.documentElement.lang=fr?'fr':'en';$('lang').textContent=fr?'EN':'FR';
 document.querySelectorAll('[data-i]').forEach(e=>e.textContent=word(e.dataset.i));
 for(const [id,title] of Object.entries({library:word('archive'),lang:fr?'English':'Français',shutter:say('Capture image','Capturer l’image'),minus:say('Zoom out','Réduire'),plus:say('Zoom in','Agrandir')})){
  $(id).setAttribute('aria-label',title);$(id).title=title;
 }
 updateGPS();updateRef();liveStatus();
 if(tab==='review')review();
 if(tab==='archive')archive();
}
$('lang').onclick=()=>{fr=!fr;localize()};
function pointed(){
 if(!fix||watch===null)return null;
 const age=Date.now()-fix.timestamp;
 if(age<0||age>15000)return null;
 const {latitude:lat,longitude:lon,accuracy}=fix.coords;
 return {lat,lon,accuracy,age};
}
function updateGPS(){
 const g=pointed();
 $('clock').textContent=now(Date.now());
 $('gps').setAttribute('aria-pressed',String(watch!==null));
 $('fix').textContent=g?'GPS ±'+Math.ceil(g.accuracy)+' m · '+say('On','Actif'):
  gpsIssue?say('GPS unavailable · Retry','GPS indisponible · Réessayer'):
  watch!==null?say('Locating… · Stop','Localisation… · Arrêter'):say('Enable GPS','Activer le GPS');
}
function gpsOff(){
 if(watch!==null)navigator.geolocation.clearWatch(watch);
 watch=null;fix=null;gpsIssue=false;updateGPS();
}
$('gps').onclick=()=>{
 if(watch!==null){gpsOff();return}
 if(!navigator.geolocation){gpsIssue=true;updateGPS();return}
 gpsIssue=false;
 watch=navigator.geolocation.watchPosition(p=>{fix=p;gpsIssue=false;updateGPS()},e=>{
  fix=null;
  if(e.code===1){gpsOff();gpsIssue=true}
  updateGPS();
 },{enableHighAccuracy:true,maximumAge:2000,timeout:15000});
 updateGPS();
};
function liveStatus(){
 const ready=!!stream&&!!engines;
 $('cover').hidden=!!stream;
 $('start').disabled=pending||!engines;
 $('hint').textContent=langIssue||(!engines?say('Loading…','Chargement…'):pending?say('Waiting for camera…','Autorisez la caméra…'):'');
 $('shutter').disabled=!ready||!band||!stamp||Date.now()-stamp>800;
 $('off').disabled=!ready;
 $('minus').disabled=!ready||zoom<=1;$('plus').disabled=!ready||zoom>=3;
 $('zoom').textContent=zoom+'×';
 if(ready&&Date.now()<savedUntil){$('status').textContent=say('Saved to private archive','Prise enregistrée');$('status').className='ok';return}
 $('status').textContent=!ready?say('Rear camera · Live only','Caméra arrière · Direct uniquement'):
  band?say('Capture image','Capturer l’image'):say('Aim at a textured surface or sharp edges.','Visez une texture ou des contours nets.');
 $('status').className=band?'ok':'';
}
function tick(){
 if(tab!=='live'||!engines||!stream||document.hidden)return;
 if(video.paused||video.readyState<2||!video.videoWidth){stamp=band=0;liveStatus();return}
 const w=video.videoWidth,h=video.videoHeight,a=Math.min(w,h*4/3)/zoom,b=a*.75;
 raw.drawImage(video,(w-a)/2,(h-b)/2,a,b,0,0,640,480);
 small.drawImage(raw.canvas,0,0,320,240);
 const e=engines.zone,ptr=e.buffer();
 readPlane(small,new Uint8Array(e.memory.buffer,ptr,320*240));
 const code=e.scan(ptr,320,x,y);
 band=code>>8;signal=code&255;stamp=Date.now();
 renderPanel(new Uint16Array(e.memory.buffer,e.lcd(x,y,code,+fr),320*240),display.data);
 screen.putImageData(display,0,0);liveStatus();
}
function stop(){
 request++;pending=false;stream?.getTracks().forEach(t=>t.stop());stream=null;
 video.srcObject=null;stamp=band=0;gpsOff();liveStatus();
}
$('start').onclick=async()=>{
 if(pending||stream)return;
 const token=++request;pending=true;langIssue='';warn();liveStatus();
 try{
  const cam=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1280},height:{ideal:960}},audio:false});
  if(request!==token){cam.getTracks().forEach(t=>t.stop());return}
  stream=cam;video.srcObject=cam;
  cam.getVideoTracks()[0].onended=()=>{if(request===token)stop()};
  await video.play();
  if(token===request){pending=false;tick()}
 }catch{
  if(request===token){langIssue=say('Allow camera access, then try again.','Autorisez la caméra et réessayez.');stop()}
 }
};
$('off').onclick=stop;
window.addEventListener('pagehide',stop);
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
$('view').onpointerdown=e=>{
 const r=e.target.getBoundingClientRect();
 x=Math.max(33,Math.min(286,Math.round((e.clientX-r.left)*320/r.width)));
 y=Math.max(33,Math.min(206,Math.round((e.clientY-r.top)*240/r.height)));tick();
};
$('plus').onclick=()=>{zoom=Math.min(3,zoom+.5);tick()};
$('minus').onclick=()=>{zoom=Math.max(1,zoom-.5);tick()};
function capture(){
 if(tab!=='live'||!band||!engines||!stream||video.paused||video.readyState<2||Date.now()-stamp>800)return;
 const meta={session,id:crypto.randomUUID(),sequence:sequence+1,time:stamp,gps:pointed(),
  reference:ref?.meta.id||null,x,y,zoom,band,signal,override:null};
 // Roll back the matcher on discard, so only saved frames affect replay.
 const b=engines.landmarks;
 prior=new Uint8Array(b.memory.buffer).slice();
 const src=new Uint8Array(640*480);
 readPlane(raw,src);
 try{
  const {results,images}=runPair(engines,src,x,y,band);
  meta.results=results;
  const pictures={source:photo(raw),y8:b64(src),zone:printImage(images[0]),landmarks:printImage(images[1])};
  draft={meta,pictures};show('review');review();
 }catch{
  rollback();show('live');warn(say('Could not render the prints. Try again.','Tirage impossible. Réessayez.'));
 }
}
$('shutter').onclick=capture;
function rollback(){
 if(prior)new Uint8Array(engines.landmarks.memory.buffer).set(prior);
 prior=null;draft=null;$('proof').replaceChildren();
}
$('discard').onclick=()=>{if(!saving){rollback();show('live');tick()}};
function enlarge(data,title){
 if(!$('detail').open)$('files').replaceChildren();
 $('image').src=imgURL(data);$('image').alt=title;
 $('caption').textContent=title;
 if(!$('detail').open)$('detail').showModal();else $('detail').scrollTop=0;
}
$('close').onclick=()=>$('detail').close();
$('detail').onclose=()=>{$('image').removeAttribute('src');$('files').replaceChildren()};
function thumb(parent,data,title,cls){
 const b=button(parent,'',()=>enlarge(data,title),cls);
 const i=node(b,'img');i.src=imgURL(data);i.alt=title;
}
function proof(parent,item,title,reference){
 const {meta:m,pictures:p}=item;
 const row=node(parent,'div',undefined,'source');
 thumb(row,p.source,say('Camera frame','Photo'));
 node(row,'span',title+' · '+now(m.time)+' · '+m.signal+'%');
 const grid=node(parent,'div',undefined,'pair');
 ['zone','landmarks'].forEach((key,i)=>{
  const el=node(grid,'div'),head=node(el,'b'),r=m.results[key];
  node(head,'em',i?'B':'A');head.append(names()[i]);
  thumb(el,p[key],names()[i]+' · '+date(m.time),'paper');
  const line=node(el,'span',r.family?'F'+r.family+' · '+r.links+' '+say('links','liens'):say('No edge','Sans contour'),'result');
  if(i)node(line,'span',r.matched?say('Matched','Reconnu'):say('New','Nouveau'));
  const other=reference?.meta.results[key].family;
  if(other&&r.family)node(el,'span',other===r.family?say('Same family','Même famille'):say('Changed family','Famille différente'),'result '+(other===r.family?'ok':'warn'));
 });
}
function review(){
 const m=draft.meta,c=comparePlaces(ref?.meta,m);
 $('reviewTitle').textContent=say('Compare prints','Comparer les tirages');
 $('reviewTime').textContent=date(m.time);
 $('proof').replaceChildren();proof($('proof'),draft,say('Current','Prise'),ref);
 if(ref)proof($('proof'),ref,word('ref'));
 $('labeling').hidden=!ref;
 if(ref){
  const elapsed=c.seconds<60?c.seconds+' s':c.seconds<3600?Math.round(c.seconds/60)+' min':(c.seconds/3600).toFixed(1)+' h';
  $('distance').textContent=(c.metres===null?'—':c.metres+' m')+' · '+elapsed;
  $('suggest').textContent=(c.visit==='return'?say('Later visit','Retour ultérieur'):c.metres===null?say('Missing GPS','GPS absent'):say('GPS estimate','Estimation GPS'))+' · '+label(c.suggestion);
  for(const el of $('choices').children)el.setAttribute('aria-pressed',String(el.dataset.label===(m.override||c.suggestion)));
 }
 const g=m.gps;
 $('disclosure').textContent=(g?'GPS '+g.lat.toFixed(5)+', '+g.lon.toFixed(5)+' ±'+Math.ceil(g.accuracy)+' m':say('No GPS','Sans GPS'))+' · '+
  say('Saving sends this photo, exact grayscale input, prints, time, available GPS and results to your private archive for future Codex analysis.','L’envoi conserve la photo, les pixels de gris, les tirages, l’heure, le GPS disponible et les résultats dans vos archives privées pour les analyses futures avec Codex.');
}
for(const b of $('choices').children)b.onclick=()=>{
 draft.meta.override=b.dataset.label;
 for(const el of $('choices').children)el.setAttribute('aria-pressed',String(el===b));
};
async function api(path='',method='GET',body){
 const res=await fetch('/shots'+path,{method,headers:{'X-Field-Camera':'1',...(body?{'Content-Type':'application/json'}:{})},
  body:body?JSON.stringify(body):undefined,cache:'no-store'});
 if(res.redirected||res.headers.get('content-type')?.includes('text/html'))throw Error('401');
 if(!res.ok)throw Error(String(res.status));
 return res.json();
}
function updateRef(){
 $('thumb').replaceChildren();
 if(ref)thumb($('thumb'),ref.pictures.source,word('ref'));
 $('reference').textContent=ref?date(ref.meta.time):say('Next saved shot','Prochaine prise enregistrée');
 $('reset').disabled=!ref&&!sequence;
 $('count').textContent=shots.length+(loaded||!shots.length?'':'+');
}
function newSeries(item=null){
 ref=item;engines?.landmarks.forget();sequence=0;session=crypto.randomUUID();updateRef();
}
$('reset').onclick=()=>newSeries();
function busy(value){
 saving=value;
 for(const id of ['library','lang','discard','send'])$(id).disabled=value||(id==='library'&&tab==='review');
 for(const el of $('choices').children)el.disabled=value;
 $('send').textContent=value?say('Saving…','Envoi…'):word('send');
}
$('send').onclick=async()=>{
 if(!draft||saving)return;
 busy(true);warn();$('backup').hidden=true;
 try{
  const saved=await api('','POST',draft);
  sequence=saved.sequence;
  shots=[saved,...shots.filter(m=>m.id!==saved.id)];
  if(!ref||saved.label==='different')ref={meta:saved,pictures:draft.pictures};
  savedUntil=Date.now()+1800;prior=null;draft=null;$('proof').replaceChildren();updateRef();show('live');tick();
  $('status').textContent=say('Saved to private archive','Prise enregistrée');
  $('reference').textContent='✓ '+date(ref.meta.time);
 }catch(e){
  if(e.message==='409'){
   ref=null;draft.meta.reference=null;draft.meta.override=null;review();
   warn(say('Reference deleted. Save as a new reference.','Référence supprimée. Enregistrez une nouvelle référence.'));
  }else failure(e);
 }finally{busy(false)}
};
async function loadMore(){
 if(loading||loaded)return;
 loading=true;
 try{
  const page=await api('?offset='+shots.length);
  loaded=page.length<100;
  const ids=new Set(shots.map(m=>m.id));
  shots.push(...page.filter(m=>!ids.has(m.id)));updateRef();
 }catch(e){failure(e)}finally{loading=false;if(tab==='archive')archive()}
}
async function inspect(m){
 try{
  warn();
  const item=await api('/'+m.id+'?preview=1');
  enlarge(item.pictures.source,date(m.time));
  const box=$('files');
  proof(box,item,label(m.label));
  node(box,'p',m.gps?'GPS ±'+Math.ceil(m.gps.accuracy)+' m':say('No GPS','Sans GPS'),'minor');
  button(box,word('ref'),()=>{$('detail').close();newSeries(item);show('live')});
  button(box,say('Download JSON','Télécharger JSON'),async()=>{
   try{
    download(await api('/'+m.id));
   }catch(e){$('detail').close();failure(e)}
  });
  button(box,say('Delete','Supprimer'),async()=>{
   if(!confirm(say('Delete this photo and both prints permanently?','Supprimer définitivement la photo et les deux tirages ?')))return;
   try{
    await api('/'+m.id,'DELETE');
    shots=shots.filter(v=>v.id!==m.id);newSeries(ref?.meta.id===m.id?null:ref);
    $('detail').close();archive();
   }catch(e){$('detail').close();failure(e)}
  },'warn');
 }catch(e){failure(e)}
}
function archive(){
 const list=$('list');list.replaceChildren();
 if(!shots.length)node(list,'p',loading?say('Loading…','Chargement…'):say('No saved captures.','Aucune prise enregistrée.'));
 for(const m of shots){
  const row=node(list,'div',undefined,'row'),info=node(row,'div');
  node(info,'strong',date(m.time));
  const d=m.comparison.metres;
  node(info,'small',label(m.label)+(d===null?'':' · '+d+' m')+' · A F'+m.results.zone.family+' / B F'+m.results.landmarks.family);
  button(row,say('View','Voir'),()=>inspect(m));
 }
 $('more').hidden=loaded||loading;
}
$('more').onclick=loadMore;
$('library').onclick=()=>{if(tab==='review')return;stop();show('archive');archive();if(!shots.length)loadMore()};
$('back').onclick=()=>{show('live');tick()};
async function init(){
 localize();loadMore();
 try{
  const boot=s=>new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from(atob(s),c=>c.charCodeAt(0)))).exports;
  engines={zone:boot(WASM.zone),landmarks:boot(WASM.landmarks)};
  liveStatus();setInterval(tick,100);setInterval(updateGPS,1000);
 }catch{warn(say('Could not start the engines. Reload to retry.','Moteurs indisponibles. Rechargez la page.'))}
}
init();

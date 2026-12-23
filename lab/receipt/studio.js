'use strict';
const $=id=>document.getElementById(id);
const decode=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const engine=new WebAssembly.Instance(new WebAssembly.Module(decode(proof))).exports;
const art=illustrator(engine),copy=v=>JSON.parse(JSON.stringify(v));
const axes=[new DetailAxis(false),new DetailAxis(true)];
const base=Slip.initial,key='pd.receipt.v2',undo=[],redo=[];
const bound=(v,a,b)=>Math.max(a,Math.min(v,b));
let plan=copy(base),fr=navigator.language.startsWith('fr'),selected='photo',guides=true,scene=3,animal=159,variant=4,images=[],drag,timeout;
try{const v=JSON.parse(localStorage.getItem(key));validate(v,base);plan=v}catch{}
const t=(a,b)=>fr?a:b;
function toast(s){$('toast').hidden=false;$('toast').textContent=s;clearTimeout(timeout);timeout=setTimeout(()=>$('toast').hidden=true,2900)}
let picked=new Set([selected]),multi=false;
function item(id,doc=plan){return id==='photo'?doc.photo:doc.fields.find(f=>f.id===id)}
function choose(ids){
 picked=new Set(ids);
 selected=ids.at(-1);
 guides=true;
}
function toggle(id){
 const ids=new Set(picked);
 if(!ids.delete(id)||!ids.size)ids.add(id);
 choose([...ids]);
}
function current(doc=plan){
 if(picked.size===1)return item(selected,doc);
 const items=[...picked].map(id=>item(id,doc));
 const x=Math.min(...items.map(f=>f.x)),y=Math.min(...items.map(f=>f.y));
 return {x,y,w:Math.max(...items.map(f=>f.x+f.w))-x,h:Math.max(...items.map(f=>f.y+f.h))-y};
}
// Project each endpoint from the original selection, once per gesture.
// Shared boundaries stay shared and a reversed drag restores the original dots.
function transform(before,to){
 const from=current(before);
 const changes=[];
 for(const id of picked){
  const f=item(id,before),x=v=>to.x+Math.round((v-from.x)*to.w/from.w),y=v=>to.y+Math.round((v-from.y)*to.h/from.h);
  const b={x:x(f.x),y:y(f.y),w:x(f.x+f.w)-x(f.x),h:y(f.y+f.h)-y(f.y)};
  if(Math.min(b.w,b.h)<(id==='photo'?64:1))return;
  changes.push([item(id),b]);
 }
 for(const [f,b] of changes)Object.assign(f,b);
}
function geometry(fn){
 edit(()=>{const box=copy(current()),before=copy(plan);fn(box);transform(before,box)});
}
function frame(box){
 return {left:box.x/plan.width*100+'%',top:box.y/384*100+'%',width:box.w/plan.width*100+'%',height:box.h/384*100+'%'};
}
function species(id){return art.name(id,fr).slice(5)}
function fieldName(id){
 const labels={speciesId:t('DID · Identifiant dimensionnel','DID · Dimensional ID'),frequencies:t('Fréquences X et Y','X and Y frequencies'),photo:t('Photographie','Photograph'),brand:t('Marque','Brand'),title:t('Titre du reçu','Receipt title'),species:t('Nom de l’être','Species name'),status:t('Badge de découverte','Discovery badge'),rule:t('Séparateur','Divider')};
 if(labels[id])return labels[id];
 return plan.fields.find(f=>f.id===id.replace('Value',''))[fr?'fr':'en']+(id.endsWith('Value')?t(' · valeur',' · value'):'');
}
function list(){
 $('field').replaceChildren(...['photo',...plan.fields.map(f=>f.id)].map(id=>new Option((plan.fields.find(f=>f.id===id)?.show===false?'○ ':'')+fieldName(id),id)));
 $('field').value=selected;
}
function labels(){
 document.documentElement.lang=fr?'fr':'en';
 const names={multi:t('Sélection multiple','Multi-select'),single:t('Isoler','Isolate'),titles:t('Titres','Titles'),readings:t('Mesures','Readings'),column:t('Colonne','Column'),
 left:t('Gauche','Left'),centre:t('Centrer','Centre'),right:t('Droite','Right'),spread:t('Espacer verticalement','Space vertically'),
 groupHelp:t('Déplacez le groupe ou tirez un coin. Cliquez sur × pour retirer un élément.','Drag the group or resize from a corner. Click × to deselect an item.'),lang:t('EN','FR'),import:t('Importer','Import'),download:t('↓ Exporter JSON','↓ Export JSON'),heading:t('Atelier du reçu','Receipt studio'),dots:t('points','dots'),guides:t('Repères','Guides'),reset:t('Réinitialiser','Reset'),inspector:t('Élément du reçu','Receipt element'),fill:t('Remplir','Fill frame'),fit:t('Photo entière','Fit photo'),panLabel:t('Position du recadrage','Crop position'),visible:t('Afficher sur le reçu','Show on receipt'),orientation:'Rotation',font:t('Taille max.','Max size'),alignTitle:t('Alignement','Alignment'),copy:t('Copier la mise en page','Copy layout'),return:t('Collez le résultat dans la conversation ou joignez le fichier JSON. Les photos restent ici.','Paste the result in chat or attach the JSON file. Photos stay here.'),preview:t('Épreuves de présence','Creature proofs'),sceneLabel:t('Scène','Scene'),data:t('Mesures fictives · Aperçu local','Sample readings · Local preview'),help:t('Copiez ce texte dans la conversation.','Copy this text into the conversation.')};
 for(const [id,s] of Object.entries(names))$(id).textContent=s;
 $('undo').title=t('Annuler','Undo');$('redo').title=t('Rétablir','Redo');
 $('field').setAttribute('aria-label',names.inspector);$('species').setAttribute('aria-label',fieldName('species'));$('length').setAttribute('aria-label',t('Longueur','Length'));
 $('scene').replaceChildren(...t(['Lac','Ville','Salon','Montagne','Balcon','Rue'],['Lake','City','Living room','Mountain','Balcony','Street']).map((v,i)=>new Option(v,i)));
 $('scene').value=scene;
 $('species').replaceChildren(...Array.from({length:237},(_,i)=>new Option(String(i+1).padStart(3,0)+' · '+species(i+1),i+1)));
 $('species').value=animal;
 [...$('alignment').children].forEach((el,i)=>el.textContent=t(['Gauche','Centre','Droite'],['Left','Centre','Right'])[i]);
 $('coords').replaceChildren();
 for(const [i,prop] of ['x','y','w','h'].entries()){
  const l=document.createElement('label'),input=document.createElement('input');
  l.textContent=t(['X','Y','Largeur','Hauteur'],['X','Y','Width','Height'])[i];input.type='number';input.id=prop;l.append(input);$('coords').append(l);
  input.onchange=()=>geometry(f=>{
   const limit=prop==='x'||prop==='w'?plan.width:384;
   const lower=i<2?0:selected==='photo'?64:1;
   f[prop]=bound(Math.round(+input.value),lower,limit-f[['w','h','x','y'][i]]);
  });
 }
 list();samples();sync();
}
function samples(){
 const a=frames[scene],pixels=decode(a.raw);
 // Preview the viewfinder scan on the original scene, before the creature.
 const luma=new Uint8Array(320*240);
 for(let y=0;y<240;y++)for(let x=0;x<320;x++){
  const i=y*1280+x*2;
  luma[y*320+x]=(pixels[i]+pixels[i+1]+pixels[i+640]+pixels[i+641]+2)>>2;
 }
 for(const axis of axes)axis.measure(luma);
 $('credits').innerHTML='<a href="'+a.source+'" target="_blank" rel="noopener">'+a.author+'</a> · '+t('Photo adaptée','Adapted photo')+' · <a target="_blank" rel="noopener" href="'+a.terms+'">'+a.license+'</a>';
 const names=t(['Original','I · Relief','II · Réfraction','III · Fusion','Relief fibré'],['Original','I · Relief','II · Refraction','III · Fusion','Filament relief']);
 $('variants').replaceChildren();
 const pure=art.material(animal)===1;
 for(const i of [1,4,0,2,3]){
  const buf=art.draw(pixels,animal,i);images[i]=buf;
  const btn=document.createElement('button'),c=document.createElement('canvas'),s=document.createElement('span');
  c.width=640;c.height=480;
  const ctx=c.getContext('2d'),img=ctx.createImageData(640,480);
  for(let j=0;j<buf.length;j++){
   let k=j*4;img.data[k]=img.data[k+1]=img.data[k+2]=buf[j];img.data[k+3]=255;
  }
  ctx.putImageData(img,0,0);
  s.textContent=pure?t('Filaments · inchangé','Filaments · unchanged'):names[i];
  btn.dataset.variant=i;btn.append(c,s);btn.onclick=()=>{variant=i;draw()};$('variants').append(btn);
 }
}
function draw(){
 const p=plan.photo,box=current(),normal=[512,672,720,736].includes(plan.width);
 Slip.paint($('canvas'),plan,images[variant],fr?'fr':'en',{species:species(animal),tetherValue:t('76,3 %','76.3 %'),driftValue:t('+2,8 S','+2.8 S'),pulseValue:t('92,6 HZ','92.6 HZ'),ubiquityValue:'14',speciesId:'DID '+animal,
  profiles:axes.map(a=>a.bins),fresh:true,status:t('NOUVELLE','NEW')});
 const mark=$('selection');
 mark.hidden=!guides||box.show===false;
 Object.assign(mark.style,frame(box));
 $('members').replaceChildren();
 if(guides&&picked.size>1)for(const id of picked){
  const member=document.createElement('i');
  Object.assign(member.style,frame(item(id)));$('members').append(member);
 }
 $('bed').style.setProperty('--ratio',plan.width/384);
 $('scale').textContent=plan.width+' × 384   /   ≈ '+(plan.width/8).toFixed(1)+' × 48 mm';
 $('mode').textContent=normal?t('● Format caméra','● Camera format'):t('◌ Maquette uniquement','◌ Preview only');
 $('mode').classList.toggle('long',!normal);
 let w=p.w,h=p.h;
 if(p.fit){if(w*3>h*4)w=Math.floor(h*4/3);else h=Math.floor(w*3/4)}
 const whole=p.fit||w*3===h*4;
 $('size').textContent='Photo '+w+' × '+h+'   /   '+(whole?t('entière','full'):t('recadrée','cropped'));
 $('info').textContent=t('Déplacez un élément ou tirez un coin pour le redimensionner. Les flèches déplacent la sélection d’un point.','Drag an element or pull a corner to resize it. Arrow keys move the selection by one dot.');
 $('pan').disabled=whole;
 const bad=issues(plan);
 if(statusCovered(plan))$('info').textContent=t('Découverte masquée sous la valeur Ubiquité.','Discovery hidden under the Ubiquity value.');
 $('error').textContent=bad.length?(bad[0].length===2?t('Chevauchement · ','Overlap · '):t('Cadre trop petit · ','Box too small · '))+bad[0].map(fieldName).join(' / '):'';
 $('guides').classList.toggle('on',guides);
 [...$('variants').children].forEach((el,i)=>el.classList.toggle('on',+el.dataset.variant===variant));
 for(const a of ['x','y','w','h'])$(a).value=box[a];
}
function sync(){
 const f=current(),photo=selected==='photo',group=picked.size>1;
 $('multi').setAttribute('aria-pressed',String(multi));
 $('multi').title=t('Maj ou ⌘ + clic pour ajouter ou retirer','Shift or Ctrl/⌘ + click to toggle items');
 $('single').hidden=!group;
 $('groupTools').hidden=!group;
 $('inspector').textContent=group?picked.size+t(' éléments',' elements'):t('Élément du reçu','Receipt element');
 $('chips').replaceChildren();
 if(group)for(const id of picked){
  const b=document.createElement('button');b.textContent=fieldName(id)+' ×';
  b.onclick=()=>{toggle(id);sync()};$('chips').append(b);
 }
 $('spread').disabled=picked.size<3||[...picked].reduce((n,id)=>n+item(id).h,0)>f.h;
 $('field').value=selected;$('undo').disabled=!undo.length;$('redo').disabled=!redo.length;
 $('length').value=plan.width;
 $('compact').classList.toggle('on',plan.width===512);$('long').classList.toggle('on',plan.width===672);$('wide').classList.toggle('on',plan.width===720);$('survey').classList.toggle('on',plan.width===736);
 $('photoTools').hidden=!photo||group;$('typeTools').hidden=photo||group;
 $('fill').classList.toggle('on',!plan.photo.fit);$('fit').classList.toggle('on',plan.photo.fit);$('pan').value=plan.photo.pan;
 if(!group&&!photo){
  $('labels').hidden=f.fr===undefined;$('show').checked=f.show;
  $('fr').value=f.fr||'';$('en').value=f.en||'';
  $('turn').selectedIndex=f.turn;$('fontSize').selectedIndex=f.scale-1;
  $('fontSize').disabled=$('alignment').hidden=$('alignTitle').hidden=selected==='rule'||selected==='frequencies';
  [...$('alignment').children].forEach((el,i)=>el.classList.toggle('on',f.align===i));
 }
 draw();
}
function store(){try{localStorage.setItem(key,JSON.stringify(plan))}catch{}list();sync()}
function remember(before){
 if(JSON.stringify(before)===JSON.stringify(plan))return sync();
 undo.push(before);if(undo.length>80)undo.shift();redo.length=0;store();
}
function edit(fn){
 const before=copy(plan);
 try{fn(current());validate(plan,base);remember(before)}
 catch(e){plan=before;sync();toast(t('Valeur non valide','Invalid value')+' · '+e.message)}
}
function lengthTo(width){
 edit(()=>{
  const p=plan.photo,delta=width-plan.width;
  for(const f of plan.fields){
   if(f.x>=p.x+p.w)f.x+=delta;
   f.x=bound(f.x,0,width-f.w);
  }
  p.w=bound(p.w+delta,64,width-p.x);
  plan.width=width;
 });
}
$('length').onchange=e=>lengthTo(bound(Math.round(+e.target.value),512,1024));
$('compact').onclick=()=>lengthTo(512);$('long').onclick=()=>lengthTo(672);$('wide').onclick=()=>lengthTo(720);$('survey').onclick=()=>lengthTo(736);
$('guides').onclick=()=>{guides=!guides;draw()};
$('field').onchange=e=>{if(multi)toggle(e.target.value);else choose([e.target.value]);sync()};
$('multi').onclick=()=>{
 multi=!multi;guides=true;sync();
 if(multi)toast(t('Touchez les éléments à ajouter ou à retirer.','Tap items to add or remove them.'));
};
$('single').onclick=()=>{multi=false;choose([selected]);sync()};
$('titles').onclick=()=>{choose(['brand','title']);sync()};
$('readings').onclick=()=>{choose(plan.fields.filter(f=>/^(tether|drift|pulse|ubiquity)/.test(f.id)).map(f=>f.id));sync()};
$('column').onclick=()=>{choose(plan.fields.filter(f=>!['brand','title','frequencies'].includes(f.id)).map(f=>f.id));sync()};
['left','centre','right'].forEach((key,i)=>$(key).onclick=()=>edit(box=>{
 for(const id of picked){const a=item(id);a.x=box.x+Math.round((box.w-a.w)*i/2)}
}));
$('spread').onclick=()=>edit(box=>{
 const fields=[...picked].map(id=>item(id)).sort((a,b)=>a.y-b.y);
 const gap=(box.h-fields.reduce((n,f)=>n+f.h,0))/(fields.length-1);
 let y=box.y;for(const f of fields){f.y=Math.round(y);y+=f.h+gap}
});
$('scene').onchange=e=>{scene=+e.target.value;samples();draw()};
$('species').onchange=e=>{animal=+e.target.value;samples();draw()};
$('fill').onclick=()=>edit(f=>f.fit=false);$('fit').onclick=()=>edit(f=>f.fit=true);
let slide;
$('pan').oninput=e=>{slide??=copy(plan);plan.photo.pan=+e.target.value;draw()};
$('pan').onchange=()=>{if(slide)remember(slide);slide=null};
$('show').onchange=e=>edit(f=>f.show=e.target.checked);
$('turn').onchange=e=>edit(f=>{
 const turn=e.target.selectedIndex;
 if((turn+f.turn)%2){
  const w=Math.min(f.h,plan.width),h=Math.min(f.w,384);
  f.x=bound(f.x+Math.round((f.w-w)/2),0,plan.width-w);f.y=bound(f.y+Math.round((f.h-h)/2),0,384-h);
  f.w=w;f.h=h;
 }
 f.turn=turn;
});
$('fontSize').onchange=e=>edit(f=>f.scale=e.target.selectedIndex+1);
for(const l of ['fr','en'])$(l).onchange=e=>edit(f=>f[l]=e.target.value.trim().toUpperCase());
[...$('alignment').children].forEach((b,i)=>b.onclick=()=>edit(f=>f.align=i));
$('lang').onclick=()=>{fr=!fr;labels()};
$('undo').onclick=()=>{if(undo.length){redo.push(plan);plan=undo.pop();store()}};
$('redo').onclick=()=>{if(redo.length){undo.push(plan);plan=redo.pop();store()}};
$('reset').onclick=()=>edit(()=>{plan=copy(base);multi=false;choose(['photo'])});
const surface=$('canvas');
function point(e){
 const r=surface.getBoundingClientRect();
 return {x:Math.round((e.clientX-r.left)*plan.width/r.width),y:Math.round((e.clientY-r.top)*384/r.height),d:Math.ceil(9*plan.width/r.width)};
}
surface.onpointerdown=e=>{
 if(drag||e.button!==0)return;
 const {x,y,d}=point(e),a=current();
 const side=(p,v,w)=>Math.abs(p-v)<=d?-1:Math.abs(p-v-w)<=d?1:0;
 const sx=side(x,a.x,a.w),sy=side(y,a.y,a.h);
 const modifier=e.metaKey||e.ctrlKey||e.shiftKey;
 const resize=!modifier&&guides&&a.show!==false&&sx&&sy;
 let remove=null;
 if(!resize){
  const inside=f=>x>=f.x&&x<f.x+f.w&&y>=f.y&&y<f.y+f.h;
  const hit=plan.fields.slice().reverse().find(f=>f.show&&!(f.id==='status'&&statusCovered(plan))&&inside(f));
  const id=hit?.id||(inside(plan.photo)?'photo':null);
  if(!id&&!(picked.size>1&&inside(a)))return;
  if(id&&modifier){toggle(id);sync();return}
  if(id&&!picked.has(id)){if(multi)toggle(id);else choose([id])}
  else if(id&&multi&&picked.size>1)remove=id;
 }
 guides=true;surface.setPointerCapture(e.pointerId);
 drag={x,y,sx,sy,resize,remove,f:copy(current()),before:copy(plan),pointer:e.pointerId};
 sync();
};
surface.onpointermove=e=>{
 if(!drag||drag.pointer!==e.pointerId)return;
 const a=point(e),{x,y,sx,sy,f,resize}=drag,b=copy(f),min=picked.has('photo')?64:1;
 const dx=a.x-x,dy=a.y-y;
 if(!drag.moved&&Math.abs(dx)+Math.abs(dy)<2)return;
 drag.moved=true;
 if(resize){
  if(sx<0){b.x=bound(f.x+dx,0,f.x+f.w-min);b.w=f.x+f.w-b.x}else b.w=bound(f.w+dx,min,plan.width-f.x);
  if(sy<0){b.y=bound(f.y+dy,0,f.y+f.h-min);b.h=f.y+f.h-b.y}else b.h=bound(f.h+dy,min,384-f.y);
 }else{
  b.x=bound(f.x+dx,0,plan.width-f.w);b.y=bound(f.y+dy,0,384-f.h);
 }
 transform(drag.before,b);
 draw();
};
surface.onpointercancel=()=>{if(drag){plan=drag.before;drag=null;sync()}};
surface.onlostpointercapture=e=>{
 if(!drag||e.pointerId!==drag.pointer)return;
 const {before,remove,moved}=drag;drag=null;
 if(remove&&!moved)toggle(remove);
 remember(before);
};
document.onkeydown=e=>{
 if(drag)return;
 if(e.key==='Escape'&&!$('manual').open){$('single').click();return}
 if(/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return;
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='z'){e.preventDefault();$(e.shiftKey?'redo':'undo').click();return}
 const dir={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[e.key];
 if(!dir||!guides)return;
 e.preventDefault();geometry(f=>{f.x=bound(f.x+dir[0]*(e.shiftKey?10:1),0,plan.width-f.w);f.y=bound(f.y+dir[1]*(e.shiftKey?10:1),0,384-f.h)});
};
function save(blob,name){
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='PD1000-'+name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
$('download').onclick=()=>save(new Blob([JSON.stringify(plan,null,2)],{type:'application/json'}),'receipt.json');
$('png').onclick=()=>surface.toBlob(blob=>save(blob,'receipt-'+plan.width+'.png'));
$('copy').onclick=async()=>{
 const text=JSON.stringify(plan);
 try{await navigator.clipboard.writeText(text);toast(t('Mise en page copiée','Layout copied'))}
 catch{$('json').value=text;$('manual').showModal();$('json').select()}
};
$('import').onclick=()=>$('upload').click();
$('upload').onchange=async e=>{
 const file=e.target.files[0];if(!file)return;
 try{
  if(file.size>30000)throw Error('Size');
  const v=JSON.parse(await file.text());upgrade(v,base);validate(v,base);edit(()=>{plan=v;multi=false;choose(['photo'])});
 }catch{toast(t('Fichier de mise en page invalide','Invalid layout file'))}
 e.target.value='';
};
labels();

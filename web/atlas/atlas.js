'use strict';
const $=id=>document.getElementById(id);
let fr=navigator.language.startsWith('fr'),art,sources,page=0,serial=0,active=1;
const t=(a,b)=>fr?a:b;
const frames=new Map();
const plans=['Mantle','Sails','Coil','Dendrite','Vortex','Plume','Corona','Strider','Colony','Loom','Baleen','Carapace'];
const noms=['Manteau','Voiles','Spire','Dendrite','Vortex','Plume','Couronne','Arpenteur','Colonie','Métier à tisser','Fanons','Carapace'];
const first=i=>1+20*i-Math.max(0,i-9);
const number=n=>String(n).padStart(3,'0');
const styles=()=>({relief:t('Relief','Relief'),threads:'Filaments',source:t('Photo source','Source photo'),thermal:t('Papier thermique','Thermal paper')});
const skin=id=>[t('Verre plié','Folded glass'),t('Ouvertures','Apertures'),t('Terrasses','Terraces'),t('Failles','Faults')][Math.floor((id-first(page))/5)];
for(let i=0;i<24;i++){
 const path=document.createElementNS('http://www.w3.org/2000/svg','path');
 path.setAttribute('d',`M 12 70 C 35 ${-100+i*9}, 165 ${230-i*9}, 188 60 C 160 ${-20+i*7}, 40 ${150-i*7}, 12 70 Z`);
 $('mark').append(path);
}
function options(el,items){
 const value=el.value;
 el.replaceChildren(...Object.entries(items).map(([v,label])=>new Option(label,v)));
 if(value in items)el.value=value;
}
function labels(){
 document.documentElement.lang=t('fr','en');
 $('locale').textContent=t('EN','FR');
 $('camera').textContent=t('Caméra','Camera');
 $('intro').textContent=t('Douze anatomies, 237 familles. Chaque planche impose ses formes à une même photo pour comparer les effets. Touchez une image pour l’agrandir.','Twelve body plans, 237 families. Each plate forces every variant onto the same photograph for comparison. Tap any image to enlarge it.');
 options($('plate'),(fr?noms:plans).map((name,i)=>String(i+1).padStart(2,'0')+' / '+name));
 for(const id of ['mode','variant'])options($(id),styles());
 for(const id of ['prev','backward','next','forward','plate','mode','variant','close']){
  const labels=[t('Précédent','Previous'),t('Suivant','Next'),t('Planche','Plate'),t('Rendu','Rendering'),t('Fermer','Close')];
  $(id).setAttribute('aria-label',labels[({prev:0,backward:0,next:1,forward:1,plate:2,mode:3,variant:3,close:4})[id]]);
 }
}
function draw(canvas,id,mode){
 const y=art.draw(frames.get(page),id,mode),ctx=canvas.getContext('2d');
 if(mode==='thermal'){
  canvas.width=1024;canvas.height=768;
  ctx.putImageData(ThermalPaper.print(ctx,y),0,0);
 }else{
  canvas.width=640;canvas.height=480;
  const image=ctx.createImageData(640,480),d=image.data;
  for(let i=0;i<y.length;i++){d[i*4]=d[i*4+1]=d[i*4+2]=y[i];d[i*4+3]=255}
  ctx.putImageData(image,0,0);
 }
}
function detail(id){
 active=id;
 $('name').textContent=number(id)+' / '+art.name(id,fr);
 draw($('full'),id,$('variant').value);
 if(!$('detail').open)$('detail').showModal();
}
function move(step){
 const begin=first(page),n=first(page+1)-begin;
 detail(begin+(active-begin+n+step)%n);
}
function credit(){
 const item=sources[page],foot=$('credits');
 const link=(text,url)=>Object.assign(document.createElement('a'),{href:url,textContent:text});
 foot.replaceChildren(link(item.title,item.source),' · '+item.author+' · ',link(item.license,item.terms),
  t(' · Recadrage, conversion en gris et déformation par PD1000 sous ',' · Crop, grayscale and distortion by PD1000 under '),
  link('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/'));
}
async function load(index){
 const stamp=++serial;
 page=(index+12)%12;
 $('plate').value=page;
 const grid=$('grid');
 grid.textContent=t('Calcul…','Rendering…');
 if(!frames.has(page)){
  const response=await fetch(page+1+'.bin');
  if(!response.ok)throw Error('Frame unavailable');
  const bytes=new Uint8Array(await response.arrayBuffer());
  if(stamp!==serial)return;
  frames.set(page,bytes);
 }
 credit();grid.replaceChildren();
 for(let id=first(page);id<first(page+1);id++){
  if(stamp!==serial)return;
  const btn=document.createElement('button'),pic=document.createElement('canvas'),tag=document.createElement('small');
  tag.textContent=number(id)+' / '+skin(id);
  btn.append(pic,tag,art.name(id,fr));
  btn.onclick=()=>{$('variant').value=$('mode').value;detail(id)};
  draw(pic,id,$('mode').value);grid.append(btn);
  if(id%3===0)await new Promise(requestAnimationFrame);
 }
}
function error(e){$('grid').textContent=t('Chargement impossible. Rechargez la page.','Could not load this plate. Reload the page.');console.error(e)}
function show(n){load(n).catch(error)}
async function start(){
 labels();
 const [module,credits]=await Promise.all([fetch('proof.wasm').then(r=>r.arrayBuffer()).then(b=>WebAssembly.instantiate(b)),fetch('sources.json').then(r=>r.json())]);
 sources=credits;art=illustrator(module.instance.exports);
 $('plate').onchange=()=>show(+$('plate').value);
 $('mode').onchange=()=>show(page);
 $('prev').onclick=()=>show(page-1);
 $('next').onclick=()=>show(page+1);
 $('locale').onclick=()=>{fr=!fr;labels();show(page)};
 $('close').onclick=()=>$('detail').close();
 $('variant').onchange=()=>detail(active);
 $('forward').onclick=()=>move(1);$('backward').onclick=()=>move(-1);
 document.onkeydown=e=>{
  if(e.target.tagName==='SELECT'||!['ArrowLeft','ArrowRight'].includes(e.key))return;
  const step=e.key==='ArrowLeft'?-1:1;
  if($('detail').open)move(step);else show(page+step);
 };
 show(0);
}
start().catch(error);

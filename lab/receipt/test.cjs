const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const {validate,issues,upgrade}=require('./validate.js');
const web=__dirname+'/../../web/';
const slip=vm.runInThisContext(fs.readFileSync(web+'slip.js','utf8')+';Slip');
const p=slip.initial,source=new Uint8Array(640*480);
validate(p,p);
assert.deepEqual(issues(p),[]);
assert.equal(p.width,736);
assert.deepEqual(p.photo,{x:56,y:0,w:560,h:384,fit:false,pan:50});
for(let y=0;y<480;y++)for(let x=0;x<640;x++)source[y*640+x]=(x+3*y)%256;
const profiles=[new Uint16Array(100),new Uint16Array(52)];
profiles[0][70]=240;profiles[1][12]=48;
const v={profiles,speciesId:'DID 195',species:'ÉVADÉ',tetherValue:'83,8 %',driftValue:'+0,4 S',pulseValue:'162,0 HZ',ubiquityValue:'44'};
const {dots}=slip.render(p,source,'fr',v);
const en=slip.render(p,source,'en',v).dots;
assert.notDeepEqual(dots,en);
const first=slip.render(p,source,'fr',{...v,status:'NOUVELLE',fresh:true}).dots;
const known=slip.render(p,source,'fr',{...v,status:'CONNUE'}).dots;
const field=id=>p.fields.find(f=>f.id===id);
const ink=(data,x,y,w)=>data.subarray(y*p.width+x,y*p.width+x+w).filter(n=>n===0).length;
const strip=field('frequencies');
assert.equal(ink(dots,strip.x,14+70*2,strip.w),21);
assert.equal(ink(dots,strip.x,14+71*2,strip.w),1);
assert.equal(ink(dots,strip.x,228+12*3,strip.w),11);
assert.throws(()=>slip.render(p,source,'en',{...v,profiles:[...profiles].reverse()}));
const badge=field('status');
assert.equal(ink(first,badge.x,badge.y,badge.w),badge.w);
assert.equal(ink(known,badge.x,badge.y,badge.w),0);
assert.notDeepEqual(known,dots);
for(let i=0;i<dots.length;i++){
 if(first[i]===dots[i]&&known[i]===dots[i])continue;
 const x=i%p.width,y=Math.floor(i/p.width);
 assert.ok(x>=badge.x&&x<badge.x+badge.w&&y>=badge.y&&y<badge.y+badge.h);
}
for(const id of [1,9,10,99,100,237]){
 const result=slip.render(p,source,'en',{...v,speciesId:'DID '+id});
 assert.ok(result.words.includes('DID '+id));
 assert.notDeepEqual(result.dots,en);
}
const old=structuredClone(p);old.format='PD1000-receipt-v1';old.fields.splice(-2);
upgrade(old,p);validate(old,p);
assert.ok(old.fields.slice(-2).every(f=>!f.show));
// Centre crop of 640 x 438, with 21 rows trimmed from each end.
for(let y=0;y<384;y++)for(let x=0;x<560;x++){
 const sx=Math.floor((x+.5)*640*256/560)-128,sy=21*256+Math.floor((y+.5)*438*256/384)-128,i=(sx>>8)+(sy>>8)*640;
 const fx=sx&255,fy=sy&255;
 const mix=j=>source[j]*(256-fx)+source[j+1]*fx;
 const l=(mix(i)*(256-fy)+mix(i+640)*fy+32768)>>16;
 assert.equal(dots[y*p.width+56+x],10+((l*200)>>8));
 assert.equal(dots[y*p.width+56+x],en[y*p.width+56+x]);
}
for(const width of [512,672,720,736,1024]){
 const edit=structuredClone(p);
 edit.width=width;edit.photo.w=width-176;
 for(const f of edit.fields)if(f.x>=560)f.x+=width-p.width;
 validate(edit,p);
 for(const fit of [true,false])for(const pan of [0,100]){
  edit.photo.fit=fit;edit.photo.pan=pan;
  assert.equal(slip.render(edit,source,'en',v).dots.length,width*384);
 }
}
for(const bad of [{width:0},{fields:[]},{photo:{...p.photo,w:999}}])assert.throws(()=>validate({...p,...bad},p));
const engine=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(web+'atlas/proof.wasm'))).exports;
const art=vm.runInThisContext(fs.readFileSync(web+'atlas/render.js','utf8')+';illustrator')(engine);
// A three-digit DID, the longest translated name and 100% share a single LCD row.
const screen=vm.runInNewContext(fs.readFileSync(web+'resonance.js','utf8')+`
 const detector=new Resonance(),lcd=new Uint16Array(320*240),draw=lcdText;
 detector.strength=100;
 const spans=[];
 lcdText=(buffer,x,y,text,ink,step=12)=>{
  if(y===8||y===216)spans.push([text,x,x+(text.length-1)*step+10]);
  draw(buffer,x,y,text,ink,step);
 };
 (id,name,fr)=>{
  spans.length=0;
  drawAnalysis(lcd,detector,fr?'NOUVELLE':'NEW',[],name,id,true,fr?'IMPRIMER':'PRINT',id);
  return spans;
 }`);
const sample=fs.readFileSync(web+'atlas/3.bin');
for(let id=1;id<=237;id++){
 for(const fr of [false,true]){
  const name=art.name(id,fr).slice(5);
  const [did,animal,percent,badge,progress,action]=screen(id,name,fr);
  assert.equal(progress[0],id+'/237');
  assert.ok(badge[2]+8<=progress[1] && progress[2]+4<=action[1] && action[2]+4<=284);
  assert.equal(did[0],'DID '+id);
  assert.equal(animal[0],name);
  assert.equal(percent[0],'100%');
  assert.ok(did[1]>=0 && did[2]+4<=animal[1] && animal[2]+4<=percent[1] && percent[2]<=320,name);
 }
 const versions=new Set();
 let relief,anchors;
 for(let i=0;i<5;i++){
  const output=art.draw(sample,id,i);
  versions.add(require('crypto').createHash('sha256').update(output).digest('hex'));
  assert.ok(art.points().length>=4);
  if(i===1){relief=output.slice();anchors=Array.from(art.points())}
  if(i===4){
   assert.deepEqual(Array.from(art.points()),anchors);
   assert.deepEqual(output,art.draw(sample,id,'game'));
   // Changing the core leaves the rest of the exposure intact.
   if(art.material(id)===1)assert.deepEqual(output,relief);
  }
 }
 assert.equal(versions.size,art.material(id)===1?1:5);
}
console.log('Centre-crop raster, presets, import validation and five proofs for every species passed.');

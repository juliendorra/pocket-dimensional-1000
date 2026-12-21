const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
function load(name){
 const bytes=fs.readFileSync(path.resolve(__dirname,name));
 const w=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
 const buf=new Uint8Array(w.memory.buffer,w.buffer(),640*480);
 return {w,buf};
}
const lab=load('lab.wasm'),game=load('../web/hunt.wasm');
const src=Uint8Array.from({length:640*480},(_,i)=>(i%640>>3)%2?78:184);
function render(target,tune=[],x=160,y=120,band=3){
 const {w,buf}=target;
 buf.set(src);
 if(w.tune)w.tune(100,100,100,100,30,...tune);
 const links=w.expose(w.buffer(),2,x,y,band);
 return {image:buf.slice(),links};
}
const first=render(game);
assert.deepEqual(first,render(lab));
assert.ok(first.links>1);
assert.deepEqual(render(lab,[],160,120,0).image,src);
for(const [x,y] of [[160,120],[33,33],[286,206]]){
 const seen=new Set();
 for(let v=0;v<12;v++){
  const auto=render(lab,[0,v],x,y);
  const family=lab.w.morphology();
  seen.add(family);
  assert.deepEqual(auto,render(lab,[family,v],x,y));
  assert.ok(auto.links>0);
  assert.ok(auto.image.some((g,i)=>g<src[i]-40));
  assert.ok(auto.image.some(g=>g>230));
  assert.notDeepEqual(auto.image,render(lab,[family,v+1],x,y).image);
 }
 assert.equal(seen.size,12);
}
const {buf,w}=lab;
for(const band of [1,2,3]){
 buf.fill(130);assert.equal(w.expose(w.buffer(),2,160,120,band),0);
 assert.ok(buf.every(v=>v===130));
}
console.log('Full-frame game matches lab, twelve distinct form indices, repeatable variations, visible highlights and shadows, flat field unchanged.');

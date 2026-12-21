/* A fresh instance cannot inherit a remembered seed from another shot. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const moduleBytes=fs.readFileSync(__dirname+'/../web/zone.wasm');
const wasm=new WebAssembly.Module(moduleBytes);
const boot=()=>new WebAssembly.Instance(wasm).exports;
const game=boot();
function photo(seed,scale){
 const image=new Uint8Array(320*240*scale*scale);
 for(let j=0;j<240*scale;j++)for(let i=0;i<320*scale;i++){
  const x=Math.floor(i/scale),y=Math.floor(j/scale);
  const a=3+seed%9,b=4+seed%13;
  image[j*320*scale+i]=32+(Math.floor((x+y%a)/a)*67+Math.floor(y/b)*seed*13)%192;
 }
 return image;
}
function print(w,seed,scale=2,band=2){
 const pixels=new Uint8Array(w.memory.buffer,w.buffer(),320*240*scale*scale);
 pixels.set(photo(seed,scale));
 const links=w.encounter(w.buffer(),scale,160,120,band);
 assert(links>0);
 assert.equal(w.matched(),0);
 assert(w.morphology()>=1&&w.morphology()<=12);
 return {family:w.morphology(),links,print:pixels.slice()};
}
for(const seed of [1,6,9,13,16,24]){
 const first=print(game,seed);
 for(let j=1;j<=14;j++)print(game,seed+j);
 assert.deepEqual(print(game,seed,2,1),first);
 assert.deepEqual(print(boot(),seed,2,3),first);
 assert.equal(print(game,seed,1).family,first.family);
 game.forget();
 assert.deepEqual(print(game,seed),first);
}
const pixels=new Uint8Array(game.memory.buffer,game.buffer(),640*480);
pixels.fill(128);
assert.equal(game.encounter(game.buffer(),2,160,120,2),0);
assert.equal(game.morphology(),0);
pixels.set(photo(1,2));
assert.equal(game.encounter(game.buffer(),2,160,120,0),0);
console.log('Zone print unchanged across other captures, restart, positive bands and reset. Scale, blank and shutter checks passed.');

// Chroma must affect morphology without leaving state for a later exposure.
function tinted(v,u){
 const y=new Uint8Array(game.memory.buffer,game.buffer(),640*480);
 const grid=new Uint8Array(game.memory.buffer,game.chroma_buffer(),2400);
 y.set(photo(7,2));
 for(let k=0;k<grid.length;k+=2){grid[k]=v;grid[k+1]=u}
 const links=game.encounter_color(game.buffer(),2,game.chroma_buffer());
 return {family:game.morphology(),links,print:y.slice()};
}
assert.deepEqual(tinted(128,128),print(game,7));
const cool=tinted(80,175),warm=tinted(180,82);
assert.notEqual(cool.family,warm.family);
assert.deepEqual(tinted(80,175),cool);
assert.deepEqual(tinted(128,128),print(game,7));
console.log('Fixed luma changes family with colour, neutral matches baseline, no retained palette.');

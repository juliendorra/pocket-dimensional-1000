/* Exercise the shipped WebAssembly at the phone's 640x480 print resolution.
 * The fixture has continuous low-frequency shading plus hard local edges. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const bytes=fs.readFileSync(__dirname+'/../web/'+(process.argv[2]||'hunt.wasm'));
const game=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
const frame=new Uint8Array(game.memory.buffer,game.buffer(),640*480);
function scene(seed,dx=0,dy=0,z=1,light=0){
 let r=seed;
 const levels=Uint8Array.from({length:64*64},()=>{
  r=(Math.imul(r,1664525)+1013904223)>>>0;
  return 20+(r>>>16)%200;
 });
 for(let j=0;j<480;j++)for(let i=0;i<640;i++){
  const u=Math.floor((i-320-dx)/z+480),v=Math.floor((j-240-dy)/z+400);
  frame[j*640+i]=levels[(v>>4)*64+(u>>4)]+light;
 }
}
function capture(seed,match,dx=0,dy=0,z=1,light=0,band=2){
 scene(seed,dx,dy,z,light);
 const links=game.encounter(game.buffer(),2,160,120,band);
 assert(links>0);
 assert.equal(!!game.matched(),match,'seed '+seed+' shift '+[dx,dy,z,light].join(','));
 return frame.slice();
}
const ref=capture(61,false);
assert.deepEqual(capture(61,true),ref);
assert.notDeepEqual(capture(61,true,31,-16,1,7,3),ref);
capture(62,false);
capture(61,true,-8,12,1.12,-6);
game.forget();
assert.deepEqual(capture(61,false),ref);
for(let s=1;s<=11;s++)capture(s,false);
capture(61,true);
capture(12,false);
capture(61,true);
capture(1,false);
game.forget();
frame.fill(128);
assert.equal(game.encounter(game.buffer(),2,160,120,3),0);
assert.equal(game.matched(),0);
console.log('Phone-scale identity, pose variation, interrupted return, reset, LRU eviction and blank scene passed.');

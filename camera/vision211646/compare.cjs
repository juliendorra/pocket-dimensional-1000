/* Compare the two real artifacts at the panel's native bit depth. */
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const dir=path.join(__dirname,'out',process.argv[2]||'emu','build');
const wasm=fs.readFileSync(path.join(__dirname,'../../web/hunt.wasm'));
const w=new WebAssembly.Instance(new WebAssembly.Module(wasm)).exports;
const input=fs.readFileSync(path.join(dir,'input.y8'));
assert.equal(input.length,320*240);
new Uint8Array(w.memory.buffer,w.buffer(),input.length).set(input);
const code=w.scan(w.buffer(),320,160,120);
for(const [file,fr] of [['panel',0],['after',0],['french',1]]){
 const raw=fs.readFileSync(path.join(dir,file+'.rgb'));
 assert.equal(raw.length,320*240*3);
 const screen=new Uint16Array(w.memory.buffer,w.lcd(160,120,code,fr),320*240);
 let diff=0;
 for(let i=0;i<screen.length;i++){
  const pixel=((raw[i*3]>>3)<<11)|((raw[i*3+1]>>2)<<5)|(raw[i*3+2]>>3);
  if(screen[i]!==pixel)diff++;
 }
 console.log(file,diff,'of',screen.length,'pixels differ');
 assert.equal(diff,0);
}
const pixels=new Uint8Array(w.memory.buffer,w.buffer(),input.length);
assert(w.encounter(w.buffer(),1,160,120,code>>8)>0);
const strip=fs.readFileSync(path.join(dir,'receipt.pgm')).subarray(-384*672);
let diff=0;
for(let row=0;row<512;row++)for(let col=0;col<384;col++){
 const gray=pixels[(239-Math.floor(col*5/8))*320+Math.floor(row*5/8)];
 const passes=32-Math.ceil(gray/8);
 if(255-Math.floor(passes*255/32)!==strip[row*384+col])diff++;
}
console.log('Photo',diff,'of',512*384,'dots differ');
assert.equal(diff,0);

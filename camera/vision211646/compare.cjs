/* Compare the two real artifacts at the panel's native bit depth. */
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {execFileSync}=require('node:child_process');
const dir=path.join(__dirname,'out',process.argv[2]||'emu','build');
const wasm=fs.readFileSync(path.join(__dirname,'../../web/hunt.wasm'));
const w=new WebAssembly.Instance(new WebAssembly.Module(wasm)).exports;
const input=fs.readFileSync(path.join(dir,'input.y8'));
assert.equal(input.length,320*240);
new Uint8Array(w.memory.buffer,w.buffer(),input.length).set(input);
const code=w.scan(w.buffer(),320,160,120);
for(const [file,fr] of [['panel',0],['after',0],['french',1]]){
 const raw=execFileSync('python3',['-c',
  "import sys; from PIL import Image; sys.stdout.buffer.write(Image.open(sys.argv[1]).convert('RGB').tobytes())",
  path.join(dir,file+'.png')]);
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

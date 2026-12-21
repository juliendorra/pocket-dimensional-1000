const assert=require('node:assert/strict');
const bytes=require('node:fs').readFileSync(__dirname+'/../web/'+(process.argv[2]||'hunt.wasm'));
const w=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
const input=new Uint8Array(w.memory.buffer,w.buffer(),320*240);
function draw(x,y,fr){
 const raw=input.slice();
 const lcd=new Uint16Array(w.memory.buffer,w.lcd(x,y,w.scan(w.buffer(),320,x,y),fr),320*240);
 assert.deepEqual(input,raw);
 return lcd.slice();
}
for(const [x,y] of [[33,33],[286,206],[160,120]]){
 for(const shade of [0,255]){
  input.fill(shade);
  const a=draw(x,y,1),b=draw(x,y,0);
  assert.notDeepEqual(a,b);
  assert.equal(a[y*320+x],65535);
  for(const k of [y<64?158:0,y>154?30:188])assert.equal(a[320*k],0x44);
 }
}
input.fill(0);
const blank=draw(160,120,0);
for(let y=88;y<152;y++)for(let x=130;x<190;x++)input[y*320+x]=x%4<2?255:0;
const active=draw(160,120,0);
assert.equal(active[120*320+160],0xbfe9);
for(let y=189;y<214;y++){
 assert.deepEqual(active.slice(y*320,y*320+100),blank.slice(y*320,y*320+100));
 assert.deepEqual(active.slice(y*320+220,y*320+320),blank.slice(y*320+220,y*320+320));
}
assert.notDeepEqual(active.slice(193*320,200*320),blank.slice(193*320,200*320));
console.log('LCD 320x240, light/dark fields, edge aim, FR/EN, isolated texture and source preservation passed.');
function luminance(rgb){
 const [r,g,b]=[(rgb>>11)/31,((rgb>>5)&63)/63,(rgb&31)/31]
  .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
 return .2126*r+.7152*g+.0722*b;
}
const bg=luminance(active[0]);
const ratios=[];
for(const [start,stop] of [[0,30],[188,240]]){
 const tones=new Set(active.slice(start*320,stop*320));
 assert(tones.size>1);
 for(const tone of tones)if(tone!==active[0])ratios.push((luminance(tone)+.05)/(bg+.05));
}
assert(Math.min(...ratios)>=7);
console.log('Minimum RGB565 text and trace contrast',Math.min(...ratios).toFixed(1));

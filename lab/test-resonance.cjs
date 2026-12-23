const assert=require('node:assert/strict');
const fs=require('node:fs');
const Resonance=require('../web/resonance.js');
for(const name of ['zone','landmarks']){
 const w=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(__dirname+'/../web/'+name+'.wasm'))).exports;
 const y=new Uint8Array(w.memory.buffer,w.buffer(),320*240);
 const d=new Resonance();
 function texture(width,height){
  y.fill(0);
  for(let j=120-height/2;j<120+height/2;j++)
   for(let i=160-width/2;i<160+width/2;i++)y[j*320+i]=i%4<2?255:0;
 }
 function step(ms){
  const code=w.scan(w.buffer(),320,160,120);
  d.update(y,code,ms);
  return code>>8;
 }
 step(0);
 assert.equal(d.cols.top,96);
 assert.equal(d.rows.top,96);
 assert.equal(d.strength,0);
 for(const [width,height] of [[320,240],[64,240],[320,64]]){
  texture(width,height);
  for(let ms=0;ms<=1500;ms+=100)assert.ok(step(ms));
  assert.equal(d.charge,0);
  assert.equal(d.band,0);
  d.reset();
 }
 texture(64,64);
 const raw=y.slice();
 for(let ms=0;ms<1000;ms+=100){step(ms);assert.equal(d.band,0)}
 assert.equal(d.charge,900);
 assert.equal(d.strength,100);
 const band=step(1000);
 assert.ok(band);
 assert.equal(d.band,band);
 for(const fr of [0,1]){
  const lcd=new Uint16Array(w.memory.buffer,w.lcd(160,120,(band<<8)|d.strength,fr),y.length);
  const old=lcd.slice();
  d.draw(lcd);
  assert.deepEqual(y,raw);
  assert.deepEqual(lcd.slice(216*320),old.slice(216*320));
  assert.equal(lcd[27*320+307],0xbfe9);
  assert.equal(lcd[120*320+160],0xbfe9);
  assert.equal(lcd[121*320+316],0xbfe9);
  assert.equal(lcd[213*320+161],0xbfe9);
  assert.equal(lcd[201*320+308],0x5fff);
 }
 y.fill(0);
 step(1100);
 assert.equal(d.charge,800);
 assert.equal(d.band,0);
 texture(64,64);
 step(1200);step(1400);
 assert.equal(d.band,band);
 step(2400);
 assert.equal(d.charge,0);
 d.reset();
 d.cols.measure=()=>179;
 d.rows.measure=()=>240;
 step(0);
 assert.equal(d.standing,false);
 d.cols.measure=()=>180;
 step(100);
 assert.equal(d.standing,true);
 d.update(y,100,200);
 assert.equal(d.standing,false);
 console.log(name,'profiles, thresholds, timing, layout and luma preservation passed');
}

// Both translations and all IDs fit their 320 × 240 analysis header.
{
 const vm=require('node:vm');
 const analysis=vm.runInNewContext(fs.readFileSync(__dirname+'/../web/resonance.js','utf8')+';drawAnalysis');
 const d=new Resonance(),lcd=new Uint16Array(320*240);
 d.cols.top=d.rows.top=96;d.strength=100;
 const e=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(__dirname+'/../web/zone.wasm'))).exports;
 for(const fr of [0,1])for(let id=1;id<=237;id++){
  const name=Buffer.from(e.memory.buffer,e.codename(id,fr),24).toString().split('\0')[0].replaceAll('@','É');
  assert.ok(name.length&&name.length<=16);
  analysis(lcd,d,fr?'NOUVELLE':'NEW',[],name,id,true,fr?'IMPRIMER':'PRINT',id);
  assert.equal(lcd[211*320+8],0xbfe9);
  const slash=(fr?147:160)-Math.floor((String(id).length+4)*11/2)+11*String(id).length;
  assert.equal(lcd[222*320+slash+4],0xffff);
  for(let y=211;y<235;y++)for(const x of (fr?[106,188]:[106,208]))assert.equal(lcd[y*320+x],0x44);
  assert.equal(lcd[223*320+313],0xbfe9);
  assert.equal(lcd[167*320+30],0x5fff);
  assert.equal(lcd[194*320+30],0x5fff);
  // DID 237 extends to x=79. The widest name starts at x=86.
  for(let y=4;y<24;y++)for(const x of [82,264])assert.equal(lcd[y*320+x],0x44);
 }
 console.log('237 bilingual headers, discovery badge, two traces and print arrow passed');
}

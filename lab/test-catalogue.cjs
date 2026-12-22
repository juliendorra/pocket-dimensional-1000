// Run from the repository root. Optional output folder for full-size PDF proofs.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const path='web/atlas/';
const engine=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(path+'proof.wasm'))).exports;
const {name,draw,material,points}=vm.runInThisContext(fs.readFileSync(path+'render.js','utf8')+';illustrator')(engine);
const list=[],images=new Set(),masks=[];
const fixed=fs.readFileSync(path+'5.bin');
function mask(pixels){
 const m=new Float32Array(32*24);
 for(let y=0;y<480;y++)for(let x=0;x<640;x++)
  if(!pixels[y*640+x])m[Math.floor(y/20)*32+Math.floor(x/20)]++;
 const scale=Math.hypot(...m);
 assert.ok(scale>0);
 return m.map(v=>v/scale);
}
for(let id=1;id<=237;id++){
 const page=id<=180?Math.ceil(id/20):9+Math.ceil((id-180)/19);
 const f=fs.readFileSync(path+page+'.bin');
 assert.equal(f.length,309600);
 const r=draw(f,id,'game'),hits=points();
 assert.ok(hits.length>=4 && hits.length<320*4);
 hits.forEach((v,i)=>assert.ok(v>=0&&v<(i%2?480:640)));
 const old=draw(f,id,'threads'),plain=draw(f,id,'relief');
 assert.notDeepEqual(plain,old);
 assert.deepEqual(r,[plain,old,draw(f,id,'hybrid')][material(id)]);
 assert.equal(engine.morphology(),page);

 assert.deepEqual(draw(f,id,'game'),r);
 images.add(require('node:crypto').createHash('sha256').update(r).digest('hex'));
 const shape=draw(fixed,id,'shape');
 masks.push(mask(shape));
 if(process.argv[2])fs.writeFileSync(process.argv[2]+'/'+id+'.mask',shape);
 const en=name(id,false),fr=name(id,true);
 for(const text of [en,fr])assert.match(text,/^[A-Z]{2}-[1-9A-K] [A-ZÉ0-9-]+(?: [A-ZÉ0-9-]+)?$/);
 assert.equal(en.slice(0,4),fr.slice(0,4));
 list.push({id,page,en,fr,material:material(id)});
 if(process.argv[2])fs.writeFileSync(process.argv[2]+'/'+id+'.gray',r);
}
for(const lang of ['en','fr'])assert.equal(new Set(list.map(item=>item[lang])).size,237);
assert.equal(images.size,237);
if(process.argv[2])fs.writeFileSync(process.argv[2]+'/index.json',JSON.stringify(list));
assert.deepEqual([0,1,2].map(n=>list.filter(row=>row.material===n).length),[189,12,36]);
console.log('237 distinct prints and bilingual entries, 189 relief, 12 filaments, 36 hybrid.');

let max=0,closest;
for(let i=0;i<masks.length;i++)for(let j=0;j<i;j++){
 for(let flip=0;flip<4;flip++){
  let score=0;
  for(let y=0;y<24;y++)for(let x=0;x<32;x++)
   score+=masks[i][y*32+x]*masks[j][(flip&1?23-y:y)*32+(flip&2?31-x:x)];
  if(score>max){max=score;closest=[j+1,i+1]}
 }
}
console.log('Closest silhouette pair, including reflections',closest,max);
assert.ok(max<.86);

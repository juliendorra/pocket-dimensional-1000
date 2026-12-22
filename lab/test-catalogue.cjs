// Run from the repository root. Optional output folder for full-size PDF proofs.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const path='web/atlas/';
const engine=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(path+'proof.wasm'))).exports;
const {name,draw}=vm.runInThisContext(fs.readFileSync(path+'render.js','utf8')+';illustrator')(engine);
const list=[],images=new Set();
for(let id=1;id<=237;id++){
 const page=id<=180?Math.ceil(id/20):9+Math.ceil((id-180)/19);
 const f=fs.readFileSync(path+page+'.bin');
 assert.equal(f.length,309600);
 const r=draw(f,id,'relief'),old=draw(f,id,'threads');
 assert.equal(engine.morphology(),page);
 assert.notDeepEqual(r,old);
 assert.deepEqual(draw(f,id,'relief'),r);
 images.add(Buffer.from(r).toString('base64'));
 const en=name(id,false),fr=name(id,true);
 for(const text of [en,fr])assert.match(text,/^[A-ZÉ ]{3,21}$/);
 list.push({id,page,en,fr});
 if(process.argv[2])fs.writeFileSync(process.argv[2]+'/'+id+'.gray',r);
}
for(const lang of ['en','fr'])assert.equal(new Set(list.map(item=>item[lang])).size,237);
assert.equal(images.size,237);
if(process.argv[2])fs.writeFileSync(process.argv[2]+'/index.json',JSON.stringify(list));
console.log('237 unique bilingual entries, repeatable relief and matching filament proof for each.');

// Run from the project root with a scratch output directory.
const fs=require('node:fs'),vm=require('node:vm');
const dst=process.argv[2],root='web/atlas/';
const engine=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(root+'proof.wasm'))).exports;
const art=vm.runInThisContext(fs.readFileSync(root+'render.js','utf8')+';illustrator')(engine);
const pages=[];
for(const [id,frame] of [[24,3],[24,8],[24,5],[195,4],[12,10],[87,1]]){
 const photo=fs.readFileSync(root+frame+'.bin');
 const marks=[];
 for(const style of ['source','threads','relief','hybrid']){
  const data=art.draw(photo,id,style);
  fs.writeFileSync(dst+'/'+pages.length+'-'+style+'.gray',data);
  if(style!=='source')marks.push(art.points());
 }
 pages.push({frame,id,marks,style:art.material(id),name:art.name(id,0)});
}
fs.writeFileSync(dst+'/evidence.json',JSON.stringify(pages));

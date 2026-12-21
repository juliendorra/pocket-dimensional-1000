// Re-run downloaded field records without transmitting them anywhere.
import {readFileSync as read} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {isDeepStrictEqual} from 'node:util';
import vm from 'node:vm';
const runPair=vm.runInNewContext(read(new URL('pair.js',import.meta.url),'utf8')+';runPair');
const boot=k=>new WebAssembly.Instance(new WebAssembly.Module(read(new URL('../web/'+k+'.wasm',import.meta.url)))).exports;
export async function replay(items){
 const results=[],engines={zone:boot('zone'),landmarks:boot('landmarks')};
 let session,sequence,complete;
 for(const {meta:m,pictures:p} of items.slice().sort((a,b)=>a.meta.session.localeCompare(b.meta.session)||a.meta.sequence-b.meta.sequence)){
  if(m.session!==session){session=m.session;sequence=0;complete=true;engines.landmarks.forget()}
  if(m.sequence!==++sequence)complete=false;
  const source=Buffer.from(p.y8,'base64');
  if(source.length!==640*480)throw Error('Missing 640 × 480 luminance input');
  const {results:r}=runPair(engines,source,m.x,m.y,m.band);
  const match=key=>isDeepStrictEqual(JSON.parse(JSON.stringify(r[key])),JSON.parse(JSON.stringify(m.results[key])));
  results.push({id:m.id,reference:m.reference,label:m.label,zone:match('zone'),landmarks:complete?match('landmarks'):null});
 }
 return {exact:results.filter(r=>r.zone&&r.landmarks).length,results};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 if(!process.argv[2])throw Error('Pass one or more downloaded camera JSON files.');
 console.log(JSON.stringify(await replay(process.argv.slice(2).map(p=>JSON.parse(read(p)))),null,2));
}

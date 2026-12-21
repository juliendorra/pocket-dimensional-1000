import assert from 'node:assert/strict';
import vm from 'node:vm';
import {local} from './local.mjs';
import app from './dist/server/index.js';
const env=local(),origin='https://local.test';
async function call(path,method='GET',body,user='a',from=origin){
 const headers={'X-Field-Camera':'1',origin:from};
 if(user)headers['oai-authenticated-user-id']=user;
 return app.fetch(new Request(origin+path,{method,headers,body}),env);
}
const page=await (await call('/')).text();
const elements=new Map();
class Elem{
 constructor(tag){
  this.tag=tag;this.children=[];this.dataset={};this.style={};this.width=320;this.height=240;
  this.videoWidth=640;this.videoHeight=480;this.readyState=4;this.paused=false;
 }
 append(...children){this.children.push(...children)}
 replaceChildren(){this.children=[]}
 setAttribute(k,v){this[k]=v}
 removeAttribute(k){delete this[k]}
 play(){}
 close(){this.open=false;this.onclose?.()}
 showModal(){this.open=true}
 toDataURL(){
  // High-frequency thermal prints can be much larger than the color source.
  const length=this.width>640?720000:144000;
  return 'data:image/jpeg;base64,/9j/'+'A'.repeat(length-4);
 }
 getContext(){
  return {canvas:this,createImageData:(width,height)=>({width,height,data:new Uint8ClampedArray(width*height*4)}),
   drawImage(){},putImageData(img){assert(img.data.length>0)},
   getImageData:(x,y,w,h)=>{
    const data=new Uint8ClampedArray(w*h*4);
    for(let i=0;i<w*h;i++)data.fill(((i>>2)%2)*220+10,i*4,i*4+4);
    return {data};
   }};
 }
}
for(const [,tag,id] of page.matchAll(/<([a-z0-9]+) [^>]*?id="([^"]+)"/g))elements.set(id,new Elem(tag));
const el=id=>elements.get(id),video=new Elem('video');
for(const label of ['same','different','unsure']){const b=new Elem('button');b.dataset.label=label;el('choices').append(b)}
const document={hidden:false,documentElement:{},getElementById:el,createElement:t=>new Elem(t),
 querySelector:()=>video,querySelectorAll:()=>[],addEventListener(){}};
let locationCb,blocked=false;
const stream={getTracks:()=>[],getVideoTracks:()=>[{}]};
const context=vm.createContext({crypto,console,atob,btoa,document,setInterval(){},window:{scrollTo(){},addEventListener(){}},
 navigator:{language:'en',mediaDevices:{getUserMedia:async opts=>{assert.equal(opts.audio,false);assert.equal(opts.video.facingMode.ideal,'environment');return stream}},
 geolocation:{watchPosition:f=>{locationCb=f;return 0},clearWatch(){}}},
 fetch:(path,o)=>{if(blocked)throw Error('offline');return call(path,o.method,o.body)}});
const run=code=>vm.runInContext(code,context);
run(page.split('<script>')[1].split('</script>')[0]);
await new Promise(r=>setImmediate(r));
assert(run('engines.zone'));
await el('start').onclick();
assert.equal(run('band'),3);
assert.equal(el('view').onpointerdown,undefined);
assert.equal(el('view').onpointermove,undefined);
el('plus').onclick();
assert.equal(run('zoom'),1.5);
el('gps').onclick();
const fix=(latitude,accuracy=4)=>locationCb({timestamp:Date.now(),coords:{latitude,longitude:10,accuracy}});
fix(45);
el('shutter').onclick();
assert.equal(run('tab'),'review');
assert.equal(run('draft.meta.x'),160);
assert.equal(run('draft.meta.y'),120);
assert.equal(run('draft.meta.zoom'),1.5);
assert.equal((await (await call('/shots')).json()).length,0);
assert.equal(run('draft.meta.results.landmarks.matched'),false);
el('discard').onclick();
el('shutter').onclick();
assert.equal(run('draft.meta.results.landmarks.matched'),false);
assert.equal(run('draft.pictures.zone.length'),720000);
assert.equal(run('draft.pictures.landmarks.length'),720000);
const firstDraft=run('draft');
assert.equal((await call('/shots','POST',JSON.stringify({...firstDraft,pictures:{...firstDraft.pictures,zone:'bad!'}}))).status,400);
assert.equal((await call('/shots','POST',JSON.stringify({...firstDraft,pictures:{...firstDraft.pictures,y8:'AAAA'}}))).status,400);
assert.equal((await call('/shots','POST','X'.repeat(6*1024*1024+1))).status,413);
blocked=true;await el('send').onclick();assert(run('draft'));assert(!el('backup').hidden);blocked=false;
run("failure(Error('413'))");assert.match(el('error').textContent,/6 MiB/);
run("failure(Error('401'))");assert.match(el('error').textContent,/sign in/);
await el('send').onclick();assert.equal(run('sequence'),1);assert(el('backup').hidden);
const saved=run('ref.meta');
fix(45.00002);run('tick();capture()');
assert.equal(run('draft.meta.results.landmarks.matched'),true);
assert.equal(run('comparePlaces(ref.meta,draft.meta).suggestion'),'same');
el('choices').children[1].onclick();
await el('send').onclick();assert.equal(run('sequence'),2);
const second=run('ref.meta');
assert.equal(second.label,'different');assert.equal(second.comparison.suggestion,'same');
assert.equal(second.reference,saved.id);assert.equal(second.repeated.zone,true);
assert.equal(run('comparePlaces(ref.meta,{...ref.meta,time:ref.meta.time+601000}).visit'),'return');
assert.equal(run('comparePlaces(ref.meta,{...ref.meta,gps:null}).suggestion'),'unsure');
fix(45.00001,120);assert.equal(run('comparePlaces(ref.meta,{time:Date.now(),gps:pointed()}).suggestion'),'unsure');
fix(45.03);assert.equal(run('comparePlaces(ref.meta,{time:Date.now(),gps:pointed()}).suggestion'),'different');
el('gps').onclick();assert.equal(run('pointed()'),null);
el('lang').onclick();assert.equal(document.documentElement.lang,'fr');
el('library').onclick();assert.equal(el('list').children.length,2);
assert.equal((await call('/shots','GET',null,null)).status,401);
assert.equal((await call('/shots/'+saved.id,'GET',null,'b')).status,404);
assert.equal((await call('/shots','POST','{}','a','https://other.invalid')).status,403);
assert.equal((await call('/shots','POST','{}')).status,400);
const get=async id=>(await call('/shots/'+id)).json();
const item=await get(saved.id);
assert.equal(item.pictures.y8.length,409600);
assert.equal((await call('/shots','POST',JSON.stringify(item))).status,200);
assert.equal((await (await call('/shots')).json()).length,2);
async function tool(name,args={},user='a'){
 const rpc={method:'tools/call',params:{name,arguments:args},id:1};
 return (await (await call('/mcp','POST',JSON.stringify(rpc),user)).json()).result;
}
const list=(await tool('list_field_captures')).content[0].text;
assert.equal(JSON.parse(list).length,2);assert(!list.includes('"lat"'));
assert((await tool('view_field_capture',{id:saved.id},'b')).isError);
assert.equal((await tool('view_field_capture',{id:saved.id})).content.length,4);
assert.equal(JSON.parse((await tool('view_field_capture',{id:saved.id,mode:'y8'})).content[1].text).y8,item.pictures.y8);
const input=[item,await get(second.id)];
const {replay}=await import('./replay.mjs');
const result=await replay(input);
assert.equal(result.exact,2);
assert.equal((await call('/shots/'+saved.id,'DELETE')).status,200);
assert.equal((await call('/shots/'+saved.id)).status,404);
console.log('Paired rendering, rollback, private review, GPS labels, manual correction, retry, archive, authorization, MCP, replay and deletion passed.');

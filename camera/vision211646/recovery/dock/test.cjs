const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const path=__dirname+'/../../out/dock/site/';
const read=f=>fs.readFileSync(path+f);
const mock=()=>({children:[],append(...a){this.children.push(...a)},replaceChildren(){this.children=[]},setAttribute(){},getContext:()=>new Proxy({}, {get:()=>()=>{}})});
const el={},node=id=>el[id]??=mock();
const ctx=vm.createContext({document:{documentElement:{},getElementById:node,createElement:mock},navigator:{language:'en',usb:{}},window:{isSecureContext:true},fetch:async f=>({ok:true,arrayBuffer:async()=>read(f)}),TextDecoder,TextEncoder,crypto,setTimeout,clearTimeout,Uint8Array,DataView,Uint32Array,WebAssembly});
for(const f of ['catalog.js','transport.js','ui.js'])vm.runInContext(read(f).toString(),ctx);
const {games,buttons,dock,words,word,join,simulator,rehearse,connectDevice}=vm.runInContext('({games,buttons,dock,words,word,join,simulator,rehearse,connectDevice})',ctx);
const sim=()=>simulator(read('receiver.wasm'));
const noop=()=>{};
function fake(id){
 const receive=sim();let reply;
 return {vendorId:0x1908,productId:0x3319,productName:'JT5295 SDK Debug',claimInterface:noop,
 open(){this.opened=true},close(){this.opened=false},
 configuration:{interfaces:[{interfaceNumber:0,alternate:{interfaceClass:255,endpoints:['in','out'].map(direction=>({direction,type:'bulk',endpointNumber:1}))}}]},
 async transferOut(ep,p){
  assert.equal(ep,1);assert.equal(word(p,16),p.length-24);
  assert([0,16].includes(p[5]));
  const a=p[5]===0?new TextEncoder().encode(JSON.stringify({protocol:1,board:'vision-211646-jt5295',build_id:id,max_payload:4096})):await receive(word(p,12),p.slice(24));
  reply=join(join(p.slice(0,16),words(a.length,0)),a);
  return {bytesWritten:p.length,status:'ok'};
 },
 async transferIn(){return {status:'ok',data:new DataView(reply.buffer)}}
 };
}
(async()=>{
 for(const [i,g] of games.entries()){
  buttons[i].onclick();await node('test').onclick();assert.match(node('result').textContent,/Simulation passed/);
  let usb=fake(dock);ctx.navigator.usb.requestDevice=async()=>usb;
  await node('send').onclick();assert.match(node('result').textContent,/Upload verified/);assert(!usb.opened);
  usb=fake(g.build);await node('check').onclick();assert.match(node('result').textContent,/Running build verified/);
  await node('send').onclick();assert.match(node('result').textContent,/Stopped/);
  usb=fake(dock);usb.productName='BLDR v1.00';await node('send').onclick();assert.match(node('result').textContent,/Stopped/);
  const bytes=read(g.id+'.pd1');
  const altered=Buffer.from(bytes);altered[altered.length-1]^=1;
  const sha=Buffer.from(await crypto.subtle.digest('SHA-256',altered)).toString('hex');
  // Even a changed browser digest plus a matching CRC must fail in the camera.
  await assert.rejects(rehearse(altered,{...g,sha},sim(),noop),/refused/);
  const r=sim();
  await assert.rejects(rehearse(bytes,g,(cmd,p)=>{if(cmd===3)p[4]^=1;return r(cmd,p)},noop));
  await rehearse(bytes,g,r,noop);
  await assert.rejects(rehearse(bytes,g,r,noop));
  console.log(g.id,'simulation, mock USB, app ID, wrong device, tamper, offset, retry and lock passed');
 }
 node('lang').onclick();await node('test').onclick();assert.match(node('result').textContent,/Simulation réussie/);
})();

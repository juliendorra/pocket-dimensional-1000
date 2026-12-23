const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const api=vm.runInThisContext(fs.readFileSync(__dirname+'/transport.js','utf8')+';({inspect,rehearse,connectDevice,simulator,word,words,join,crc})');
const {inspect,rehearse,connectDevice,simulator,word,words,join,crc}=api;
const dir=process.argv[2]+'/';
const data=fs.readFileSync(dir+'trial.pd1'),release=JSON.parse(fs.readFileSync(dir+'release.json'));
const sim=()=>simulator(fs.readFileSync(dir+'receiver.wasm'));
const nop=()=>{};
function fake(){
 const receive=sim();
 let response;
 return {vendorId:0x1908,productId:0x3319,productName:'JT5295 SDK Debug',open:nop,claimInterface:nop,
 configuration:{interfaces:[{interfaceNumber:0,alternate:{interfaceClass:255,endpoints:['in','out'].map(direction=>({direction,type:'bulk',endpointNumber:1}))}}]},
 async transferOut(ep,p){
  assert.equal(ep,1);assert.equal(word(p,16),p.length-24);
  const a=p[5]===0?new TextEncoder().encode(JSON.stringify({protocol:1,board:'vision-211646-jt5295',build_id:release.build,max_payload:4096})):await receive(word(p,12),p.slice(24));
  response=join(join(p.slice(0,16),words(a.length,0)),a);
  return {bytesWritten:p.length,status:'ok'};
 },
 async transferIn(){return {status:'ok',data:new DataView(response.buffer)}}
 };
}
async function test(){
 await inspect(data,release);
 await rehearse(data,release,await connectDevice(fake(),release),nop);
 await assert.rejects(connectDevice({...fake(),productName:'BLDR v1.00'},release));
 await assert.rejects(connectDevice(fake(),{...release,build:'other'}));
 const disk=fake();disk.configuration.interfaces[0].alternate.interfaceClass=8;
 await assert.rejects(connectDevice(disk,release));
 const missing=data.indexOf('PD1000-USB-RAM1');
 for(const off of [0,8,12,16,36,missing,data.length-1]){
  let broken=Buffer.from(data);broken[off]^=1;let calls=0;
  await assert.rejects(rehearse(broken,release,()=>{calls++},nop));assert.equal(calls,0);
 }
 await assert.rejects(inspect(data.subarray(1),release));
 const token=123;
 for(const fault of ['drop','corrupt','repeat','offset','old','ack']){
  const recv=sim();let i=0;
  await assert.rejects(rehearse(data,release,async(cmd,p)=>{
   if(cmd===3&&++i===4){
    if(fault==='drop')throw Error('offline');
    if(fault==='corrupt')p[20]^=1;
    if(fault==='repeat')await recv(cmd,p);
    if(fault==='offset')p[4]^=1;
    if(fault==='old')p[0]^=1;
    if(fault==='ack'){const a=await recv(cmd,p);a[24]^=1;return a}
   }
   return recv(cmd,p);
  },nop));
  await rehearse(data,release,recv,nop);
 }
 for(const bad of [words(token,211646,1048577,1),words(token,123,4,0),words(token,211646,0,1)]){
  const recv=sim();await recv(1,words(token));await assert.rejects(recv(2,bad));
 }
 const recv=sim();await recv(1,words(token));await recv(2,words(token,211646,data.length,crc(data)));
 await assert.rejects(recv(4,words(token)));
 await assert.rejects(recv(1,new Uint8Array(4097)));
 console.log('Passed package, board, USB class, identity, stream, fault, retry and checksum checks.');
}
test().catch(e=>{console.error(e);process.exitCode=1});

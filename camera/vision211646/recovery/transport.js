'use strict';
// Strict framing for the SDK vendor interface. No mass storage, raw memory or SPI.
const words=(...args)=>{
 const out=new Uint8Array(4*args.length), view=new DataView(out.buffer);
 args.forEach((v,i)=>view.setUint32(i*4,v,true));return out;
};
const word=(a,n)=>new DataView(a.buffer,a.byteOffset,a.byteLength).getUint32(n,true);
const join=(a,b)=>{let r=new Uint8Array(a.length+b.length);r.set(a);r.set(b,a.length);return r};
const str=a=>new TextDecoder().decode(a);
function check(ok,msg){if(!ok)throw Error(msg)}
function crc(bytes){
 let c=-1;
 for(let b of bytes){
  c^=b;
  for(let i=0;i<8;i++)c=(c>>>1)^((0-(c&1))&0xedb88320);
 }
 return ~c>>>0;
}
async function inspect(data,release){
 check(data.length===release.size&&data.length<=1048576,'Unexpected file size');
 check(str(data.slice(0,8))==='PD1TRIAL'&&word(data,8)===211646&&word(data,12)===1,'Wrong board or protocol');
 check(str(data.slice(16,32))===release.build&&word(data,32)+word(data,36)+40===data.length,'Invalid manifest');
 check(str(data).includes('PD1000-USB-RAM1'),'Missing receiver');
 const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',data));
 check(Array.from(hash,x=>x.toString(16).padStart(2,'0')).join('')===release.sha,'Unrecognized or modified build');
}
function timed(task){
 let timer;
 const stop=new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('USB timeout')),5000)});
 return Promise.race([task,stop]).finally(()=>clearTimeout(timer));
}
async function connectDevice(dev,release){
 check(dev.vendorId===0x1908&&dev.productId===0x3319&&(dev.productName==='JT5295 SDK Debug'||release.products?.includes(dev.productName)),'Select JT5295 SDK Debug');
 await timed(dev.open());
 if(!dev.configuration)await timed(dev.selectConfiguration(1));
 const all=dev.configuration.interfaces;
 check(all.length===1,'Unexpected USB configuration');
 const it=all[0],alt=it.alternate;
 check(alt.interfaceClass===255&&alt.endpoints.length===2&&['in','out'].every(d=>alt.endpoints.some(e=>e.direction===d&&e.endpointNumber===1&&e.type==='bulk')),'Wrong interface');
 await timed(dev.claimInterface(it.interfaceNumber));
 let seq=0;
 async function exchange(op,cmd,p){
  const header=join(Uint8Array.of(65,80,88,68,1,op,0,1),words(++seq,cmd,p.length,0));
  const packet=join(header,p);
  const tx=await timed(dev.transferOut(1,packet));
  check(tx.status==='ok'&&tx.bytesWritten===packet.length,'Incomplete USB send');
  const rx=await timed(dev.transferIn(1,4120));
  check(rx.status==='ok'&&rx.data&&rx.data.byteLength>=24,'No response');
  const frame=new Uint8Array(rx.data.buffer,rx.data.byteOffset,rx.data.byteLength);
  check(frame.length<=4120&&header.slice(0,16).every((v,i)=>v===frame[i])&&word(frame,16)===frame.length-24&&word(frame,20)===0,'Unexpected response or receiver unavailable');
  return frame.slice(24);
 }
 const info=JSON.parse(str(await exchange(0,0,new Uint8Array())));
 if(release.identify)release.identify(info);
 check(info.protocol===1&&info.max_payload===4096&&info.board==='vision-211646-jt5295'&&info.build_id===release.build,'Run the matching test build first');
 return (cmd,p)=>exchange(16,cmd,p);
}
function simulator(wasm){
 const api=new WebAssembly.Instance(new WebAssembly.Module(wasm)).exports;
 const bytes=new Uint8Array(api.memory.buffer,api.buffer(),4136);
 return async (cmd,p)=>{
  check(p.length<=4096,'Frame too large');bytes.set(p);
  check(!api.receive(cmd,p.length),'Receiver refused packet');
  return bytes.slice(4096);
 };
}
async function rehearse(data,release,exchange,progress){
 await inspect(data,release);
 const token=crypto.getRandomValues(new Uint32Array(1))[0]||1;
 const sum=crc(data);
 async function request(cmd,p,offset){
  const ack=await exchange(cmd,join(words(token),p));
  check(ack.length===40&&str(ack.slice(0,16))==='PD1000-USB-RAM1\0'&&word(ack,16)===211646&&word(ack,20)===1&&word(ack,24)===token&&word(ack,28)===offset&&word(ack,36)===cmd,'Invalid receiver, challenge or position');
  if(cmd===4)check(word(ack,32)===sum,'Final checksum mismatch');
 }
 await request(1,words(),0);
 await request(2,words(211646,data.length,sum),0);
 for(let i=0;i<data.length;i+=4088){
  const part=data.subarray(i,i+4088);
  await request(3,join(words(i),part),i+part.length);
  await progress(i+part.length,data.length);
 }
 await request(4,words(),data.length);
}

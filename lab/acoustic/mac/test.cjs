const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/../../../camera/vision211646/out/audio-link/Acoustic.html','utf8');
const nodes={};const node=id=>nodes[id]??={};
let proc,played,stops=0,closed=0,timer,refuse=false;
const fake=()=>({connect(){},disconnect(){}});
class Audio{
 constructor(){this.sampleRate=48000;this.currentTime=0}
 async resume(){}
 async close(){closed++}
 createMediaStreamSource(){return fake()}
 createScriptProcessor(){return proc=fake()}
 createBuffer(c,n){const a=new Float32Array(n);return {getChannelData:()=>a}}
 createBufferSource(){return {...fake(),start(){played=this.buffer.getChannelData(0)},stop(){}}}
}
const tr={getSettings:()=>({sampleRate:48000}),stop(){stops++}};
const ctx=vm.createContext({document:{documentElement:{},getElementById:node},navigator:{language:'en',mediaDevices:{async getUserMedia(){
 if(refuse)throw {name:'NotAllowedError'};
 return {getTracks:()=>[tr],getAudioTracks:()=>[tr]};
}}},window:{},atob,AudioContext:Audio,setTimeout(fn,d){timer=fn;return d},clearTimeout(){}});
vm.runInContext(html.split('<script>')[1].split('</script>')[0],ctx);
function input(values){
 for(let i=0;i<values.length;i+=2048){
  const block=new Float32Array(2048);block.set(values.slice(i,i+2048));
  const output=new Float32Array(2048).fill(1);
  proc.onaudioprocess({inputBuffer:{getChannelData:()=>block},outputBuffer:{getChannelData:()=>output}});
  assert(!output.some(Boolean));
 }
}
const scores=id=>[0,1,2].map(n=>node(id+n).textContent[0]).join('');
(async()=>{
 assert.equal(node('status').textContent,'Ready');
 const checkOrder=async()=>{
  const reference=played;
  const band=3*24960;
  for(const [id,order] of [['first',[0,1]],['second',[1,0]]]){
   await node(id).onclick();assert(node('loop').disabled);assert(node('second').disabled);
   assert.equal(played.length,2*band);
   for(const [i,b] of order.entries())
    assert.deepEqual(played.slice(i*band,(i+1)*band),reference.slice(b*band,(b+1)*band));
   const emitted=played;
   vm.runInContext('active.source.onended()',ctx);
   assert(!node('first').disabled);
   await node('listen').onclick();input(emitted);timer();
   assert.equal(scores('listen'),'330');
  }
  console.log('Both A/B orders verified against original packet bytes and receiver');
 };
 await node('loop').onclick();assert.equal(played.length,9*24960);
 assert(played.every(v=>Math.abs(v)<.04));input(played);timer();
 assert.equal(scores('loop'),'333');assert.equal(stops,1);
 await node('send').onclick();vm.runInContext('active.source.onended()',ctx);
 assert.equal(stops,1);
 if(process.env.MAC_PCM)fs.writeFileSync(process.env.MAC_PCM,Buffer.from(Int16Array.from(played,x=>x*32768).buffer));
 await node('listen').onclick();input(played.slice(0,24960));input(played.slice(0,24960));timer();
 assert.equal(scores('listen'),'100');
 await node('listen').onclick();input(new Float32Array(60000));timer();
 assert.equal(scores('listen'),'000');
 await node('listen').onclick();node('stop').onclick();
 assert.equal(stops,4);assert.equal(closed,5);
 refuse=true;await node('loop').onclick();assert.match(node('status').textContent,/NotAllowedError/);
 refuse=false;node('lang').onclick();assert.equal(node('send').textContent,'Émettre');
 await node('listen').onclick();ctx.document.hidden=true;ctx.document.onvisibilitychange();
 assert.equal(stops,5);assert.equal(closed,7);
 ctx.document.hidden=false;await checkOrder();
 console.log('Mock Mac speaker/mic, 9 packets, duplicates, silence, denied permission, French, cancel and page hide passed');
 if(process.argv[2]){
  // The emulator WAV header uses the initial idle rate. In the fallback
  // test every nonzero sample is in the subsequent 32 kHz DAC run.
  const data=fs.readFileSync(process.argv[2]),p=data.indexOf('data')+8;
  const raw=new Int16Array(data.buffer,data.byteOffset+p,(data.length-p)/2);
  const x=new Float32Array(Math.floor(raw.length*1.5)-2);
  for(let i=0;i<x.length;i++){
   const j=Math.floor(i*2/3),f=i*2/3-j;
   x[i]=(raw[j]*(1-f)+raw[j+1]*f)/32768;
  }
  await node('listen').onclick();input(x);timer();
  console.log('Emulator fallback decoded counts',scores('listen'));
  assert.equal(scores('listen'),'330');
 }
})()

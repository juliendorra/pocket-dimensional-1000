const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const lib=fs.readFileSync(__dirname+'/link.wasm');
const e=new WebAssembly.Instance(new WebAssembly.Module(lib)).exports;
const pcm=new Int16Array(e.memory.buffer,e.samples(),24960);
for(let band=0;band<3;band++)for(let id=1;id<=237;id++){
 const n=e.send_id(48000,band,id),wave=pcm.slice(0,n);
 assert.equal(n,24960);assert(e.listen(48000,band));
 const results=[];
 for(let j=0;j<n;j+=2048){
  const block=wave.slice(j,j+2048);pcm.set(block);
  const x=e.process_pcm(block.length);if(x)results.push(x);
 }
 assert.deepEqual(results,[id]);
}
const nodes={};let proc,played,streamEnded=false,sessionClosed=false;
function node(id){
 return nodes[id]??={selectedIndex:0,valueAsNumber:159,reportValidity:()=>true};
}
const fake=()=>({connect(){},disconnect(){}});
class Audio{
 constructor(){this.sampleRate=48000}
 async resume(){}
 async close(){sessionClosed=true}
 createMediaStreamSource(){return fake()}
 createScriptProcessor(){return proc=fake()}
 createBuffer(c,n){const a=new Float32Array(n);return {getChannelData:()=>a}}
 createBufferSource(){return {...fake(),start(){played=this.buffer.getChannelData(0);this.onended()}}}
}
const ctx=vm.createContext({document:{documentElement:{},getElementById:node},navigator:{language:'en',mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop(){streamEnded=true}}]})}},
 window:{AudioContext:Audio},setTimeout,clearTimeout,fetch:async()=>({arrayBuffer:()=>lib})});
vm.runInContext(html.split('<script>')[1].split('</script>')[0],ctx);
(async()=>{
 assert(!played&&!proc);
 await node('test').onclick();assert.match(node('status').textContent,/Simulation passed/);
 await node('send').onclick();assert(played.length===24960);
 await new Promise(resolve=>setTimeout(resolve,200));
 await node('listen').onclick();assert.match(node('status').textContent,/Listening/);
 for(let i=0;i<played.length&&proc.onaudioprocess;i+=2048){
  const inputBuffer={getChannelData:()=>played.slice(i,i+2048)};
  proc.onaudioprocess({inputBuffer,outputBuffer:{getChannelData:()=>new Float32Array(2048)}});
 }
 assert.match(node('status').textContent,/Received · ID 159/);assert(streamEnded&&sessionClosed);
 await node('listen').onclick();await node('listen').onclick();
 assert.match(node('status').textContent,/Stopped/);
 node('lang').onclick();assert.equal(node('listen').textContent,'Écouter');
 console.log('WASM 711 packets, mock audio send, receive, stop and language switch passed');
})()

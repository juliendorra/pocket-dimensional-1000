// Exercise the game with a fake camera clock and a real zone.wasm.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const read=name=>fs.readFileSync(__dirname+'/../web/'+name);
const nodes=new Map();
let nextFrame,light=false,clock=0,watchdog;
const track={
 getCapabilities:()=>({torch:true}),
 getSettings:()=>({torch:light}),
 async applyConstraints({advanced}){light=advanced[0].torch},
 stop(){light=false}
};
const pixels=new Uint8ClampedArray(320*240*4);
for(let y=90;y<150;y++)for(let x=129;x<191;x++){
 if(x%4<2)pixels.fill(255,4*(320*y+x),4*(320*y+x+1));
}
function node(id){
 if(!nodes.has(id))nodes.set(id,{
  classList:{add(){},remove(){},toggle(){},contains(){return false}},
  dataset:{},setAttribute(){},querySelector(){},insertAdjacentHTML(){},
  requestVideoFrameCallback(fn){nextFrame=fn},
  videoWidth:640,videoHeight:480,readyState:4,async play(){},
  getContext(){return this},drawImage(){},clearRect(){},putImageData(){},
  createImageData(){return {data:pixels.slice()}},getImageData(){return {data:pixels}}
 });
 return nodes.get(id);
}
const context=vm.createContext({
 document:{addEventListener(){},documentElement:{},body:node('body'),querySelectorAll:()=>[],
  getElementById:node,createElement:node,querySelector:node},
 window:{addEventListener(){}},location:{search:''},URLSearchParams,localStorage:{},
 navigator:{language:'en',mediaDevices:{async getUserMedia(){
  return {getVideoTracks:()=>[track],getTracks:()=>[track]};
 }}},
 performance:{now:()=>clock},setInterval(fn){watchdog=fn},setTimeout(){},
 fetch:async name=>({arrayBuffer:()=>read(name)}),
 WebAssembly:{instantiate:async bytes=>({instance:new WebAssembly.Instance(new WebAssembly.Module(bytes))})}
});
const run=code=>vm.runInContext(code,context);
for(const script of ['panel.js','resonance.js','game.js'])run(read(script).toString());
setImmediate(async()=>{
 assert.equal(node('torch').hidden,false);
 await node('torch').onclick();
 assert.equal(light,true);
 function expose(){
  for(let i=0;i<35;i++){
   clock+=34;
   nextFrame(clock,{mediaTime:clock/1000});
  }
  assert.equal(run('canCapture()'),true);
 }
 expose();
 const last=run('detector.last');
 clock+=500;
 nextFrame(clock,{mediaTime:last/1000});
 assert.equal(run('detector.last'),last);
 watchdog();
 assert.equal(run('canCapture()'),false);
 assert.equal(node('action').disabled,true);
 expose();
 node('action').onclick();
 await new Promise(resolve=>setImmediate(resolve));
 assert.equal(light,false);
 assert.equal(run('review.dots'),1);
 console.log('Decoder pacing, stale frames and torch release passed.');
});

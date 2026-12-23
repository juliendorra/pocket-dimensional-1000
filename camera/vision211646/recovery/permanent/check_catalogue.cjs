// Run the self-contained page with a simulated vendor interface, including real framing.
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
class Element {
 children=[];files=[];dataset={};selectedIndex=-1;
 replaceChildren(...v){this.children=v}
 append(...v){this.children.push(...v)}
 setAttribute(k,v){this[k]=v}
 getContext(){return new Proxy({},{get:()=>()=>{}})}
}
const fields={};
const ctx=vm.createContext({document:{documentElement:{},getElementById(id){return fields[id]??=new Element()},createElement(){return new Element()}},Option:Element,navigator:{language:'fr',usb:{}},crypto:require('node:crypto').webcrypto,atob,TextDecoder,TextEncoder,isSecureContext:true,setTimeout,clearTimeout,assert});
const run=s=>vm.runInContext(s,ctx);
run(html.split('<script>')[1].split('</script>')[0]);
run(`
let capable=false,badToken=false;
let active='a2f47d238f4efdaa', product='JT5295 SDK Debug',chunks=[],calls=[],corrupt=false;
navigator.usb.requestDevice=async()=>({
 vendorId:0x1908,productId:0x3319,productName:product,open(){this.opened=true},close(){},claimInterface(){},
 configuration:{interfaces:[{interfaceNumber:0,alternate:{interfaceClass:255,endpoints:['in','out'].map(direction=>({direction,type:'bulk',endpointNumber:1}))}}]},
 transferOut(ep,packet){this.packet=packet;calls.push(packet[5]);return {status:'ok',bytesWritten:packet.length}},
 transferIn(){
 const p=this.packet, data=p.slice(24),cmd=word(p,12);
 let out;
 if(p[5]===0)out=new TextEncoder().encode(JSON.stringify({protocol:1,max_payload:4096,board:'vision-211646-jt5295',build_id:active,return_to_updater:capable?catalog.updater:undefined}));
 else if(cmd===5){
 assert.equal(data.length,20);assert.equal(str(data.slice(4)),active);
 out=join(new TextEncoder().encode('PD1000-USB-RAM1\\0'),words(211646,1,word(data,0)^(badToken?1:0),0,0xffffffff,5));
 } else {
 if(cmd===1)chunks=[];
 if(cmd===3){assert.equal(word(data,4),chunks.length);chunks.push(...data.slice(8))}
 out=join(new TextEncoder().encode('PD1000-USB-NOR2\\0'),words(211646,2,word(data,0),chunks.length,cmd===4?(crc(chunks)^(corrupt?1:0)):0,cmd));
 }
 return {status:'ok',data:new DataView(join(join(p.slice(0,16),words(out.length,0)),out).buffer)};
 }
});
`);
(async()=>{
 await run('choose()');
 assert.equal(fields.games.children.length,2);
 await run('probe()');assert.equal(run('lastProbe.kind'),'game');assert(fields.send.disabled);
 assert.match(fields.probeStatus.textContent,/A2F47D238F4EFDAA/);
 assert.match(fields.off.textContent,/Débranchez/);assert(fields.picker.hidden);
 run("$('lang').onclick()");assert.match(fields.off.textContent,/Unplug USB/);
 run("$('browse').onclick()");assert(fields.send.hidden);assert(!fields.picker.hidden);run("$('connectInstead').onclick()");
 await run("product=catalog.products[1];active=catalog.apps[1].id;probe()");
 assert.equal(run('lastProbe.kind'),'game');assert.equal(run('calls.join()'),'0,0');
 await run("product='JT5295 SDK Debug';active='unknown';probe()");assert(fields.send.disabled);
 await run('active=catalog.updater;probe()');assert.equal(run('lastProbe.kind'),'ready');
 assert(!fields.send.disabled);
 await run("active='6426507d7f1e20f1';$('send').onclick()");
 assert.equal(run('phase'),'running');assert(!run('calls.includes(16)'));
 assert(fields.change.hidden);
 await run("calls=[];capable=true;active=catalog.apps[0].id;probe()");
 assert(!fields.change.hidden);assert(fields.send.disabled);assert.equal(run('calls.join()'),'0');
 assert.match(fields.change.textContent,/Change game/);
 await run("active=catalog.apps[1].id;changeGame()");
 assert.equal(run('lastProbe.kind'),'retry');assert.equal(run('calls.join()'),'0,0');
 await run("probe()");await run("badToken=true;changeGame()");
 assert.equal(run('lastProbe.kind'),'retry');assert(fields.send.disabled);
 await run("badToken=false;probe()");await run("capable=false;calls=[];changeGame()");
 assert.equal(run('lastProbe.kind'),'retry');assert.equal(run('calls.join()'),'0');
 await run("capable=true;calls=[];probe()");await run("$('change').onclick()");
 assert.equal(run('lastProbe.kind'),'handoff');assert.equal(run('calls.join()'),'0,0,16');
 assert(fields.change.hidden);assert(fields.send.disabled);assert.match(fields.probe.textContent,/Reconnect/);
 run("$('lang').onclick()");assert.match(fields.probe.textContent,/Reconnecter/);
 run("$('lang').onclick();capable=false");await run("changeGame()");
 assert.equal(run('calls.join()'),'0,0,16');assert.equal(run('chunks.length'),0);
 for(let i=0;i<3;i++){
   await run("active=catalog.updater;probe()");
   fields.app.selectedIndex=i;await run('choose()');
   assert(!fields.send.disabled);await run("$('send').onclick()");
   assert.equal(run('phase'),'sent');assert(run('chunks.length===item.data.length&&item.data.every((x,j)=>x===chunks[j])'));
   assert.equal(fields.progress.value,100);assert(!fields.confirm.hidden);assert(fields.games.hidden);
   for(const [off,play,again] of [[/3 seconds/,/starts automatically/,/Install another game/],
                                 [/3 secondes/,/démarre automatiquement/,/Installer un autre jeu/]]){
     assert.match(fields.start.textContent,/VERIFIED RESTART/);
     assert.match(fields.tip.textContent,/VERIFIED RESTART/);
     assert.match(fields.unplug.textContent,/USB/);
     assert.match(fields.powerOff.textContent,off);
     assert.match(fields.play.textContent,play);
     assert.match(fields.restartFlow.textContent,again);
     run("$('lang').onclick()");
     assert.equal(run('phase'),'sent');assert(fields.send.disabled);
   }
   run("$('restartFlow').onclick()");assert(fields.picker.hidden);
 }
 await run("probe()");fields.app.selectedIndex=0;await run("choose()");await run("corrupt=true;$('send').onclick()");
 assert.equal(run('phase'),'error');assert(fields.progress.value<100);
 fields.app.selectedIndex=3;fields.extra.files=[{size:70,arrayBuffer:()=>new ArrayBuffer(70)}];
 await run('choose()');assert.equal(run('phase'),'rejected');assert(fields.send.disabled);
 console.log('PASS direct handoff, stale device, missing capability, stale token, legacy game, named game, mismatch, re-check, FR/EN, three exact transfers, bad ACK, invalid local file');
})().catch(e=>{console.error(e);process.exitCode=1});

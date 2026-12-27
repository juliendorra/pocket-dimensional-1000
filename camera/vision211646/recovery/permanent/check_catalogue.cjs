// Run the self-contained page with a simulated vendor interface, including real framing.
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
assert.equal((html.match(/<a [^>]*download=/g)||[]).length,1);
assert(html.includes('href="https://pd1000-update.juliendorra.chatgpt.site/PD1000-First-Install-Mac.zip?v=2.0" download="PD1000-First-Install-Mac.zip"'));
assert(html.indexOf('id="macDownload"')<html.indexOf('<details id="first"'));
assert.doesNotMatch(html,/First-Install\.command|Check-USB\.command/);
class Element {
 children=[];files=[];dataset={};selectedIndex=-1;
 replaceChildren(...v){this.children=v}
 append(...v){this.children.push(...v)}
 setAttribute(k,v){this[k]=v}
 getContext(){return new Proxy({},{get:()=>()=>{}})}
}
const fields={},listeners={};
const ctx=vm.createContext({document:{documentElement:{},getElementById(id){return fields[id]??=new Element()},createElement(){return new Element()}},Option:Element,listeners,navigator:{language:'fr',usb:{addEventListener:(k,f)=>listeners[k]=f}},crypto:require('node:crypto').webcrypto,atob,TextDecoder,TextEncoder,isSecureContext:true,setTimeout,clearTimeout,assert});
const run=s=>vm.runInContext(s,ctx);
run(html.split('<script>')[1].split('</script>')[0]);
run(`
let capable=false,badToken=false,panoramaExit=false;
let active='a2f47d238f4efdaa', product='JT5295 SDK Debug',chunks=[],calls=[],corrupt=false;
navigator.usb.requestDevice=async()=>({
 vendorId:0x1908,productId:0x3319,productName:product,open(){this.opened=true},close(){},claimInterface(){},
 configuration:{interfaces:[{interfaceNumber:0,alternate:{interfaceClass:255,endpoints:['in','out'].map(direction=>({direction,type:'bulk',endpointNumber:1}))}}]},
 transferOut(ep,packet){this.packet=packet;calls.push(packet[5]);return {status:'ok',bytesWritten:packet.length}},
 transferIn(){
 const p=this.packet, data=p.slice(24),cmd=word(p,12);
 let out;
 if(p[5]===0)out=new TextEncoder().encode(JSON.stringify({protocol:1,max_payload:4096,board:'vision-211646-jt5295',build_id:active,panorama_exit:panoramaExit||undefined,return_to_updater:capable?catalog.updater:undefined}));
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
 assert.match(fields.macDownload.textContent,/Télécharger pour Mac/);
 assert.match(fields.step2.textContent,/Install\.command.*uniquement le disque de la caméra.*RAM/);
 run("$('lang').onclick()");
 assert.match(fields.macDownload.textContent,/Download for Mac/);
 assert.match(fields.step2.textContent,/Install\.command.*unmounts only the camera disk.*RAM/);
 assert.match(fields.macRequirements.textContent,/Python and libusb are included/);
 assert.match(fields.stockFor.textContent,/211646.*856015/);
 run("$('lang').onclick()");
 await run('choose()');
 assert.equal(fields.games.children.length,run("catalog.apps.filter(app=>app.en).length"));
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
 // The old release must be able to install the new one. The warning
 // is based on the running game, independent of the selected package.
 await run("calls=[];capable=true;active='817b4d539102adcd';probe()");
 assert.match(fields.probeStatus.textContent,/0\/20/);
 await run("panoramaExit=true;active=catalog.apps.find(g=>g.slug==='panorama').id;probe()");
 assert.equal(fields.change.textContent,'Update or change game');
 assert.match(fields.probeStatus.textContent,/discard the current panorama/);
 assert.doesNotMatch(fields.probeStatus.textContent,/0\/20/);
 assert.equal(fields.probeStatus.dataset.kind,'warning');
 run("$('lang').onclick()");
 assert.equal(fields.change.textContent,'Mettre à jour ou changer de jeu');
 assert.match(fields.probeStatus.textContent,/effacera le panorama en cours/);
 assert.equal(run('calls.join()'),'0,0');
 run("$('lang').onclick();panoramaExit=false");
 await run("changeGame()");
 assert.equal(run('lastProbe.kind'),'handoff');
 assert.equal(run('calls.join()'),'0,0,0,16');
 await run("calls=[];capable=true;active=catalog.apps[0].id;probe()");
 assert(!fields.change.hidden);assert(fields.send.disabled);assert.equal(run('calls.join()'),'0');
 assert.equal(fields.change.textContent,'Update or change game');
 assert.doesNotMatch(fields.probeStatus.textContent,/panorama/i);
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
 // Exercise an authorized re-enumeration without a second chooser. The
 // simulated device object changes across USB detach, as on a real handoff.
 run(`
 const makeDevice=navigator.usb.requestDevice;
 let visible=[],prompts=0;
 navigator.usb.requestDevice=async()=>{prompts++;return visible[0]};
 navigator.usb.getDevices=async()=>visible;
 async function beginWatch(multiple=false){
   calls=[];prompts=0;capable=true;active=catalog.apps[0].id;
   product=catalog.products[0];visible=[await makeDevice()];
   if(multiple)visible.push(await makeDevice());
   await probe();await changeGame();
   assert.equal(prompts,1);assert.equal(calls.join(),'0,0,16');
   product='JT5295 SDK Debug';active=catalog.updater;capable=false;
 }
 `);
 const settle=()=>new Promise(resolve=>setImmediate(resolve));
 await run('beginWatch()');await settle();
 assert.equal(run('lastProbe.kind'),'watching');assert(!fields.probe.hidden);
 await run('makeDevice().then(d=>{visible=[d];listeners.connect({device:d})})');await settle();
 assert.equal(run('lastProbe.kind'),'ready');assert(!fields.send.disabled);
 assert.equal(run('prompts'),1);assert.equal(run('calls.join()'),'0,0,16,0');
 assert.equal(run('chunks.length'),0);
 await run("beginWatch()");await settle();
 await run("makeDevice().then(d=>{visible=[d];active='other';return checkReturn(watch)})");
 assert.equal(run('lastProbe.kind'),'handoff');assert(fields.send.disabled);
 await run('beginWatch(true)');assert.equal(run('watch'),null);assert(fields.send.disabled);
 await run('beginWatch()');await settle();
 await run('makeDevice().then(d=>{visible=[d,d];return checkReturn(watch)})');
 assert.equal(run('lastProbe.kind'),'handoff');assert.equal(run('calls.join()'),'0,0,16');
 await run('beginWatch()');await settle();
 await run('visible=[];watch.until=0;checkReturn(watch)');
 assert.equal(run('lastProbe.kind'),'handoff');assert(fields.send.disabled);
 assert.equal(run('prompts'),1);assert.match(fields.probe.textContent,/Reconnect/);
 await run('makeDevice().then(d=>{visible=[d];return probe()})');
 assert.equal(run('prompts'),2);assert.equal(run('lastProbe.kind'),'ready');
 await run('beginWatch()');await settle();
 await run(`makeDevice().then(d=>{visible=[d];checkReturn(watch);return probe()})`);await settle();
 assert.equal(run('watch'),null);assert.equal(run('calls.join()'),'0,0,16,0');
 assert.equal(run('lastProbe.kind'),'ready');
 await run('beginWatch()');await settle();
 await run("makeDevice().then(d=>{visible=[d];checkReturn(watch);$('browse').onclick()})");await settle();
 assert.equal(run('watch'),null);assert(fields.send.disabled);assert.equal(run('calls.join()'),'0,0,16');
 run("resetConnection();delete navigator.usb.getDevices;navigator.usb.requestDevice=makeDevice");
 const appCount=run('catalog.apps.length');
 for(let i=0;i<appCount;i++){
   await run("active=catalog.updater;probe()");
   fields.app.selectedIndex=i;await run('choose()');
   assert(!fields.send.disabled);await run("$('send').onclick()");
   assert.equal(run('phase'),'sent');assert(run('chunks.length===item.data.length&&item.data.every((x,j)=>x===chunks[j])'));
   assert.equal(fields.progress.value,100);assert(!fields.confirm.hidden);assert(fields.games.hidden);
   for(const [off,play,again] of [[/3 seconds.*1[.]5 seconds/,/starts automatically/,/Install another game/],
                                 [/3 secondes.*1,5 seconde/,/démarre automatiquement/,/Installer un autre jeu/]]){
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
 fields.app.selectedIndex=appCount;fields.extra.files=[{size:70,arrayBuffer:()=>new ArrayBuffer(70)}];
 await run('choose()');assert.equal(run('phase'),'rejected');assert(fields.send.disabled);
 console.log('PASS auto-reconnect, manual fallback, multiple devices, cancellation, direct handoff, stale device, missing capability, stale token, legacy game, named game, mismatch, re-check, FR/EN, all exact transfers, bad ACK, invalid local file');
})().catch(e=>{console.error(e);process.exitCode=1});

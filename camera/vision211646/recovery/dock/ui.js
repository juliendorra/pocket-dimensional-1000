'use strict';
const $=id=>document.getElementById(id);
let fr=navigator.language.startsWith('fr'),busy=false,pick=0;
const t=(f,e)=>fr?f:e;
const names=['Pocket Dimensional 1000','Audio V2'];
const usb=!!navigator.usb && window.isSecureContext && (document.permissionsPolicy||document.featurePolicy)?.allowsFeature?.('usb')!==false;
const buttons=games.map((g,i)=>{
 const b=document.createElement('button');b.className='pick';
 const canvas=document.createElement('canvas');canvas.width=192;canvas.height=80;
 const c=canvas.getContext('2d');c.fillStyle='#0a1119';c.fillRect(0,0,192,80);
 // Miniature illustrations of the viewfinder and tone pairs.
 if(!i){
  for(let x=0;x<192;x++)for(let y=0;y<80;y++){
   const h=Math.sin(x/22)+Math.sin(y/20+x/27)+Math.cos(Math.hypot(x-104,y-46)/9);
   c.fillStyle=['#0a1a4c','#0a31a3','#084ce1','#0578ef','#00abef','#26defe','#dbfd94'][Math.min(6,Math.floor(Math.abs(h)*2.5))];
   c.fillRect(x,y,1,1);
  }
  c.strokeStyle='white';c.strokeRect(70,17,52,46);c.fillStyle='white';c.fillRect(90,40,13,1);c.fillRect(96,34,1,13);
 }else{
  for(let x=4;x<192;x+=4){
   let d=(x-4)%64;let h=Math.abs(Math.sin(d*.05)*Math.cos(d*(.15+.05*Math.floor(x/64))))*33+1;
   c.fillStyle=['#ffbb6d','#cbfb71','#7eddfc'][Math.floor(x/64)];c.fillRect(x,40-h,2,h*2);
  }
 }
 b.append(canvas,document.createElement('strong'),document.createElement('small'));
 b.children[1].textContent=names[i];b.onclick=()=>{pick=i;render()};$('list').append(b);return b;
});
function lock(v){
 busy=v;
 for(const b of [...buttons,$('lang'),$('test')])b.disabled=v;
 $('send').disabled=$('check').disabled=v||!usb;
}
function render(){
 document.documentElement.lang=fr?'fr':'en';
 const g=games[pick];
 const a={lang:fr?'EN':'FR',title:t('Choisir une application','Choose an app'),tag:t('211646 · RAM UNIQUEMENT · EXPÉRIMENTAL','211646 · RAM ONLY · EXPERIMENTAL'),
 intro:t('Lancez WebUSB RAM sur le Mac. Quand READY apparaît sur la caméra, choisissez une application. Éteindre la caméra rétablit le système d’origine.','Start WebUSB RAM on the Mac. When the camera shows READY, choose an app. Powering off restores the original startup.'),
 chosen:names[pick],build:g.build,sha:g.sha,
 info:[t('Chassez 237 espèces et imprimez leurs portraits. Vérifiez le papier avant d’imprimer.','Hunt 237 species and print their portraits. Check the paper before printing.'),t('Test du micro et du haut-parleur. Volume faible, sans casque, loin des oreilles et des animaux.','Test the microphone and speaker. Use low volume, no headphones, away from ears and pets.')][pick],
 send:t('Transférer en RAM','Upload to RAM'),test:t('Simuler','Simulate'),check:t('Vérifier après démarrage','Verify after launch'),
 result:t('En attente · aucune connexion','Idle · disconnected'),
 compat:usb?'':t('Pour le transfert, ouvrez cette page dans un onglet Chrome ou Edge sur Mac. La simulation reste disponible.','For USB, open this page in a separate Chrome or Edge tab on Mac. Simulation is available here.'),
 setup:t('Mode d’emploi sur Mac','Mac instructions'),identity:t('Vérifier le paquet','Package details'),play:t('Simulateur','Simulator'),
 privacy:t('Seuls ces paquets sont acceptés par le lanceur. La liaison USB reste locale. Aucun effacement ni écriture de la mémoire flash.','The launcher accepts only these packages. USB traffic stays local. No flash erase or programming.')};
 for(const [id,value] of Object.entries(a))$(id).textContent=value;
 $('steps').replaceChildren();
 for(const line of [
 t('Avec le kit PD1000-WebUSB-RAM-Mac, suivez le README. Utilisez une carte FAT32 sauvegardée. Démontez ses volumes puis ouvrez Launch.command.','Follow the README in the PD1000-WebUSB-RAM-Mac kit. Use a backed-up FAT32 card. Unmount its volumes and open Launch.command.'),
 t('Vérifiez READY et le code du lanceur ','Check for READY and launcher ID ')+dock+'. '+t('Gardez la carte et le câble en place.','Keep the card and cable connected.'),
 t('Transférez via JT5295 SDK Debug. À HASH OK, vérifiez le nom sur la caméra puis appuyez et relâchez le déclencheur.','Upload via JT5295 SDK Debug. At HASH OK, check the title on the camera and press and release SHUTTER.'),
 t('Une fois l’application ouverte, vérifiez son identifiant via USB. Pour changer, éteignez au repos puis relancez le kit.','Once the app opens, verify its ID over USB. To switch apps, power down when idle and repeat the kit launch.')
 ]){const li=document.createElement('li');li.textContent=line;$('steps').append(li)}
 $('progress').value=0;
 buttons.forEach((b,i)=>{b.setAttribute('aria-pressed',String(i===pick));b.children[2].textContent=(i===pick?'● ':'○ ')+(games[i].id==='audio'?t('TEST','TEST'):t('JEU','GAME'))+' · '+Math.ceil(games[i].size/1024)+' KiB'});
 lock(false);
}
async function run(mode){
 if(busy)return;
 const g=games[pick];let dev;
 lock(true);$('progress').value=0;
 const say=s=>$('result').textContent=s;
 try{
  if(mode!=='test'){
   say(t('Choisissez JT5295 SDK Debug','Choose JT5295 SDK Debug'));
   dev=await navigator.usb.requestDevice({filters:[{vendorId:0x1908,productId:0x3319,classCode:255}]});
  }
  if(mode==='check'){
   await connectDevice(dev,g);
   say(t('Application vérifiée · ','Running build verified · ')+g.build);return;
  }
  async function get(name){
   const r=await fetch(name,{cache:'no-store'});check(r.ok,'Download');return new Uint8Array(await r.arrayBuffer());
  }
  say(t('Vérification du paquet…','Checking package…'));
  const data=await get(g.id+'.pd1');await inspect(data,g);
  const exchange=dev?await connectDevice(dev,{build:dock}):simulator(await get('receiver.wasm'));
  await rehearse(data,g,exchange,(n,size)=>{$('progress').value=Math.floor(n*99/size);say((dev?'USB':'SIM')+' · '+$('progress').value+'%')});
  $('progress').value=100;
  say(dev?t('Transfert vérifié. Sur la caméra, vérifiez HASH OK et le nom puis appuyez et relâchez le déclencheur.','Upload verified. Check HASH OK and the app name on the camera, then press and release SHUTTER.'):t('Simulation réussie. Aucune caméra connectée.','Simulation passed. No camera used.'));
 }catch(e){
  say(e.name==='NotFoundError'?t('Sélection annulée.','Selection cancelled.'):t('Arrêt. Vérifiez le mode et le code affiché. ','Stopped. Check camera mode and displayed build. ')+e.message);
 }finally{
  if(dev?.opened)try{await dev.close()}catch{}
  lock(false);
 }
}
for(const mode of ['test','send','check'])$(mode).onclick=()=>run(mode);
$('lang').onclick=()=>{fr=!fr;render()};
render();

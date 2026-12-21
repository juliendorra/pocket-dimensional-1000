// Label only after rendering. GPS never enters either generator.
function comparePlaces(a,b){
 if(!a)return {suggestion:'reference',visit:'first',seconds:null,metres:null};
 const seconds=Math.round(Math.abs(b.time-a.time)/1000);
 const info={suggestion:'unsure',visit:'unknown',seconds,metres:null};
 const p=a.gps,q=b.gps;
 if(!p||!q)return info;
 const rad=Math.PI/180;
 const h=Math.sin((p.lat-q.lat)*rad/2)**2+
  Math.cos(p.lat*rad)*Math.cos(q.lat*rad)*Math.sin((p.lon-q.lon)*rad/2)**2;
 const d=12742000*Math.asin(Math.sqrt(Math.min(1,h)));
 info.metres=Math.round(d);
 const error=p.accuracy+q.accuracy;
 if(d-error>=75)return {...info,suggestion:'different',visit:'other'};
 if(error>40||d+error>50)return info;
 return {...info,suggestion:'same',visit:seconds<=600?'continuous':'return'};
}
function runPair(engines,source,x,y,band){
 const results={},images=[];
 for(const key of ['zone','landmarks']){
  const e=engines[key],ptr=e.buffer();
  const pixels=new Uint8Array(e.memory.buffer,ptr,640*480);
  pixels.set(source);
  const links=e.encounter(ptr,2,x,y,band);
  results[key]={family:e.morphology(),links,matched:!!e.matched()};
  images.push(pixels.slice());
  pixels.fill(0);
 }
 return {results,images};
}

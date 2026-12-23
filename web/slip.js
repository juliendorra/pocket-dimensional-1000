// The same C rasterizer runs in the game and the editor. Geometry is in dots.
const Slip=(()=>{
 function statusCovered(plan){
 const a=plan.fields.find(f=>f.id==='status'),b=plan.fields.find(f=>f.id==='ubiquityValue');
 return a.show&&b.show&&a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
}
 const initial={"format":"PD1000-receipt-v2","width":736,"height":384,"photo":{"x":56,"y":0,"w":560,"h":384,"fit":false,"pan":50},"fields":[{"id":"brand","x":0,"y":0,"w":22,"h":384,"turn":3,"scale":2,"align":1,"show":true,"fr":"POCKET DIMENSIONAL 1000","en":"POCKET DIMENSIONAL 1000"},{"id":"title","x":31,"y":0,"w":23,"h":384,"turn":3,"scale":2,"align":1,"show":true,"fr":"REÇU DIMENSIONNEL","en":"DIMENSIONAL RECEIPT"},{"id":"species","x":643,"y":23,"w":93,"h":46,"turn":0,"scale":2,"align":1,"show":true},{"id":"rule","x":647,"y":98,"w":87,"h":3,"turn":0,"scale":1,"align":1,"show":true},{"id":"tether","x":647,"y":108,"w":89,"h":24,"turn":0,"scale":2,"align":0,"show":true,"fr":"ANCRAGE","en":"TETHER"},{"id":"tetherValue","x":643,"y":134,"w":93,"h":24,"turn":0,"scale":2,"align":1,"show":true},{"id":"drift","x":647,"y":182,"w":89,"h":24,"turn":0,"scale":2,"align":0,"show":true,"fr":"DÉRIVE","en":"DRIFT"},{"id":"driftValue","x":643,"y":208,"w":93,"h":24,"turn":0,"scale":2,"align":1,"show":true},{"id":"pulse","x":647,"y":256,"w":89,"h":24,"turn":0,"scale":2,"align":0,"show":true,"fr":"POULS","en":"PULSE"},{"id":"pulseValue","x":643,"y":282,"w":93,"h":24,"turn":0,"scale":2,"align":1,"show":true},{"id":"ubiquity","x":647,"y":330,"w":89,"h":24,"turn":0,"scale":2,"align":0,"show":true,"fr":"UBIQUITÉ","en":"UBIQUITY"},{"id":"ubiquityValue","x":643,"y":356,"w":93,"h":24,"turn":0,"scale":2,"align":1,"show":true},{"id":"status","x":643,"y":70,"w":93,"h":24,"turn":0,"scale":2,"align":1,"show":true},{"id":"speciesId","x":643,"y":0,"w":93,"h":22,"turn":0,"scale":2,"align":1,"show":true},{"id":"frequencies","x":619,"y":0,"w":21,"h":384,"turn":0,"scale":1,"align":1,"show":true}]};
 const bytes=Uint8Array.from(atob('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'),c=>c.charCodeAt(0));
 const api=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
 const mem=new Uint8Array(api.memory.buffer,api.memory_base(),1024*384+640*480+64);
 const start=1024*384,txt=start+640*480;
 function render(plan,source,lang,values){
  const {width,photo:p}=plan;
  mem.fill(255,0,width*384);mem.set(source,start);
  api.draw(width,0,p.x,p.y,p.w,p.h,0,+p.fit,p.pan);
  const words=[];
  const bins=new Uint32Array(api.memory.buffer,api.profile_base(),152);
  const profiles=values.profiles;
  if(profiles){
   if(profiles[0]?.length!==100||profiles[1]?.length!==52)throw Error('Profile size');
   bins.set(profiles[0]);bins.set(profiles[1],100);
  }
  for(const f of plan.fields){
   if(!f.show||(f.id==='status'&&statusCovered(plan)))continue;
   if(f.id==='frequencies'){
    if(profiles)api.draw(width,4,f.x,f.y,f.w,f.h,f.turn,1,1);
    continue;
   }
   const line=String(f[lang]??values[f.id]??'');
   if(line)words.push(line);
   const name=line.toUpperCase().replaceAll('É','@').replaceAll('Ç','[').replace(/[^A-Z0-9 .,+%@\[\-]/g,' ').slice(0,48);
   for(let i=0;i<name.length;i++)mem[txt+i]=name.charCodeAt(i);
   mem[txt+name.length]=0;
   api.draw(width,f.id==='rule'?1:f.id==='species'?2:f.id==='status'&&values.fresh?5:3,f.x,f.y,f.w,f.h,f.turn,f.scale,f.align);
  }
  return {dots:mem.slice(0,width*384),words};
 }
 function paint(canvas,plan,source,lang,values){
  const {dots,words}=render(plan,source,lang,values);
  canvas.width=plan.width;canvas.height=384;
  const ctx=canvas.getContext('2d'),im=ctx.createImageData(plan.width,384);
  // 32 passes at thresholds 0, 8, …, 248. Approximate ink on warm paper.
  for(let i=0;i<dots.length;i++){
   const heat=32-Math.ceil(dots[i]/8);
   const v=heat?249-Math.round(227*Math.min(1,heat/30)):249;
   im.data.set([v+2,v+1,v,255],i*4);
  }
  ctx.putImageData(im,0,0);
  canvas.setAttribute('aria-label',words.join(' · '));
  return dots;
 }
 return {initial,paint,render};
})();

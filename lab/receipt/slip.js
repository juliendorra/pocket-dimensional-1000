// The same C rasterizer runs in the game and the editor. Geometry is in dots.
const Slip=(()=>{
 STATUS_POLICY
 const initial=DEFAULT_LAYOUT;
 const bytes=Uint8Array.from(atob('RENDER_BINARY'),c=>c.charCodeAt(0));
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

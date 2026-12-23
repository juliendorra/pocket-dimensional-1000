// Preserve earlier custom layouts exactly. The new fields can be enabled
// and positioned in the studio or Reset restores the full 736-dot preset.
function upgrade(plan,base){
 if(plan?.format!=='PD1000-receipt-v1')return;
 if(plan.fields.length!==base.fields.length-2)throw Error('Fields');
 plan.format=base.format;
 for(const f of base.fields.slice(-2))
  plan.fields.push({...f,x:plan.width-(base.width-f.x),show:false});
}
function validate(plan,base){
 const check=(v,msg)=>{if(!v)throw Error(msg)};
 const num=(v,a,b)=>Number.isInteger(v)&&v>=a&&v<=b;
 const keys=(v,b)=>Object.keys(v).sort().join('|')===Object.keys(b).sort().join('|');
 check(keys(plan,base)&&plan.format===base.format&&plan.height===384&&num(plan.width,512,1024),'Format');
 const photo=plan.photo;
 function box(f,min){
  check(num(f.w,min,plan.width)&&num(f.h,min,384)&&num(f.x,0,plan.width-f.w)&&num(f.y,0,384-f.h),'Bounds');
 }
 box(photo,64);
 check(keys(photo,base.photo)&&typeof photo.fit==='boolean'&&num(photo.pan,0,100),'Photo');
 check(Array.isArray(plan.fields)&&plan.fields.length===base.fields.length,'Fields');
 plan.fields.forEach((f,i)=>{
  const model=base.fields[i];
  check(keys(f,model)&&f.id===model.id&&typeof f.show==='boolean','Field');
  box(f,1);
  check(num(f.scale,1,4)&&num(f.turn,0,3)&&num(f.align,0,2),'Style');
  if(model.fr)for(const l of ['fr','en'])check(typeof f[l]==='string'&&/^[A-ZÉÇ0-9 .,%+\-]{1,48}$/.test(f[l])&&f[l].trim(),'Text');
 });
}
// A discovery label is optional. Give the ubiquity value priority if
// both were placed in the same box. Retain both in the exported layout.
function statusCovered(plan){
 const a=plan.fields.find(f=>f.id==='status'),b=plan.fields.find(f=>f.id==='ubiquityValue');
 return a.show&&b.show&&a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
}
function issues(plan){
 const active=plan.fields.filter(f=>f.show&&!(f.id==='status'&&statusCovered(plan))),bad=[];
 for(let i=0;i<active.length;i++){
  const a=active[i];
  for(const b of active.slice(0,i)){
   if(a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y)bad.push([a.id,b.id]);
  }
  if(a.id==='rule')continue;
  const w=a.turn%2?a.h:a.w,h=a.turn%2?a.w:a.h;
  if(a.id==='frequencies'){if(w<5||h<180)bad.push([a.id]);continue}
  const len=a.fr?Math.max(a.fr.length,a.en.length):a.id==='species'?(h>=22*a.scale?14:16):a.id==='status'?10:a.id==='speciesId'?7:8;
  if(w<6*len||h<11)bad.push([a.id]);
 }
 return bad;
}
if(typeof module!=='undefined')module.exports={upgrade,validate,issues,statusCovered};

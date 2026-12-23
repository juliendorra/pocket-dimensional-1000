'use strict';
// Web viewfinder, based on Jonathan Perret's 9dde170. The two generators
// keep their original scan and exposure APIs. Coordinates are LCD pixels.
const STANDOUT_PERCENT=180, LOCK_MS=1000;
class DetailAxis {
 constructor(vertical){
  this.vertical=vertical;
  this.center=vertical?120:160;
  this.bins=new Uint16Array(vertical?52:100);
 }
 position(i){return this.vertical?31+3*i:2+Math.floor(i*316/100)}
 inside(p){return p>=this.center-32&&p<this.center+32}
 measure(luma){
  // Sample a 3 x 64 strip, transposed on the right. Give the middle
  // eight pixels eight extra votes each. The largest possible sum is 384.
  const along=this.vertical?1:320,across=this.vertical?320:1;
  const start=this.vertical?128:88;
  let inner=0,outer=0,count=0;
  this.top=96;
  for(let i=0;i<this.bins.length;i++){
   const p=this.position(i);
   let v=0,q=p*across+start*along;
   for(let j=0;j<64;j++,q+=along){
    for(let k=q;k<q+3*across;k+=across){
     const g=Math.abs(luma[k+1]-luma[k-1])+Math.abs(luma[k+320]-luma[k-320]);
     if(g>=38)v+=j>=28&&j<36?9:1;
    }
   }
   this.bins[i]=v;
   this.top=Math.max(this.top,v);
   if(this.inside(p)){inner+=v;count++}else outer+=v;
  }
  // Match the camera's integer rounding and background floor. Display
  // auto-scaling never feeds back into the detector.
  return Math.floor(inner*100/count/Math.max(8,Math.floor(outer/(this.bins.length-count))));
 }
 draw(lcd,bright){
  for(let i=0;i<this.bins.length;i++){
   const inside=this.inside(this.position(i)),ink=inside?bright:0x5fff;
   const h=1+Math.floor(10*this.bins[i]/this.top);
   if(this.vertical){
    const y=this.position(i);
    rect(lcd,303-h,y,h*2,2,ink);
    if(inside)rect(lcd,316,y,2,3,bright);
   }else{
    const x=11+3*i;
    rect(lcd,x,201-h,2,h*2,ink);
    if(inside)rect(lcd,x,213,3,2,bright);
   }
  }
 }
}
function rect(lcd,x,y,w,h,ink){
 for(let q=y*320+x;h>0;h--,q+=320)lcd.fill(ink,q,q+w);
}
class Resonance {
 constructor(){
  this.cols=new DetailAxis(false);
  this.rows=new DetailAxis(true);
  this.reset();
 }
 reset(){
  this.last=null;
  this.charge=0;
  this.standing=false;
  this.band=this.strength=0;
 }
 update(luma,scan,now){
  const ratio=Math.min(this.cols.measure(luma),this.rows.measure(luma));
  const factor=Math.max(0,Math.min(100,Math.floor((ratio-100)*100/(STANDOUT_PERCENT-100))));
  this.strength=Math.floor((scan&255)*factor/100);
  // A suspended tab or stalled camera cannot earn a lock. Start timing
  // with the first qualifying sample and drain twice as fast on misses.
  if(this.last===null||now-this.last>350){this.charge=0;this.standing=false}
  const dt=now-(this.last??now);
  this.last=now;
  const previous=this.standing;
  this.standing=(scan>>8)>0&&ratio>=STANDOUT_PERCENT;
  if(!this.standing)this.charge=Math.max(0,this.charge-2*dt);
  else if(previous)this.charge=Math.min(LOCK_MS,this.charge+dt);
  this.band=this.standing&&this.charge>=LOCK_MS?scan>>8:0;
 }
 draw(lcd){
  const bright=this.band?0xbfe9:0xffff;
  // Replace the legacy WASM trace before the display's NV21 conversion.
  // Stop the side strip above the bottom band to preserve all 100 bins.
  rect(lcd,0,188,320,28,0x0044);
  rect(lcd,290,30,30,158,0x0044);
  this.cols.draw(lcd,bright);
  this.rows.draw(lcd,bright);
  rect(lcd,12,26,296,3,0x124b);
  rect(lcd,12,26,Math.round(296*this.charge/LOCK_MS),3,this.band?bright:0x5fff);
 }
}
if(typeof module!=='undefined')module.exports=Resonance;

// Same 5 x 7 alphabet as core/glyphs.h, plus the receipt punctuation.
const glyphs={
 ' ':[0,0,0,0,0],'%':[67,35,16,76,66],'-':[8,8,8,8,8],'+':[8,8,62,8,8],
 '/':[64,48,8,6,1],'.':[0,96,96,0,0],',':[0,64,48,0,0],
};
'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('').forEach((letter,i)=>{
 glyphs[letter]=[
  [62,81,73,69,62],[0,66,127,64,0],[98,81,73,73,70],[34,65,73,73,54],[24,20,18,127,16],
  [39,69,69,69,57],[62,73,73,73,48],[1,97,17,9,7],[54,73,73,73,54],[6,73,73,73,62],
  [126,9,9,9,126],[127,73,73,73,54],[62,65,65,65,34],[127,65,65,34,28],[127,73,73,73,65],
  [127,9,9,9,1],[62,65,73,73,122],[127,8,8,8,127],[0,65,127,65,0],[32,64,65,63,1],
  [127,8,20,34,65],[127,64,64,64,64],[127,2,12,2,127],[127,4,8,16,127],[62,65,65,65,62],
  [127,9,9,9,6],[62,65,81,33,94],[127,9,25,41,70],[38,73,73,73,50],[1,1,127,1,1],
  [63,64,64,64,63],[31,32,64,32,31],[127,32,24,32,127],[99,20,8,20,99],[3,4,120,4,3],[97,81,73,69,67]
 ][i];
});
function lcdText(lcd,x,y,value,ink,step=12){
 for(const letter of value){
  if(letter==='É'){rect(lcd,x+4,y-2,4,1,ink);rect(lcd,x+6,y-3,4,1,ink)}
  const glyph=glyphs[letter==='É'?'E':letter];
  for(let i=0;i<5;i++)for(let j=0;j<7;j++)
   if(glyph[i]&(1<<j))rect(lcd,x+2*i,y+2*j,2,2,ink);
  x+=step;
 }
}
function drawAnalysis(lcd,detector,title,values,echo,id,fresh,action,count){
 const green=0xbfe9,cyan=0x5fff;
 lcd.fill(0x0044);
 if(id)lcdText(lcd,4,8,'DID '+id,cyan,11);
 const pitch=echo.length>14?11:12;
 lcdText(lcd,174-Math.floor(echo.length*pitch/2),8,echo,green,pitch);
 const percent=detector.strength+'%';
 lcdText(lcd,317-12*percent.length,8,percent,green);
 rect(lcd,10,26,300,2,0x126b);
 values.forEach(([label,value,fraction],i)=>{
  const y=35+31*i;
  lcdText(lcd,12,y,label,0xffff);
  lcdText(lcd,310-12*value.length,y,value,cyan);
  const baseline=i===1?22:0,end=Math.floor(44*fraction);
  for(let k=0;k<44;k++){
   const lit=k>=Math.min(baseline,end)&&k<Math.max(baseline,end);
   rect(lcd,8+7*k,y+18,5,4,lit?cyan:0x126b);
  }
  if(i===1)rect(lcd,160,y+16,2,8,0xffff);
 });
 for(const a of [detector.cols,detector.rows]){
  const y=a.vertical?194:167,n=a.bins.length;
  lcdText(lcd,12,y-7,a.vertical?'Y':'X',0xffff);
  a.bins.forEach((v,i)=>{
   const x=Math.floor(i*280/n),w=Math.floor((i+1)*280/n)-x-1,h=1+Math.floor(10*v/a.top);
   rect(lcd,30+x,y-h,w,2*h,a.inside(a.position(i))?green:cyan);
  });
 }
 if(fresh)rect(lcd,8,211,11*title.length+8,24,green);
 lcdText(lcd,12,216,title,fresh?0x44:cyan,11);
 if(count){
  const progress=count+'/237';
  const center=action.length>5?147:160;
  lcdText(lcd,center-Math.floor(progress.length*11/2),216,progress,0xffff,11);
 }
 lcdText(lcd,278-11*action.length,216,action,green,11);
 rect(lcd,284,221,26,5,green);
 for(let i=0;i<10;i++)rect(lcd,299+i,213+i,6,21-2*i,green);
}

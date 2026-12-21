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

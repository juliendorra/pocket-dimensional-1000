'use strict';
// Match the 211646 survey image's NV21 display path and the emulator's
// RGB565 readout. The physical rotation preserves 2x2 block boundaries.
// The HUD moves around the aim point. Its 30 + 52 rows always leave 320x158
// luma samples and 160x79 pairs of chroma samples for the live picture.
function renderPanel(lcd,rgba){
 const offset=[0,1,320,321],luma=new Uint8Array(4);
 for(let y=0;y<240;y+=2)for(let x=0;x<320;x+=2){
  const start=y*320+x;
  let red=0,blue=0,sum=0;
  for(let i=0;i<4;i++){
   const p=lcd[start+offset[i]];
   const r=Math.floor((p>>11)*255/31),g=Math.floor(((p>>5)&63)*255/63),b=Math.floor((p&31)*255/31);
   luma[i]=(77*r+150*g+29*b+128)>>8;
   red+=r;blue+=b;sum+=luma[i];
  }
  const v=Math.trunc((red-sum)*182/1024),u=Math.trunc((blue-sum)*144/1024);
  for(let i=0;i<4;i++){
   const j=4*(start+offset[i]),Y=luma[i];
   const r=Math.min(255,Math.max(0,Y+((359*v)>>8)))>>3;
   const g=Math.min(255,Math.max(0,Y-((88*u+183*v)>>8)))>>2;
   const b=Math.min(255,Math.max(0,Y+((454*u)>>8)))>>3;
   rgba[j]=(r<<3)|(r>>2);rgba[j+1]=(g<<2)|(g>>4);rgba[j+2]=(b<<3)|(b>>2);rgba[j+3]=255;
  }
 }
}
if(typeof module!=='undefined')module.exports=renderPanel;

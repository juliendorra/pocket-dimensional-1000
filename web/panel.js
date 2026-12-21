'use strict';
// Match the 211646 survey image's NV21 display path and the emulator's
// RGB565 readout. The physical rotation preserves 2x2 block boundaries.
// The two horizontal bands leave 158 rows. The game's extra 30-pixel
// side analyser leaves 290 x 158 luma samples and 145 x 79 chroma pairs.
// Same packed 10-bit sums as the camera. Convert RGB565 once per
// possible colour, not once per pixel of each new video frame.
const panelComponents=new Uint32Array(65536);
for(let p=0;p<65536;p++){
 const r=Math.floor((p>>11)*255/31),g=Math.floor(((p>>5)&63)*255/63),b=Math.floor((p&31)*255/31);
 panelComponents[p]=((77*r+150*g+29*b+128)>>8)|(r<<10)|(b<<20);
}
// Saturation plus RGB565 expansion, including headroom for chroma.
const channel5=new Uint8Array(768),channel6=new Uint8Array(768);
for(let i=0;i<768;i++){
 const v=Math.max(0,Math.min(255,i-256));
 channel5[i]=(v&248)|(v>>5);channel6[i]=(v&252)|(v>>6);
}
const panelOffsets=[0,1,320,321];
function renderPanel(lcd,rgba){
 for(let y=0;y<240;y+=2)for(let x=0;x<320;x+=2){
  const start=y*320+x;
  const packed=panelComponents[lcd[start]]+panelComponents[lcd[start+1]]+
               panelComponents[lcd[start+320]]+panelComponents[lcd[start+321]];
  const red=(packed>>>10)&1023,blue=packed>>>20,sum=packed&1023;
  const v=((red-sum)*182/1024)|0,u=((blue-sum)*144/1024)|0;
  const r=256+((359*v)>>8),g=256-((88*u+183*v)>>8),b=256+((454*u)>>8);
  for(let i=0;i<4;i++){
   const pos=start+panelOffsets[i],j=4*pos,Y=panelComponents[lcd[pos]]&255;
   rgba[j]=channel5[Y+r];rgba[j+1]=channel6[Y+g];rgba[j+2]=channel5[Y+b];rgba[j+3]=255;
  }
 }
}
if(typeof module!=='undefined')module.exports=renderPanel;

'use strict';
// Virtual paper path. Input is a 640 × 480 camera frame, after exposure.
// The physical camera already converts to printer dots, so this stays in JS.
const ThermalPaper=(()=>{
 const width=384;
 const clamp=v=>v<0?0:v>255?255:v;
 // Dot mode adapted from the Silvergear reference in appotech-sdk, commit
 // 9d2445c, src/printer_render.c. The target camera's firmware may differ.
/*
MIT License

Copyright (c) 2026 matu6968

Permission is hereby granted, free of charge, to any
person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the
Software without restriction, including without
limitation the rights to use, copy, modify, merge,
publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software
is furnished to do so, subject to the following
conditions:

The above copyright notice and this permission notice
shall be included in all copies or substantial portions
of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF
ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED
TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A
PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT
SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION
OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR
IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
*/
 const thresholdMap=[-8,0,-6,2,4,-4,6,-2,-5,3,-7,1,7,-1,5,-3];
 const tone=Uint8Array.from({length:256},(_,v)=>v-Math.floor((v*(255-v)*3+12750)/25500));
 function raster(src,strip,gray,adaptive){
  // Head across the narrow side. A 16:9 crop occupies rows 60–419
  // of a sideways frame. The camera's full 4:3 view uses all 480 rows.
  const span=strip?360:480,h=strip?683:512,offset=strip?60:0;
  const pitch=width+4,ink=new Uint8Array((h+2)*pitch);
  const errors=new Int32Array(3*pitch),cols=new Uint32Array(width);
  for(let i=0;i<width;i++)cols[i]=(offset+span-1-Math.floor((i+.5)*span/width))*640;
  for(let y=0;y<h;y++){
   const row=Math.min(639,Math.floor((y+.5)*640/h));
   const a=(y%3)*pitch,b=((y+1)%3)*pitch,c=((y+2)%3)*pitch;
   const d=y%2?-1:1;
   for(let x=d===1?0:width-1;x>=0&&x<width;x+=d){
    const j=x+2,k=cols[x]+row,l=src[k];
    const blur=row===0||row===639||k<640||k>=639*480?l:
     (src[k-1]+src[k+1]+src[k-640]+src[k+640])*.25;
    if(gray){
     // Vary pulse count, not the number of black dots. Map the reference
     // photo curve into the 32 available heater planes.
     const photo=((l*200)>>8)+10;
     ink[(y+1)*pitch+j]=32-(photo>>3);
     continue;
    }
    if(adaptive){
     // Short diffusion kernel. Break up periodic dot chains
     // using a high-pass threshold signal, strongest in uniform midtones.
     const edge=Math.abs(l-blur);
     const z=(y*width+x)&65535;
     const high=grain[z]-.25*(grain[(z-1)&65535]+grain[(z+1)&65535]+
       grain[(z-width)&65535]+grain[(z+width)&65535]);
     const jitter=Math.max(0,39-edge*2)*Math.min(1,l/48,(255-l)/48);
     const v=clamp(l+.62*(l-blur)+2)+errors[a+j]/16;
     const black=v<127.5+high*jitter;
     ink[(y+1)*pitch+j]=black?1:0;
     const e=Math.round(black?v:v-255);
     errors[a+j+d]+=7*e;
     errors[b+j-d]+=3*e;errors[b+j]+=5*e;errors[b+j+d]+=e;
     continue;
    }
    const value=clamp(Math.round(l+.52*(l-blur)+6+Math.trunc((errors[a+j]+24)/48)));
    const v=tone[value];
    let limit=117;
    if(v<92)limit+=Math.floor(((92-v)*10+31)/64);
    if(v>=170)limit+=Math.trunc(thresholdMap[(y&3)*4+(x&3)]*3/8);
    if(v>=185)limit-=Math.floor(((v-184)*6+31)/64);
    const black=v<=limit;
    ink[(y+1)*pitch+j]=black?1:0;
    let e=black?v:v-255;
    if(black&&v<92&&e>0)e=Math.trunc((e*90+50)/100);
    if(!black&&v>184&&e<0)e=Math.trunc((e*92+50)/100);
    errors[a+j+d]+=7*e;errors[a+j+2*d]+=5*e;
    errors[b+j-2]+=3*e;errors[b+j-1]+=5*e;errors[b+j]+=7*e;errors[b+j+1]+=5*e;errors[b+j+2]+=3*e;
    errors[c+j-2]+=e;errors[c+j-1]+=3*e;errors[c+j]+=5*e;errors[c+j+1]+=3*e;errors[c+j+2]+=e;
   }
   errors.fill(0,a,a+pitch);
  }
  return {ink,h,pitch}
 }
 // Four samples per dot. Adjacent hot elements reinforce one another.
 // Precompute the optical spread for each 3 × 3 neighborhood.
 const marks=new Uint8Array(512*4);
 for(let m=0;m<512;m++){
  const bit=i=>(m>>i)&1;
  for(let q=0;q<4;q++){
   const dx=q&1?1:-1,dy=q&2?3:-3;
   const near=bit(4+dx)+bit(4+dy),far=bit(4-dx)+bit(4-dy);
   const diag=bit(4+dx+dy);
   const cover=bit(4)*.53+near*.161+far*.032+diag*.063
     +(bit(4-dx+dy)+bit(4+dx-dy))*.010;
   marks[4*m+q]=Math.round(222*cover);
  }
 }
 // Estimate density from the example prints. These are optical parameters,
 // not timings, temperatures or power settings for a physical print head.
 const dots=[.70,.90,1.055],grays=[.92,.995,1.06];
 const grain=new Float32Array(65536);
 let seed=33753;
 for(let i=0;i<grain.length;i++){
  seed=(Math.imul(seed,1664525)+1013904223)|0;
  grain[i]=seed/2147483648;
 }
 const head=grain.subarray(0,width);
 function print(ctx,src,frame='full',gray=false,density=1,adaptive=false){
  const portrait=frame==='portrait',heat=(gray?grays:dots)[density];
  const {ink,h,pitch}=raster(src,frame!=='full',gray,adaptive),w=width*2;
  const image=ctx.createImageData(portrait?w:h*2,portrait?h*2:w);
  const pixels=image.data;
  // Repeatable grain keeps the comparison stable while tuning filaments.
  let n=width;
  let feed=0;
  for(let y=0;y<h;y++){
   feed=feed*.8+grain[n++&65535]*1.7;
   const shade=243+feed+2*Math.cos(y*.039)+2*Math.sin(y*.012);
   for(let x=0;x<width;x++){
    const i=(y+1)*pitch+x+2;
    const mask=gray?0:ink[i-pitch-1]+2*ink[i-pitch]+4*ink[i-pitch+1]+8*ink[i-1]+16*ink[i]+
      32*ink[i+1]+64*ink[i+pitch-1]+128*ink[i+pitch]+256*ink[i+pitch+1];
    const strength=heat*(1+head[x]*.022+grain[n++&65535]*.058);
    const paper=shade+grain[n++&65535]*6;
    const base=portrait?2*y*w+2*x:(w-1-2*x)*2*h+2*y;
    for(let q=0;q<4;q++){
     const j=4*(base+(portrait?(q&1)+(q>>1)*w:(q>>1)-(q&1)*2*h));
     let mark=marks[4*mask+q];
     if(gray){
      const dx=q&1?1:-1,dy=q&2?pitch:-pitch;
      const pulses=ink[i]*.69+(ink[i+dx]+ink[i+dy])*.135+ink[i+dx+dy]*.04;
      const t=Math.max(0,Math.min(1,(pulses-6)/25));
      mark=218*t*(1+.27*(1-t));
     }
     const v=Math.max(13,paper-mark*strength+grain[n++&65535]*6);
     pixels[j]=pixels[j+1]=pixels[j+2]=v;pixels[j+3]=255;
    }
   }
  }
  return image;
 }
 // CSS downscaling alone aliases an array of tiny dots into large ripples.
 // Average neighboring samples before drawing at phone and proof-sheet sizes.
 function display(canvas,image,pixelWidth){
  const ctx=canvas.getContext('2d');
  if(!pixelWidth||!image.width||pixelWidth>=image.width*.70){
   canvas.width=image.width;canvas.height=image.height;
   ctx.putImageData(image,0,0);
   return;
  }
  const stride=pixelWidth<image.width*.33?4:2;
  const w=Math.ceil(image.width/stride),h=Math.ceil(image.height/stride);
  canvas.width=w;canvas.height=h;
  const dest=ctx.createImageData(w,h),out=dest.data,src=image.data;
  for(let y=0,i=0;y<image.height;y+=stride){
   for(let x=0;x<image.width;x+=stride,i+=4){
    let sum=0;
    const nx=Math.min(image.width-x,stride),ny=Math.min(image.height-y,stride);
    for(let b=0;b<ny;b++){
     const k=4*((y+b)*image.width+x);
     sum+=src[k]+src[k+4];
     if(nx===4)sum+=src[k+8]+src[k+12];
    }
    const v=sum/(nx*ny);
    out[i]=out[i+1]=out[i+2]=v;out[i+3]=255;
   }
  }
  ctx.putImageData(dest,0,0);
 }
 return {print,display};
})();

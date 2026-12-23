'use strict';
function illustrator(engine){
 const base=engine.buffer(),colour=engine.chroma_buffer();
 const pixels=new Uint8Array(engine.memory.buffer,base,307200);
 const vu=new Uint8Array(engine.memory.buffer,colour,2400);
 function name(id,fr){
  const bytes=new Uint8Array(engine.memory.buffer,engine.codename(id,fr),24);
  return String.fromCharCode(...bytes.slice(0,bytes.indexOf(0))).replaceAll('@','É');
 }
 function draw(frame,id,style){
  pixels.set(frame.subarray(0,pixels.length));
  vu.set(frame.subarray(pixels.length));
  if(style!=='source'){
   engine.proof(id,typeof style==='number'?5+style:style==='threads'?1:style==='shape'?2:style==='relief'?3:style==='hybrid'?4:0);
   const links=engine.encounter_color(base,2,colour);
   if(!links||engine.species()!==id)throw Error('Missing specimen '+id);
  }
  return pixels.slice();
 }
 function points(){
  const p=engine.attachments(),n=new Int32Array(engine.memory.buffer,p,1)[0];
  return Array.from(new Int32Array(engine.memory.buffer,p+4,4*n));
 }
 return {name,draw,material:id=>engine.material(id),points};
}

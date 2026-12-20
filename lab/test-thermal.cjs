const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const code=fs.readFileSync(path.join(__dirname,'../web/thermal.js'),'utf8');
const paper=vm.runInThisContext(code.replace('return {print,display};','return {print,display,raster};')+'\nThermalPaper');
const src=new Uint8Array(640*480);
const ctx={createImageData(width,height){
 return {width,height,data:new Uint8ClampedArray(width*height*4)}
},putImageData(image){this.image=image}};
const canvas={getContext:()=>ctx};
function variation(ink,pitch){
 let sum=0,squares=0,count=0;
 for(let y=65;y<449;y+=8)for(let x=34;x<354;x+=8){
  let black=0;
  for(let dy=0;dy<8;dy++)for(let dx=0;dx<8;dx++)black+=ink[(y+dy)*pitch+x+dx];
  sum+=black;squares+=black*black;count++;
 }
 return 255/64*Math.sqrt(squares/count-(sum/count)**2);
}
const totals=[0,0];
let improvements=0;
for(const tone of [32,64,92,112,128,150,180,210,226]){
 src.fill(tone);
 const sd=[false,true].map((adaptive,i)=>{
  const {ink,pitch}=paper.raster(src,false,false,adaptive);
  const score=variation(ink,pitch);totals[i]+=score;
  return score;
 });
 improvements+=sd[1]<sd[0];
 console.log(tone,sd.map(s=>s.toFixed(2)).join('  '));
}
console.log('Lower variation in',improvements,'of 9 patches. Mean SD',totals.map(t=>(t/9).toFixed(2)));
assert.ok(totals[1]<totals[0]);
src.fill(124);
const original=src.slice();
for(const [frame,w,h] of [['wide',1366,768],['portrait',768,1366],['full',1024,768]]){
 const output=paper.print(ctx,src,frame);
 assert.deepEqual([output.width,output.height],[w,h]);
 assert.deepEqual(output.data,paper.print(ctx,src,frame).data);
 paper.display(canvas,output,128);
 assert.equal(ctx.image.width,Math.ceil(w/4));
 assert.equal(ctx.image.height,Math.ceil(h/4));
 assert.ok(ctx.image.data.at(-4)>0);
}
for(const [gray,adaptive] of [[false,false],[false,true],[true,false]]){
 const means=[0,1,2].map(heat=>{
  const {data}=paper.print(ctx,src,'full',gray,heat,adaptive);
  let total=0;
  for(let i=0;i<data.length;i+=4)total+=data[i];
  return total*4/data.length;
 });
 assert.ok(means[0]>means[1]&&means[1]>means[2]);
}
assert.deepEqual(src,original);

/* From web/kit run node print.cjs with Playwright and Chromium installed. */
const {chromium}=require('playwright');
const fs=require('fs');
const {box,ads,front}=require('./artwork.cjs');
process.chdir(__dirname);
(async()=>{
 const browser=await chromium.launch(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{});
 try{
 const page=await browser.newPage({viewport:{width:1360,height:990}});
 page.on('pageerror',err=>{throw err});
 const save=async path=>page.pdf({path,printBackground:true,preferCSSPageSize:true});
 await page.setContent(fs.readFileSync('../manual/index.html','utf8'));
 if(!await page.evaluate(()=>measure()))throw Error('Leaflet panel overflow');
 await save('manual.pdf');
 await page.close();
 fs.writeFileSync('front.svg',front);
 for(const [html,name] of [[ads,'ads.pdf'],[box,'carton-A3.pdf']]){
   const p=await browser.newPage();
   await p.setContent(html);
   await p.emulateMedia({media:'print'});
   await p.pdf({path:name,preferCSSPageSize:true,printBackground:true});
   await p.close();
 }
 }finally{await browser.close()}
})()

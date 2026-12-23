/* Local edit, cross-language layout, serialization and overflow checks. */
const {chromium}=require('playwright');
const fs=require('node:fs'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{});
 try{
 const page=await b.newPage({viewport:{width:1360,height:980}});
 page.on('pageerror',err=>{throw err});
 await page.setContent(fs.readFileSync(__dirname+'/index.html','utf8'));
 assert.equal(await page.locator('section').count(),16);
 assert.equal(await page.evaluate(()=>measure()),true);
 for(const [lang,badge,term] of [['en','NEW','Dimensional ID'],['fr','NOUVELLE','identifiant dimensionnel']]){
  const sheet=page.locator('#'+lang+'Sheet');
  assert.ok((await sheet.textContent()).includes(term));
  for(const label of ['DID 1',badge])assert.equal(await sheet.locator('svg text').evaluateAll((els,s)=>els.filter(e=>e.textContent===s).length,label),1);
 }
 const field='#enSheet h1 [data-key=title]';
 await page.locator(field).fill('Test 1000');
 await page.click('#fr');
 assert.equal(await page.locator('#frSheet h1 em').innerText(),'1000');
 await page.selectOption('#panel','2');
 await page.selectOption('#art','route');
 await page.selectOption('#size','90');
 await page.click('#en');
 const saved=async id=>{const wait=page.waitForEvent('download');await page.click('#'+id);return fs.readFileSync(await (await wait).path(),'utf8')};
 const json=await saved('export'),html=await saved('save');
 assert.equal(JSON.parse(json).fr[2].type,'route');
 const reopened=await b.newPage();
 await reopened.setContent(html);
 assert.equal(await reopened.locator(field).innerText(),'Test 1000');
 assert.equal(await reopened.evaluate(()=>data.fr[2].sz),90);
 await page.locator(field).fill('Too long '.repeat(60));
 assert.equal(await page.evaluate(()=>measure()),false);
 page.on('dialog',d=>d.accept());
 await page.setInputFiles('#import',{name:'manual.json',mimeType:'application/json',buffer:Buffer.from(json)});
 await page.waitForFunction(()=>measure());
 assert.equal(await page.locator(field).innerText(),'Test 1000');
 await page.emulateMedia({media:'print'});
 assert.equal(await page.locator('.sheet:visible').count(),2);
 assert.equal(await page.locator('nav:visible').count(),0);
 console.log('Both sides fit, edits, saved HTML, JSON round trip and overflow detection passed.');
 }finally{await b.close()}
})()

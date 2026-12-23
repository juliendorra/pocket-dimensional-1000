"""Run the actual local page and framing in Chromium with mock WebUSB."""
import asyncio
from playwright.async_api import async_playwright
from firmware import *

async def test():
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=await browser.new_page(viewport={'width':390,'height':845},locale='fr-FR')
        await page.add_init_script('''Object.defineProperty(navigator,'usb',{value:{requestDevice:async()=>({
          vendorId:0x1908,productId:0x3319,productName:'JT5295 SDK Debug',open(){},close(){},claimInterface(){},
          configuration:{interfaces:[{interfaceNumber:0,alternate:{interfaceClass:255,endpoints:
          ['in','out'].map(direction=>({direction,type:'bulk',endpointNumber:1}))}}]},
          transferOut(ep,packet){this.packet=packet;return {status:'ok',bytesWritten:packet.length}},
          transferIn(){
            const req=this.packet, op=req[5], p=req.slice(24),cmd=word(req,12);
            let out;
            if(op===0)out=new TextEncoder().encode(JSON.stringify({protocol:1,max_payload:4096,board:'vision-211646-jt5295',build_id:window.wrong?'wrong':catalog.updater}));
            else {
              if(cmd===1)window.result=[];
              if(cmd===3){check(word(p,4)===window.result.length,'offset');window.result.push(...p.slice(8))}
              out=join(new TextEncoder().encode('PD1000-USB-NOR2\\0'),words(211646,2,word(p,0),window.result.length,cmd===4?(crc(window.result)^(window.badAck?1:0)):0,cmd));
            }
            return {status:'ok',data:new DataView(join(join(req.slice(0,16),words(out.length,0)),out).buffer)};
          }
        })}})''')
        await page.route('**/*',lambda route:route.fulfill(content_type='text/html',body=(WORK/'PD1000-Update.html').read_text()))
        page.on('pageerror',lambda e: print(e,flush=True))
        page.set_default_timeout(6500)
        await page.goto('https://localhost/')
        await page.wait_for_function('!!item')
        assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        await page.screenshot(path=str(WORK/'update.png'),full_page=True)
        async def connect():
            await page.click('#probe')
            await page.wait_for_function('!!connected && !busy')
            if not await page.is_visible('select'):
                await page.click('#choice')
        for i in (0,1):
            await connect()
            await page.select_option('select',index=i)
            await page.wait_for_function('!!item')
            await page.click('#send')
            await page.wait_for_function("document.querySelector('#status').textContent.includes('terminé')")
            assert await page.evaluate('window.result.length===item.data.length && item.data.every((x,i)=>x===window.result[i])')
            await page.click('#restartFlow')
        await connect()
        await page.select_option('select',index=0)
        await page.wait_for_function('!!item')
        await page.click('#lang')
        await page.wait_for_function('!!item')
        await page.evaluate('window.wrong=true')
        await page.click('#send')
        await page.wait_for_function("lastProbe.kind==='wrong' && !busy")
        await page.evaluate('window.wrong=false; window.badAck=true')
        await connect()
        await page.click('#send')
        await page.wait_for_function("document.querySelector('#status').textContent.includes('USB / CRC')")
        assert await page.evaluate('document.querySelector("#progress").value < 100')
        await page.click('#back')
        await connect()
        await page.select_option('select',index=2)
        await page.set_input_files('#extra',str(WORK/'hunt.pd2'))
        await page.wait_for_function('!!item')
        await page.set_input_files('#extra',dict(name='torn.pd2',mimeType='application/octet-stream',buffer=(WORK/'hunt.pd2').read_bytes()[:-1]))
        await page.wait_for_function("document.querySelector('#status').textContent.includes('Rejected')")
        assert await page.is_disabled('#send')
        await page.route('**/local-files',lambda route:route.fulfill(content_type='text/html',body=(WORK/'local-files.html').read_text()))
        await page.goto('https://localhost/local-files')
        await connect()
        assert await page.is_disabled('#send')
        await page.set_input_files('#extra',str(WORK/'hunt.pd2'))
        await page.wait_for_function('!!item')
        await page.click('#send')
        await page.wait_for_function("phase==='sent'")
        await page.click('#lang')
        assert await page.is_disabled('#send') and 'pending' in await page.inner_text('#status')
        await page.click('#restartFlow')
        await page.evaluate('''() => {
          window.calls=[];
          navigator.usb.requestDevice=async()=>{
            if(mode==='absent')throw new DOMException('cancel','NotFoundError');
            const alt={interfaceClass:mode==='vendor'?255:8,interfaceSubclass:6,interfaceProtocol:80};
            return {
              vendorId:mode==='stock'||mode==='permit'?0x219:0x1908,
              productId:mode==='webcam'?0x3282:mode==='stock'||mode==='permit'?0x3280:0x3319,
              configuration:{configurationValue:1,interfaces:[{interfaceNumber:mode==='stock'||mode==='permit'?4:0,alternate:alt}]},
              open(){this.opened=true;calls.push('open')},
              claimInterface(n){calls.push('claim'+n);if(mode!=='permit')throw new DOMException('protected','SecurityError')},
              releaseInterface(n){calls.push('release'+n)},close(){calls.push('close')},
              transferOut(){calls.push('unexpected write')}, transferIn(){calls.push('unexpected read')}
            }
          }
        }''')
        for mode,expected,calls in (
            ('stock','blocked','open,claim4,close'),('rom','blocked','open,claim0,close'),
            ('permit','claimed','open,claim4,release4,close'),('absent','absent',''),
            ('webcam','webcam',''),('vendor','vendor','')):
            await page.evaluate('m=>{window.mode=m;calls=[]}',mode)
            await page.click('#probe')
            await page.wait_for_function('!busy')
            assert await page.evaluate('lastProbe.kind')==expected,mode
            assert await page.evaluate('calls.join(",")')==calls,mode
        for width in (320,390,552,960):
            await page.set_viewport_size(dict(width=width,height=950))
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        await browser.close()
        print('Chromium FR/EN, both packages, wrong updater, local package and truncation passed')

asyncio.run(test())

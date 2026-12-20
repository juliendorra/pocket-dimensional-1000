"""Optional end-to-end regression on the compiled offline field page (Playwright)."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
pagefile=Path(__file__).resolve().parents[3]/'PD1000-Field.html'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
    page=browser.new_page(viewport={'width':365,'height':780},locale='fr-FR')
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(pagefile.read_text(),timeout=90000)
    page.wait_for_function("document.querySelector('.tag').textContent.length>0")
    totals=page.evaluate("""async()=>{
        const counts=[0,0,0];
        for(let i=0;i<places.length;i++){
            const p=places[i];
            if(!p.overlap)continue;
            const j=places.findIndex((v,k)=>k!==i&&v.subject===p.subject);
            await load(p.data,places[j].data,String(i),String(j));
            if($('error').textContent)throw Error(i);
            const base=warp(source,presets[0].slice(1),2);
            const expected=atob(p.data.slice(3));
            if(!base.every((v,n)=>v===expected.charCodeAt(n)))throw Error('crop '+i);
            counts[0]++;
            for(let k=1;k<=2;k++)counts[k]+=+tags[k].classList.contains('yes');
        }
        return counts;
    }""")
    print('Trials, old matches, local matches',totals)
    assert totals==[70,17,25]
    page.click('#swap')
    page.click('#lang')
    assert page.evaluate('document.body.scrollWidth <= innerWidth')
    assert not errors,errors
    browser.close()

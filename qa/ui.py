import os
ENGINE=os.environ.get('ENGINE','chromium');OUT=os.environ.get('OUT','/tmp/qa');os.makedirs(OUT,exist_ok=True)
import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8766/index.html'
SIZES=[(320,640),(375,667),(390,844),(414,896),(768,1024),(820,1180),(1024,768),(1280,800),(1440,900),(844,390)]
VIEWS=['beranda','catat','riwayat','laporan','data']
CHECK="""()=>{const out=[];const W=document.documentElement.clientWidth;
if(document.documentElement.scrollWidth>W+1)out.push('hscroll '+document.documentElement.scrollWidth+'>'+W);
for(const el of document.querySelectorAll('button,a[href],input,select,textarea,[role=switch]')){const r=el.getBoundingClientRect();if(!r.width||!r.height)continue;const cs=getComputedStyle(el);if(cs.visibility==='hidden')continue;
 if(el.closest('.skip'))continue;
 if(r.right>W+1||r.left<-1)out.push('offscreen '+(el.id||el.className||el.tagName)+' '+Math.round(r.left)+'-'+Math.round(r.right));
 if((r.height<40||r.width<40)&&!el.closest('.sr')&&el.type!=='file')out.push('small '+(el.id||el.className||el.tagName)+' '+Math.round(r.width)+'x'+Math.round(r.height)+' "'+(el.innerText||el.getAttribute('aria-label')||'').slice(0,20)+'"');
 const nm=(el.getAttribute('aria-label')||el.innerText||el.getAttribute('aria-labelledby')||(el.labels&&el.labels.length?'L':'')||el.placeholder||'').trim();if(!nm&&el.tagName!=='INPUT')out.push('noname '+(el.id||el.className));
 if(el.tagName==='INPUT'&&el.type!=='file'&&!(el.labels&&el.labels.length)&&!el.getAttribute('aria-label')&&!el.closest('label'))out.push('nolabel '+el.id);}
for(const el of document.querySelectorAll('.pg *')){if(el.children.length)continue;const r=el.getBoundingClientRect();if(!r.width)continue;if(el.scrollWidth>el.clientWidth+2&&getComputedStyle(el).overflow!=='visible'&&!el.closest('.scroll'))out.push('clip '+el.className+' "'+el.innerText.slice(0,20)+'"')}
const fs=[...document.querySelectorAll('.pg *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())).map(e=>parseFloat(getComputedStyle(e).fontSize)).filter(x=>x<12);if(fs.length)out.push('tiny text x'+fs.length);
return [...new Set(out)]}"""
async def main():
    async with async_playwright() as p:
        b=await getattr(p,ENGINE).launch(); allf={}
        for theme in ['light','dark']:
            for (w,h) in SIZES:
                ctx=await b.new_context(viewport={'width':w,'height':h},color_scheme=theme,device_scale_factor=1)
                pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
                await pg.goto(URL); await pg.wait_for_timeout(300); await pg.evaluate('StokGA.demo()'); await pg.wait_for_timeout(200)
                await pg.evaluate("document.getElementById('toast').classList.remove('on')")
                for v in VIEWS:
                    await pg.evaluate(f"location.hash='{v}'"); await pg.wait_for_timeout(250)
                    f=await pg.evaluate(CHECK)
                    for x in f: allf.setdefault(x,set()).add(f'{v}@{w}x{h}/{theme[0]}')
                    if theme=='light' and w in (320,768,1440,844): await pg.screenshot(path=f'{OUT}/s-{v}-{w}.png',full_page=True)
                if errs: allf.setdefault('ERR '+errs[0],set()).add(f'{w}')
                await ctx.close()
        for k,v in sorted(allf.items()): print(k,'::',sorted(v)[:6],len(v))
        await b.close()
asyncio.run(main())

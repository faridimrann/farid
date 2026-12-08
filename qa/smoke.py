import os
ENGINE=os.environ.get('ENGINE','chromium');OUT=os.environ.get('OUT','/tmp/qa');os.makedirs(OUT,exist_ok=True)
import asyncio,sys
from playwright.async_api import async_playwright
async def run(p,bt,name,vw,scheme,mobile):
    b=await getattr(p,bt).launch()
    ctx=await b.new_context(viewport={'width':vw[0],'height':vw[1]},color_scheme=scheme,accept_downloads=True,**({'is_mobile':True,'has_touch':True,'device_scale_factor':2} if mobile and ENGINE!='firefox' else {}))
    pg=await ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'fonts' not in m.text and 'TUNNEL' not in m.text else None)
    await pg.goto('http://localhost:8766/index.html');await pg.wait_for_timeout(500)
    await pg.screenshot(path=f'{OUT}/{name}-0empty.png')
    await pg.evaluate('StokGA.demo()');await pg.wait_for_timeout(500)
    for v in ['beranda','catat','riwayat','laporan','data']:
        await pg.evaluate(f"location.hash='{v}'");await pg.wait_for_timeout(450)
        await pg.screenshot(path=f'{OUT}/{name}-{v}.png',full_page=True)
    # catat flow
    await pg.evaluate("location.hash='catat'");await pg.wait_for_timeout(300)
    await pg.click('[data-pick=person]');await pg.wait_for_timeout(500)
    await pg.screenshot(path=f'{OUT}/{name}-picker.png')
    await pg.click('.sw .opt[data-v]');await pg.wait_for_timeout(400)
    await pg.click('[data-pick=item]');await pg.wait_for_timeout(450);await pg.click('.sw .opt[data-v]');await pg.wait_for_timeout(400)
    await pg.click('#txc button.pri');await pg.wait_for_timeout(500)
    await pg.screenshot(path=f'{OUT}/{name}-saved.png')
    # exports
    await pg.evaluate("location.hash='laporan'");await pg.wait_for_timeout(400)
    for bid,ext in (('#xPdf','pdf'),('#xXls','xlsx')):
        try:
            async with pg.expect_download(timeout=8000) as d: await pg.click(bid)
            dl=await d.value;await dl.save_as(f'{OUT}/{name}.{ext}');print(name,ext,'ok')
        except Exception as e: print(name,ext,'FAIL',e)
    print(name,'ERR',errs)
    await b.close()
async def main():
    async with async_playwright() as p:
        await run(p,ENGINE,'m',(390,844),'light',True)
        await run(p,ENGINE,'d',(1280,900),'dark',False)
        await run(p,ENGINE,'n',(320,640),'dark',True)
        
asyncio.run(main())
